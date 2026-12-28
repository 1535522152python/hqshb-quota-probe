# 部署到阿里云函数计算 FC（中国大陆节点）

`app.hqshb.cn` 只允许中国大陆网络直连（境外 TCP 全部超时），所以把探测逻辑放进
阿里云函数计算 FC：**定时触发器每 1 分钟调用一次单次探测函数**，函数把结果写回本仓库
（`data/state.json`、`data/events.jsonl`、`REPORT.md`），你在 GitHub 上直接看报告。

- 函数入口：`fc_probe.handler`（Python 事件函数）
- 代码包：[`dist/hqshb-probe-fc.zip`](../dist/hqshb-probe-fc.zip)（里面是 `probe.py` + `fc_probe.py`）
- 依赖：仅 Python 标准库
- 存储：GitHub 仓库（Git Data API 一次原子提交，不需要 OSS/数据库）

---

## 第 1 步：建一个 GitHub 令牌（给函数写仓库用）

1. 打开 <https://github.com/settings/personal-access-tokens/new>（Fine-grained token）
2. 填写：
   - **Token name**：`hqshb-fc-probe`
   - **Expiration**：1 年（到期再换一个）
   - **Resource owner**：`1535522152python`
   - **Repository access**：Only select repositories → 只勾 **`hqshb-quota-probe`**
   - **Repository permissions** → 找到 **Contents** → 选 **Read and write**
3. 点 **Generate token**，复制 `github_pat_...`（只显示一次）。
   （嫌麻烦也可以用经典 token：<https://github.com/settings/tokens/new> 勾 `repo`，但权限范围更大，不推荐。）

## 第 2 步：在阿里云 FC 创建事件函数

1. 登录 <https://fcnext.console.aliyun.com/>（函数计算 FC 3.0 控制台；首次进入按提示开通服务，选任意国内地域，如 `华东1（杭州）`）。
   新用户可先在 <https://free.aliyun.com/> 搜「函数计算 FC」领取免费试用（每月 15 万 CU，3 个月；用完后按量计费，这个量级大约每月几元以内）。
2. 左侧 **函数管理 → 函数列表 → 创建函数**，弹窗里选 **事件函数**。
3. 在「创建函数」页按下表填写：

   | 字段 | 填什么 |
   |---|---|
   | 函数名称 | `hqshb-probe` |
   | 运行环境 | Python 3.12（3.10 / 3.11 也可以） |
   | 代码上传方式 | **通过 ZIP 包上传代码** → 上传本仓库的 `dist/hqshb-probe-fc.zip` |
   | 请求处理程序（Handler / 执行入口） | `fc_probe.handler`（把默认的 `index.handler` 改掉） |
   | 规格 | 最低档即可（如 0.1 vCPU / 128 MB） |
   | 执行超时时间 | 60 秒 |
   | 环境变量 | 见下 |

   环境变量（在「高级配置 / 环境变量」或创建页对应区域逐个添加）：

   | Key | Value |
   |---|---|
   | `HQ_USERNAME` | 金豆荚账号（手机号） |
   | `HQ_PASSWORD` | 金豆荚密码 |
   | `GH_TOKEN` | 第 1 步生成的 `github_pat_...` |
   | `GH_REPO` | `1535522152python/hqshb-quota-probe` |
   | `GH_BRANCH` | `main` |

4. **定时触发器**（创建函数页的「触发器」区域；若创建页没有，就在函数创建好后进入函数 → **触发器** 页签 → **创建触发器**）：
   - 触发器类型：**定时触发器**
   - 名称：`every-1-min`
   - 版本或别名：`LATEST`
   - 触发方式：**时间间隔** → 填 `1`（每 1 分钟触发一次）
   - 其余默认 → 确定

5. 点 **创建 / 部署**。

## 第 3 步：验证

1. 在 FC 控制台函数页点 **测试函数**（或等 1 分钟让它被定时器触发），看「日志 / 调用日志」里是否出现：

   ```
   [2026-12-28 22:48:19 北京] FC 探测开始
   [result] {"ok": true, "observed_at_bj": "...", "changed": false, "signals": [], "commit": "...", "tasks": {...}}
   ```

2. 打开 <https://github.com/1535522152python/hqshb-quota-probe>：
   - `data/state.json` 的 `last_poll_bj`、`runs_total` 每分钟在涨；
   - `REPORT.md` 顶部「最近一次成功轮询」时间在刷新；
   - 出现「配额刷新信号」时会在 `data/events.jsonl` 里多一行、`REPORT.md` 里列出。

## 常见问题

- **日志里 `FC 环境变量缺失: ...`**：环境变量没配全，回控制台补上后点「部署」。
- **日志里 `HTTP 401` / `Bad credentials`**：`GH_TOKEN` 过期或没给 Contents 写权限，重新生成。
- **`login failed` / `captcha`**：账号密码错，或站点要求验证码（此时需要人工处理）。
- **写入 GitHub 偶尔超时**：函数会自动重试；三连失败时会把本次快照以 `[fallback-snapshot]` 打到 FC 日志里，下一分钟的任务会继续。
- **停止/暂停**：函数 → 触发器 → 禁用/删除定时触发器；或直接删除函数。GitHub 仓库里的历史数据不受影响。

## 费用说明

- 每 1 分钟调用 1 次 ≈ 43,200 次/月，每次执行约 1~3 秒，规格选最低档即可。
- FC 新用户免费试用为每月 15 万 CU（最长 3 个月）；试用结束后按量计费，这个量级通常每月几元以内，可在阿里云「费用中心 → 预算管理」设一个 10 元预算告警。
- GitHub 仓库只存几十 KB 的 JSON/Markdown，不产生费用。
