# 金豆荚任务配额刷新探测 (hqshb quota probe)

探测 `app.hqshb.cn` 的「任务配额刷新时间」：定时轮询任务列表与每个任务的
个人可做性，把发生的变化连同**观测时间（UTC + 北京时间）和区间上界**记录到仓库里。

脚本跑在 **GitHub Actions** 上（不需要自己的电脑开机）：

- 调度：`*/5 * * * *`（每 5 分钟触发一次，GitHub 免费 runner）
- 每次运行：循环约 4 分 10 秒，每 15 秒轮询 1 次
  （`/api/user/tasks/page` + 每个任务的 `/api/user/tasks/{id}/availability`）
- 结果回写到本仓库：`data/state.json`、`data/events.jsonl`、`REPORT.md`

## 看结果

- **`REPORT.md`**：自动生成的中文报告 —— 当前任务状态、观测到的配额刷新信号
  （北京时间 + 「上一次还是旧值」的对照时间，构成一个时间区间）、刷新时刻分布、采集覆盖。
- **`data/events.jsonl`**：原始变化事件，一行一个 JSON，带 UTC / 北京时间、
  服务器 `Date` 响应头时间、以及与该变化关联的 `signals`。
- **Actions 运行日志**：仓库页面 → Actions → `quota-probe`，每次运行的 stdout。

## 会被记成「刷新信号」的变化

| 信号 | 含义 |
|---|---|
| `task_opened` | 任务状态从非 ACTIVE 变为 ACTIVE（任务开放/名额释放） |
| `task_closed` | 任务状态从 ACTIVE 变为其他（暂停/做满/下架/截止） |
| `task_added` / `task_removed` | 新任务上架 / 任务从列表消失 |
| `quota_reset` | `completedCount` 变小（计数重置）或 `targetCount` 变化 |
| `user_limit_cleared` / `user_limit_set` | 个人可做性 `limitMessage`/`status` 由有限制变为空（或反过来） |

`completedCount` 单调上涨（别人下单）视为噪声，不记事件。
其他字段（`deadline`、`status`、`autoClaim` 等）的任何变化也会记录。

两条时间什么意思：轮询间隔 15 秒，变化的真实发生时间一定在
「上次轮询正常」→「本次观测到新值」这个区间内。

## 安全

- 账号密码保存在仓库 **Actions Secrets**（`HQ_USERNAME` / `HQ_PASSWORD`），不在代码里。
- 仓库是 public 的（GitHub 免费 runner 分钟数对 public 仓库无限），
  但 Secrets 只有 Actions 运行时可读；日志里不会打印密码或 token。

## 本地运行（调试用）

```powershell
$env:HQ_USERNAME="你的账号"; $env:HQ_PASSWORD="你的密码"
python probe.py --run-seconds 60 --poll-seconds 10 --verbose
```

只依赖 Python 3.10+ 标准库，无需安装任何依赖。
