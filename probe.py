#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
金豆荚 (app.hqshb.cn) 任务配额刷新探测脚本 —— 纯标准库实现，零依赖。

做什么：
  1. 用账号登录，拿到 Bearer token；
  2. 在指定时长内循环轮询 `/api/user/tasks/page` 和每个任务的
     `/api/user/tasks/{id}/availability`；
  3. 与上一次成功轮询的快照做 diff，把「状态变化 / 配额变化 / 可做性变化」
     连同观测时间（UTC + 北京时间）以及「上一次还没变的时间」写入
     data/events.jsonl；
  4. 更新 data/state.json（最近快照、覆盖统计）并重新生成 REPORT.md。

运行方式（本机调试）：
  set HQ_USERNAME=...  &  set HQ_PASSWORD=...
  python probe.py --run-seconds 60 --poll-seconds 10

在 GitHub Actions 上由 .github/workflows/probe.yml 定时调度执行。
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

BJ_TZ = timezone(timedelta(hours=8))
DEFAULT_ORIGIN = "https://app.hqshb.cn"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# 任务对象里值得关注、按语义命名的字段（用于生成可读的 diff）
TASK_FIELDS = [
    "name",
    "status",
    "taskKind",
    "frequency",
    "completedCount",
    "targetCount",
    "participationLimit",
    "participationIntervalDays",
    "cycleDays",
    "deadline",
    "autoClaim",
    "sortOrder",
    "category",
    "visitCountdown",
    "firstCustomerCent",
    "renewalCustomerCent",
]

# 任务状态含义（来自前端 bundle）
STATUS_LABEL = {
    "DRAFT": "草稿",
    "ACTIVE": "进行中",
    "PAUSED": "已暂停",
    "OFFLINE": "已下架",
    "FULL": "已做满",
    "EXPIRED": "已截止",
}
FREQ_LABEL = {
    "ONCE": "仅限一次",
    "DAILY": "每日一次",
    "LIMITED": "自定义次数",
    "INTERVAL": "自定义间隔",
    "UNLIMITED": "每人多次",
    "THREE": "每人最多3次",
}
AVAIL_LABEL = {
    "COMPLETED": "已完成",
    "COMPLETED_TODAY": "今日已做",
    "PENDING": "待确认",
    "LIMIT_REACHED": "已做满",
    "COOLDOWN": "间隔未满",
}

# 视作「配额刷新信号」的变化
SIGNAL_TYPES = {
    "task_opened": "任务重新开放 (→ACTIVE)",
    "task_closed": "任务关闭 (ACTIVE→非ACTIVE)",
    "task_added": "新任务上架",
    "task_removed": "任务下架/消失",
    "user_limit_cleared": "个人可做限制解除",
    "user_limit_set": "个人可做限制出现",
    "quota_reset": "配额计数重置/上调",
}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def iso_bj(dt: datetime) -> str:
    return dt.astimezone(BJ_TZ).strftime("%Y-%m-%d %H:%M:%S")


def date_bj(dt: datetime) -> str:
    return dt.astimezone(BJ_TZ).strftime("%Y-%m-%d")


def parse_iso(s: str) -> datetime | None:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None


# --------------------------------------------------------------------------- #
# HTTP / API
# --------------------------------------------------------------------------- #
class ApiError(Exception):
    pass


