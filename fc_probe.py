#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
阿里云函数计算 FC（事件函数，Python 3.12）单次探测 handler。

每次被「定时触发器」唤醒（建议：时间间隔 = 1 分钟）执行一次：
  1. 登录 app.hqshb.cn → 抓快照（任务列表 + 每任务 availability）
  2. 从 GitHub 仓库（Git Data API）读 data/state.json、data/events.jsonl
  3. diff → 生成变化事件 → 重新生成 REPORT.md
  4. 用 Git Data API 一次性提交 data/state.json、data/events.jsonl、REPORT.md

环境变量（在 FC 控制台「配置 → 环境变量」里设置）：
  HQ_USERNAME   金豆荚账号
  HQ_PASSWORD   金豆荚密码
  GH_TOKEN      GitHub 访问令牌（对 hqshb-quota-probe 仓库有 Contents 读写权限）
  GH_REPO       默认 1535522152python/hqshb-quota-probe
  GH_BRANCH     默认 main
  HQ_ORIGIN     默认 https://app.hqshb.cn

依赖：只用 Python 标准库 + 同目录下的 probe.py。
执行入口：fc_probe.handler
"""
from __future__ import annotations

import base64
import json
import os
import time
import traceback
import urllib.error
import urllib.request

import probe as P

STATE_PATH = "data/state.json"
EVENTS_PATH = "data/events.jsonl"
REPORT_PATH = "REPORT.md"


class GitHubError(Exception):
    pass


class GitHubConflict(GitHubError):
    pass


class GitHub:
    API = "https://api.github.com"

    def __init__(self, token: str, repo: str, branch: str = "main"):
        self.token = token.strip()
        self.repo = repo.strip()
        self.branch = branch.strip().strip("/") or "main"

    # ------------------------------------------------------------------ #
    def _req(self, method: str, path: str, body: dict | None = None,
             timeout: float = 25.0, retries: int = 3, ok_codes=(200, 201)):
        url = self.API + path
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + self.token,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "hqshb-fc-probe",
        }
        if data is not None:
            headers["Content-Type"] = "application/json"
        last = "unknown error"
        for attempt in range(retries):
            try:
                req = urllib.request.Request(url, data=data, headers=headers, method=method)
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    raw = resp.read().decode("utf-8", errors="replace")
                    return json.loads(raw) if raw else None
            except urllib.error.HTTPError as e:
                raw = e.read().decode("utf-8", errors="replace")
                last = f"HTTP {e.code} {method} {path}: {raw[:300]}"
                if method == "PATCH" and e.code in (409, 422):
                    raise GitHubConflict(last) from None
                if e.code in (403, 429) and "rate limit" in raw.lower():
                    time.sleep(5 * (attempt + 1))
                    continue
                if e.code >= 500:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise GitHubError(last) from None
            except Exception as e:  # noqa: BLE001  网络/DNS/超时
                last = f"{type(e).__name__}: {e}"
                time.sleep(2 * (attempt + 1))
        raise GitHubError(last)

    # ------------------------------------------------------------------ #
    def read_tree(self):
        """返回 (commit_sha, tree_sha, {path: blob_sha})。"""
        ref = self._req("GET", f"/repos/{self.repo}/git/ref/heads/{urllib.request.quote(self.branch, safe='/')}")
        commit_sha = ref["object"]["sha"]
        commit = self._req("GET", f"/repos/{self.repo}/git/commits/{commit_sha}")
        tree_sha = commit["tree"]["sha"]
        tree = self._req("GET", f"/repos/{self.repo}/git/trees/{tree_sha}?recursive=1")
        files = {}
        for e in tree.get("tree", []):
            if e.get("type") == "blob":
                files[e["path"]] = e["sha"]
        return commit_sha, tree_sha, files

    def read_blob(self, sha: str) -> str:
        blob = self._req("GET", f"/repos/{self.repo}/git/blobs/{sha}")
        if blob.get("encoding") == "base64":
            return base64.b64decode(blob["content"]).decode("utf-8", errors="replace")
        return blob.get("content") or ""

    def commit_files(self, parent_sha: str, base_tree_sha: str, files: dict[str, str], message: str) -> str:
        entries = []
        for path, text in files.items():
            blob = self._req("POST", f"/repos/{self.repo}/git/blobs",
                             {"content": text, "encoding": "utf-8"})
            entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        tree = self._req("POST", f"/repos/{self.repo}/git/trees",
                         {"base_tree": base_tree_sha, "tree": entries})
        commit = self._req("POST", f"/repos/{self.repo}/git/commits",
                           {"message": message, "tree": tree["sha"], "parents": [parent_sha]})
        self._req("PATCH",
                  f"/repos/{self.repo}/git/refs/heads/{urllib.request.quote(self.branch, safe='/')}",
                  {"sha": commit["sha"], "force": False})
        return commit["sha"]


def parse_jsonl(text: str) -> list[dict]:
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _fallback_log(snap: dict) -> None:
    """GitHub 写入失败时，至少把本次快照打到 FC 日志（SLS）里，不丢数据。"""
    try:
        compact = {
            "observed_at_bj": snap.get("observed_at_bj"),
            "observed_at_utc": snap.get("observed_at_utc"),
            "tasks": {
                tid: {
                    "name": v["task"].get("name"),
                    "status": v["task"].get("status"),
                    "completedCount": v["task"].get("completedCount"),
                    "targetCount": v["task"].get("targetCount"),
                    "deadline": v["task"].get("deadline"),
                    "availability": v.get("availability"),
                }
                for tid, v in (snap.get("tasks") or {}).items()
            },
        }
        print("[fallback-snapshot] " + json.dumps(compact, ensure_ascii=False), flush=True)
    except Exception:  # noqa: BLE001
        pass


def _run_once(env: dict) -> dict:
    gh = GitHub(env["GH_TOKEN"], env.get("GH_REPO") or "1535522152python/hqshb-quota-probe",
                env.get("GH_BRANCH") or "main")
    api = P.Api(env.get("HQ_ORIGIN") or P.DEFAULT_ORIGIN, env["HQ_USERNAME"], env["HQ_PASSWORD"])

    api.login()
    snap = P.fetch_snapshot(api)

    head_sha, tree_sha, files = gh.read_tree()
    state_text = gh.read_blob(files[STATE_PATH]) if STATE_PATH in files else ""
    events_text = gh.read_blob(files[EVENTS_PATH]) if EVENTS_PATH in files else ""
    state = None
    if state_text:
        try:
            state = json.loads(state_text)
        except ValueError:
            state = None
    if not isinstance(state, dict):
        state = P.new_state()

    state["runs_total"] = int(state.get("runs_total", 0)) + 1
    event = P.apply_snapshot(state, snap, count_run=True)
    if event is not None:
        if events_text and not events_text.endswith("\n"):
            events_text += "\n"
        events_text += json.dumps(event, ensure_ascii=False) + "\n"
        print(
            f"[{snap['observed_at_bj']} 北京] 变化 ({'+'.join(event['signals']) or 'diff'}): "
            + P._changes_brief(event["changes"]),
            flush=True,
        )

    state["last_run"] = {
        "run_id": "fc-" + (env.get("FC_FUNCTION_NAME") or "fc"),
        "started_at_utc": P.iso_utc(P.now_utc()),
        "ended_at_utc": P.iso_utc(P.now_utc()),
        "polls": 1,
        "changes": 1 if event is not None else 0,
        "errors": 0,
        "last_error": None,
    }

    events = parse_jsonl(events_text)
    report = P.render_report(state, events)

    out = {
        STATE_PATH: json.dumps(state, ensure_ascii=False, indent=1) + "\n",
        EVENTS_PATH: events_text,
        REPORT_PATH: report,
    }
    commit_sha = gh.commit_files(head_sha, tree_sha, out, f"data: probe {snap['observed_at_bj']} 北京")
    return {
        "ok": True,
        "observed_at_bj": snap["observed_at_bj"],
        "changed": event is not None,
        "signals": event["signals"] if event else [],
        "commit": commit_sha[:10],
        "tasks": {tid: v["task"].get("status") for tid, v in snap["tasks"].items()},
    }


def handler(event=None, context=None):
    """FC 事件函数入口：定时触发器每次调用执行一轮探测。"""
    req = ("HQ_USERNAME", "HQ_PASSWORD", "GH_TOKEN")
    missing = [k for k in req if not os.environ.get(k)]
    if missing:
        msg = "FC 环境变量缺失: " + ", ".join(missing)
        print("[fatal] " + msg, flush=True)
        raise RuntimeError(msg)

    env = dict(os.environ)
    print(f"[{P.iso_bj(P.now_utc())} 北京] FC 探测开始", flush=True)

    snap_for_fallback = None
    last_err = None
    for attempt in range(2):
        try:
            result = _run_once(env)
            print("[result] " + json.dumps(result, ensure_ascii=False), flush=True)
            return result
        except GitHubConflict as e:
            last_err = e
            print(f"[warn] 提交冲突，重试 ({attempt + 1}/2): {e}", flush=True)
            time.sleep(1.5)
        except Exception as e:  # noqa: BLE001
            last_err = e
            traceback.print_exc()
            break

    # 走到这里说明本轮失败：把已抓到的快照落到日志里（若已抓到）
    try:
        api = P.Api(env.get("HQ_ORIGIN") or P.DEFAULT_ORIGIN, env["HQ_USERNAME"], env["HQ_PASSWORD"])
        api.login()
        snap_for_fallback = P.fetch_snapshot(api)
        _fallback_log(snap_for_fallback)
    except Exception:  # noqa: BLE001
        pass
    raise RuntimeError(f"FC 探测失败: {last_err}")


if __name__ == "__main__":
    # 本地调试：python fc_probe.py
    print(json.dumps(handler(), ensure_ascii=False, indent=1))