class Api:
    def __init__(self, origin: str, username: str, password: str, debug: bool = False):
        self.origin = origin.rstrip("/")
        self.base = self.origin + "/api"
        self.username = username
        self.password = password
        self.token: str | None = None
        self.debug = debug

    # -- low level ---------------------------------------------------------- #
    def _raw(self, method: str, path: str, body: dict | None = None, timeout: float = 20.0):
        url = self.base + path
        data = None
        headers = {
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            "Origin": self.origin,
            "Referer": self.origin + "/c/",
        }
        if body is not None:
            data = json.dumps(body, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if self.token:
            headers["Authorization"] = "Bearer " + self.token
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return resp.status, dict(resp.headers), raw
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace")
            return e.code, dict(e.headers or {}), raw
        except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
            raise ApiError(f"network error: {e!r}") from e

    @staticmethod
    def _parse(status: int, headers: dict, raw: str) -> tuple[dict, datetime | None]:
        server_dt = None
        date_hdr = headers.get("Date") or headers.get("date")
        if date_hdr:
            try:
                server_dt = parsedate_to_datetime(date_hdr)
                if server_dt.tzinfo is None:
                    server_dt = server_dt.replace(tzinfo=timezone.utc)
            except Exception:
                server_dt = None
        try:
            payload = json.loads(raw)
        except Exception:
            payload = None
        if payload is None:
            raise ApiError(f"non-JSON response (HTTP {status}): {raw[:200]!r}")
        return payload, server_dt

    # -- auth --------------------------------------------------------------- #
    def login(self) -> None:
        payload, _ = self._parse(*self._raw(
            "POST", "/auth/login",
            {"username": self.username, "password": self.password},
        ))
        if payload.get("code") != 200:
            raise ApiError(f"login failed: {payload.get('code')} {payload.get('msg')}")
        data = payload.get("data") or {}
        if data.get("captchaRequired"):
            raise ApiError("login requires captcha/slider verification — 需要人工处理验证码")
        token = data.get("token")
        if not token:
            raise ApiError(f"login returned no token: {payload}")
        self.token = token

    # -- authenticated GET with one re-login retry -------------------------- #
    def get(self, path: str) -> tuple[dict, datetime | None]:
        for attempt in range(2):
            status, headers, raw = self._raw("GET", path)
            payload, server_dt = self._parse(status, headers, raw)
            code = payload.get("code")
            if status == 401 or code == 401:
                if attempt == 0:
                    if self.debug:
                        print(f"[api] 401 on {path}, re-login", flush=True)
                    self.login()
                    continue
                raise ApiError(f"401 on {path} after re-login: {payload.get('msg')}")
            if not (200 <= status < 300) or code != 200:
                raise ApiError(f"GET {path} failed: HTTP {status} code={code} msg={payload.get('msg')}")
            return payload, server_dt
        raise ApiError(f"GET {path} exhausted retries")


# --------------------------------------------------------------------------- #
# 快照
# --------------------------------------------------------------------------- #
def slim_task(item: dict) -> dict:
    """保存任务原始对象（用于 diff），同时保留一份便于阅读的关键字段。"""
    raw = {k: v for k, v in item.items()}
    return {
        "id": item.get("id"),
        "name": item.get("name"),
        "status": item.get("status"),
        "taskKind": item.get("taskKind"),
        "frequency": item.get("frequency"),
        "completedCount": item.get("completedCount"),
        "targetCount": item.get("targetCount"),
        "deadline": item.get("deadline"),
        "autoClaim": item.get("autoClaim"),
        "raw": raw,
    }


def fetch_all_tasks(api: Api) -> tuple[list[dict], datetime | None]:
    items: list[dict] = []
    page = 1
    server_dt_last = None
    while page <= 10:
        qs = urllib.parse.urlencode({"page": page, "pageSize": 50})
        payload, server_dt = api.get(f"/user/tasks/page?{qs}")
        if server_dt:
            server_dt_last = server_dt
        data = payload.get("data") or {}
        chunk = data.get("items") or []
        items.extend(chunk)
        total = data.get("total") or 0
        if not chunk or len(items) >= total or len(chunk) < 50:
            break
        page += 1
    return items, server_dt_last


def fetch_snapshot(api: Api) -> dict:
    items, server_dt = fetch_all_tasks(api)
    tasks: dict[str, dict] = {}
    for it in items:
        tid = str(it.get("id"))
        t = slim_task(it)
        avail = None
        avail_raw = None
        try:
            payload, sd = api.get(f"/user/tasks/{tid}/availability")
            if sd and not server_dt:
                server_dt = sd
            avail_raw = payload.get("data") or {}
            avail = {
                "status": avail_raw.get("status"),
                "limitMessage": avail_raw.get("limitMessage"),
                "autoClaim": avail_raw.get("autoClaim"),
            }
        except ApiError as e:
            # 拿不到就记为 None：diff 时跳过个人可做性比较，避免误报“限制解除/出现”
            print(f"[warn] availability {tid}: {e}", flush=True)
        tasks[tid] = {"task": t, "availability": avail, "availability_raw": avail_raw}
    observed = now_utc()  # 观测时刻 = 本轮数据全部到齐的时刻（给变化区间提供上界）
    return {
        "observed_at_utc": iso_utc(observed),
        "observed_at_bj": iso_bj(observed),
        "server_date_utc": iso_utc(server_dt) if server_dt else None,
        "tasks": tasks,
    }


# --------------------------------------------------------------------------- #
# diff & 事件
# --------------------------------------------------------------------------- #
def _short(v):
    if isinstance(v, str) and len(v) > 120:
        return v[:117] + "..."
    return v


def diff_snapshots(prev_tasks: dict, cur_tasks: dict) -> tuple[list[dict], list[str]]:
    """返回 (changes, signals)."""
    changes: list[dict] = []
    signals: list[str] = []

    for tid in sorted(set(prev_tasks) | set(cur_tasks), key=lambda x: int(x) if x.isdigit() else 0):
        p = prev_tasks.get(tid)
        c = cur_tasks.get(tid)
        if p is None:
            changes.append({
                "kind": "task_added", "task_id": tid,
                "task_name": c["task"].get("name"),
                "to": {"status": c["task"].get("status")},
            })
            signals.append("task_added")
            continue
        if c is None:
            changes.append({
                "kind": "task_removed", "task_id": tid,
                "task_name": p["task"].get("name"),
                "from": {"status": p["task"].get("status")},
            })
            signals.append("task_removed")
            continue

        pt, ct = p["task"], c["task"]
        praw, craw = pt.get("raw") or {}, ct.get("raw") or {}
        fields = set(TASK_FIELDS) | set(praw) | set(craw)
        for f in sorted(fields):
            pv = pt.get(f) if f in pt else praw.get(f)
            cv = ct.get(f) if f in ct else craw.get(f)
            if pv == cv:
                continue
            if f == "completedCount":
                # 全站完成计数随别人下单单调上涨，属于噪声：不记事件。
                # 只有「变少」（计数被重置）或「被清空」才算配额重置信号。
                if isinstance(pv, (int, float)) and isinstance(cv, (int, float)) and cv >= pv:
                    continue
                changes.append({"kind": "task_changed", "task_id": tid, "task_name": ct.get("name"),
                                "field": f, "from": _short(pv), "to": _short(cv)})
                signals.append("quota_reset")
                continue
            ch = {"kind": "task_changed", "task_id": tid, "task_name": ct.get("name"),
                  "field": f, "from": _short(pv), "to": _short(cv)}
            changes.append(ch)
            if f == "status":
                if cv == "ACTIVE" and pv != "ACTIVE":
                    signals.append("task_opened")
                elif pv == "ACTIVE" and cv != "ACTIVE":
                    signals.append("task_closed")
            elif f == "targetCount":
                signals.append("quota_reset")

        # availability diff（原始字段整体比较，兼容未来新增字段）
        pav = p.get("availability_raw")
        cav = c.get("availability_raw")
        if pav is None or cav is None:
            continue
        for f in sorted(set(pav) | set(cav)):
            pv, cv = pav.get(f), cav.get(f)
            if pv == cv:
                continue
            ch = {"kind": "availability_changed", "task_id": tid,
                  "task_name": ct.get("name"), "field": f,
                  "from": _short(pv), "to": _short(cv)}
            changes.append(ch)
            if f == "limitMessage":
                if pv and not cv:
                    signals.append("user_limit_cleared")
                elif cv and not pv:
                    signals.append("user_limit_set")
            elif f == "status":
                if pv and not cv:
                    signals.append("user_limit_cleared")
                elif cv and not pv:
                    signals.append("user_limit_set")

    # 去重、保序
    seen = set()
    uniq = []
    for s in signals:
        if s not in seen:
            seen.add(s)
            uniq.append(s)
    return changes, uniq


# --------------------------------------------------------------------------- #
# 持久化
# --------------------------------------------------------------------------- #
def load_json(path: str, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def atomic_write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def append_jsonl(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def read_events(path: str) -> list[dict]:
    out = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        pass
    return out


# --------------------------------------------------------------------------- #
# 报告
# --------------------------------------------------------------------------- #
def _fmt_counts(v) -> str:
    if v is None:
        return "—"
    try:
        return f"{int(v):,}"
    except (TypeError, ValueError):
        return str(v)


def render_report(state: dict, events: list[dict]) -> str:
    lines: list[str] = []
    last_poll = state.get("last_poll_utc")
    last_bj = state.get("last_poll_bj") or "—"
    lines.append("# 金豆荚 · 任务配额刷新探测报告")
    lines.append("")
    lines.append(f"- 生成时间（北京时间）：{iso_bj(now_utc())}")
    lines.append(f"- 最近一次成功轮询（北京时间）：{last_bj}")
    lines.append(f"- 累计记录变化事件：{state.get('events_total', len(events))} 条")
    lines.append("")
    lines.append("> 本文件由 `probe.py` 自动生成，请勿手工编辑。")
    lines.append("")

    # ---- 当前任务状态 ---- #
    lines.append("## 当前状态")
    lines.append("")
    tasks = state.get("tasks") or {}
    if tasks:
        lines.append("| 任务ID | 任务名称 | 状态 | 频次 | 个人可做性 | 完成/目标 | 截止时间 | autoClaim |")
        lines.append("|---|---|---|---|---|---|---|---|")
        for tid in sorted(tasks, key=lambda x: int(x) if x.isdigit() else 0):
            t = tasks[tid].get("task") or {}
            a = tasks[tid].get("availability") or {}
            st = t.get("status")
            st_l = f"{st}({STATUS_LABEL.get(st, '?')})"
            av = a.get("status") or ""
            lm = a.get("limitMessage") or ""
            av_txt = "、".join(x for x in [AVAIL_LABEL.get(av, av), lm] if x) or "—"
            freq = t.get("frequency")
            freq_l = FREQ_LABEL.get(freq, freq or "—")
            cc = _fmt_counts(t.get("completedCount"))
            tc = _fmt_counts(t.get("targetCount"))
            lines.append(
                f"| {tid} | {t.get('name', '')} | {st_l} | {freq_l} | {av_txt} | {cc} / {tc} | "
                f"{t.get('deadline') or '—'} | {t.get('autoClaim')} |"
            )
    else:
        lines.append("（暂无数据）")
    lines.append("")

    # ---- 刷新信号（关键观测） ---- #
    lines.append("## 配额刷新信号（按北京时间）")
    lines.append("")
    sig_events = [e for e in events if e.get("signals")]
    if sig_events:
        lines.append("| 观测到变化（北京时间） | 之前仍正常（北京时间） | 信号 | 任务 | 变化明细 |")
        lines.append("|---|---|---|---|---|")
        for e in sig_events[-200:]:
            obs_bj = _dt_bj_from_event(e)
            prev_bj = _dt_bj_str(e.get("prev_poll_utc"))
            sig_txt = "、".join(SIGNAL_TYPES.get(s, s) for s in e.get("signals", []))
            detail = _changes_brief(e.get("changes") or [])
            task_names = "、".join(sorted({c.get("task_name") or f"#{c.get('task_id')}" for c in e.get("changes", [])}))
            lines.append(f"| {obs_bj} | {prev_bj} | {sig_txt} | {task_names} | {detail} |")
    else:
        lines.append("（尚未观测到刷新信号）")
    lines.append("")

    # ---- 按一天内时段聚合 ---- #
    lines.append("## 刷新时刻分布（北京时间，30 分钟窗口）")
    lines.append("")
    buckets: dict[str, list[str]] = {}
    for e in sig_events:
        dt = _event_dt(e)
        if dt is None:
            continue
        b = dt.astimezone(BJ_TZ)
        key = f"{b.hour:02d}:{0 if b.minute < 30 else 30:02d}"
        buckets.setdefault(key, []).append(f"{b.strftime('%m-%d %H:%M:%S')} {'/'.join(e.get('signals', []))}")
    if buckets:
        lines.append("| 30分钟窗口(北京) | 信号次数 | 最近观测 |")
        lines.append("|---|---|---|")
        for k in sorted(buckets):
            v = buckets[k]
            lines.append(f"| {k} | {len(v)} | {v[-1]} |")
    else:
        lines.append("（暂无）")
    lines.append("")

    # ---- 最近变化明细 ---- #
    lines.append("## 最近变化事件（最新 80 条）")
    lines.append("")
    if events:
        lines.append("| 观测时间（北京时间） | 变化前仍为旧值（北京时间） | 变化 |")
        lines.append("|---|---|---|")
        for e in events[-80:]:
            lines.append(
                f"| {_dt_bj_from_event(e)} | {_dt_bj_str(e.get('prev_poll_utc'))} | {_changes_brief(e.get('changes') or [])} |"
            )
    else:
        lines.append("（暂无变化事件）")
    lines.append("")

    # ---- 覆盖情况 ---- #
    lines.append("## 采集覆盖（最近 10 天，按北京时间）")
    lines.append("")
    cov = state.get("coverage") or {}
    if cov:
        lines.append("| 日期(北京) | 轮询次数 | 运行次数 | 首次轮询 | 末次轮询 |")
        lines.append("|---|---|---|---|---|")
        for d in sorted(cov)[-10:]:
            c = cov[d]
            lines.append(
                f"| {d} | {c.get('polls', 0)} | {c.get('runs', 0)} | {c.get('first_bj') or '—'} | {c.get('last_bj') or '—'} |"
            )
    else:
        lines.append("（暂无）")
    lines.append("")
    return "\n".join(lines) + "\n"


def _event_dt(e: dict) -> datetime | None:
    return parse_iso(e.get("observed_at_utc") or "")


def _dt_bj_from_event(e: dict) -> str:
    return e.get("observed_at_bj") or _dt_bj_str(e.get("observed_at_utc"))


def _dt_bj_str(s: str | None) -> str:
    dt = parse_iso(s or "")
    return iso_bj(dt) if dt else "—"


def _changes_brief(changes: list[dict]) -> str:
    parts = []
    for c in changes[:6]:
        k = c.get("kind")
        name = c.get("task_name") or f"#{c.get('task_id')}"
        if k == "task_added":
            parts.append(f"{name}: 新任务({(c.get('to') or {}).get('status')})")
        elif k == "task_removed":
            parts.append(f"{name}: 任务消失(原{(c.get('from') or {}).get('status')})")
        elif k == "task_changed":
            parts.append(f"{name}: {c.get('field')} {c.get('from')} → {c.get('to')}")
        elif k == "availability_changed":
            parts.append(f"{name}: 可做性.{c.get('field')} {c.get('from')!r} → {c.get('to')!r}")
    if len(changes) > 6:
        parts.append(f"...等 {len(changes)} 项")
    return "；".join(parts).replace("|", "\\|")


# --------------------------------------------------------------------------- #
# 主流程
# --------------------------------------------------------------------------- #
def new_state() -> dict:
    return {
        "version": 1,
        "created_at_utc": iso_utc(now_utc()),
        "last_poll_utc": None,
        "last_poll_bj": None,
        "tasks": {},
        "events_total": 0,
        "coverage": {},
        "runs_total": 0,
    }


def apply_snapshot(state: dict, snap: dict, count_run: bool = True) -> dict | None:
    """把一次快照并入 state（更新 tasks / last_poll / coverage），返回变化事件或 None。

    事件里的 prev_poll_utc 是「上一次仍为旧值」的时刻，observed_at_utc 是
    「本次观测到新值」的时刻，两者构成变化发生的时间区间。
    """
    cur_tasks = snap["tasks"]
    prev_tasks = state.get("tasks") or {}
    has_baseline = bool(prev_tasks) or state.get("last_poll_utc") is not None

    event = None
    if has_baseline:
        changes, signals = diff_snapshots(prev_tasks, cur_tasks)
        if changes:
            prev_utc = state.get("last_poll_utc")
            prev_dt = parse_iso(prev_utc or "")
            ev_dt = parse_iso(snap["observed_at_utc"])
            gap = (ev_dt - prev_dt).total_seconds() if (prev_dt and ev_dt) else None
            event = {
                "seq": int(state.get("events_total", 0)) + 1,
                "observed_at_utc": snap["observed_at_utc"],
                "observed_at_bj": snap["observed_at_bj"],
                "server_date_utc": snap.get("server_date_utc"),
                "prev_poll_utc": prev_utc,
                "prev_poll_bj": state.get("last_poll_bj"),
                "since_prev_poll_s": round(gap, 2) if gap is not None else None,
                "signals": signals,
                "changes": changes,
            }
            if prev_utc is None:
                event["baseline"] = True
            state["events_total"] = event["seq"]

    state["tasks"] = cur_tasks
    state["last_poll_utc"] = snap["observed_at_utc"]
    state["last_poll_bj"] = snap["observed_at_bj"]
    day = iso_bj(parse_iso(snap["observed_at_utc"]))[:10] if snap.get("observed_at_utc") else date_bj(now_utc())
    cov = state.setdefault("coverage", {}).setdefault(day, {"polls": 0, "runs": 0})
    cov["polls"] = cov.get("polls", 0) + 1
    if count_run:
        cov["runs"] = cov.get("runs", 0) + 1
    if not cov.get("first_bj"):
        cov["first_bj"] = snap["observed_at_bj"]
    cov["last_bj"] = snap["observed_at_bj"]
    return event


def run(args) -> int:
    username = args.username or os.environ.get("HQ_USERNAME") or ""
    password = args.password or os.environ.get("HQ_PASSWORD") or ""
    if not username or not password:
        print("缺少账号：请通过 --username/--password 或环境变量 HQ_USERNAME/HQ_PASSWORD 提供", file=sys.stderr)
        return 2

    data_dir = args.data_dir
    state_path = os.path.join(data_dir, "state.json")
    events_path = os.path.join(data_dir, "events.jsonl")
    report_path = args.report
    os.makedirs(data_dir, exist_ok=True)

    state = load_json(state_path, None)
    if not isinstance(state, dict):
        state = new_state()

    api = Api(args.origin, username, password, debug=args.debug)
    try:
        api.login()
    except ApiError as e:
        print(f"[fatal] 登录失败: {e}", flush=True)
        return 1
    print(f"[{iso_bj(now_utc())} 北京] 登录成功, 任务ID: {os.environ.get('GITHUB_RUN_ID', 'local')}", flush=True)

    started = time.monotonic()
    run_id = os.environ.get("GITHUB_RUN_ID") or f"local-{int(time.time())}"
    polls = 0
    errors = 0
    changes_logged = 0
    last_error = None

    while True:
        t_poll = now_utc()
        try:
            snap = fetch_snapshot(api)
            ev = apply_snapshot(state, snap, count_run=(polls == 0))
            if ev is not None:
                append_jsonl(events_path, ev)
                changes_logged += 1
                print(
                    f"[{snap['observed_at_bj']} 北京] 变化 ({'+'.join(ev['signals']) or 'diff'}): "
                    + _changes_brief(ev["changes"]),
                    flush=True,
                )
            polls += 1
            if args.verbose:
                st = ",".join(
                    f"{tid}:{t['task'].get('status')}"
                    for tid, t in sorted(snap["tasks"].items(), key=lambda kv: int(kv[0]))
                )
                print(f"[{snap['observed_at_bj']} 北京] poll#{polls} {st}", flush=True)
        except ApiError as e:
            errors += 1
            last_error = str(e)
            print(f"[{iso_bj(now_utc())} 北京] 轮询失败: {e}", flush=True)
            # token 可能过期/被封：下一次轮询前重新登录一次
            try:
                api.login()
            except ApiError as le:
                print(f"[{iso_bj(now_utc())} 北京] 重新登录失败: {le}", flush=True)

        elapsed = time.monotonic() - started
        remaining = args.run_seconds - elapsed
        if remaining <= 0:
            break
        time.sleep(min(args.poll_seconds, remaining))

    # 落盘
    state["runs_total"] = int(state.get("runs_total", 0)) + 1
    state["last_run"] = {
        "run_id": run_id,
        "started_at_utc": iso_utc(now_utc() - timedelta(seconds=time.monotonic() - started)),
        "ended_at_utc": iso_utc(now_utc()),
        "polls": polls,
        "changes": changes_logged,
        "errors": errors,
        "last_error": last_error,
        "run_seconds": args.run_seconds,
        "poll_seconds": args.poll_seconds,
    }
    atomic_write(state_path, json.dumps(state, ensure_ascii=False, indent=1) + "\n")

    events = read_events(events_path)
    atomic_write(report_path, render_report(state, events))

    print(
        f"[{iso_bj(now_utc())} 北京] 本轮结束 polls={polls} changes={changes_logged} errors={errors}",
        flush=True,
    )
    return 0 if polls > 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="金豆荚任务配额刷新探测脚本")
    ap.add_argument("--origin", default=os.environ.get("HQ_ORIGIN", DEFAULT_ORIGIN))
    ap.add_argument("--username", default="")
    ap.add_argument("--password", default="")
    ap.add_argument("--run-seconds", type=float, default=float(os.environ.get("PROBE_RUN_SECONDS", "255")))
    ap.add_argument("--poll-seconds", type=float, default=float(os.environ.get("PROBE_POLL_SECONDS", "15")))
    ap.add_argument("--data-dir", default=os.environ.get("PROBE_DATA_DIR", "data"))
    ap.add_argument("--report", default=os.environ.get("PROBE_REPORT", "REPORT.md"))
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args()
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
