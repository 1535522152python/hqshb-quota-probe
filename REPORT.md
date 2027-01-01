# 金豆荚 · 任务配额刷新探测报告

- 生成时间（北京时间）：2027-01-01 15:56:43
- 最近一次成功轮询（北京时间）：2027-01-01 15:56:39
- 累计记录变化事件：15 条

> 本文件由 `probe.py` 自动生成，请勿手工编辑。

## 当前状态

| 任务ID | 任务名称 | 状态 | 频次 | 个人可做性 | 完成/目标 | 截止时间 | autoClaim |
|---|---|---|---|---|---|---|---|
| 17 | 【支付宝】短剧会员（每日重复做单） | PAUSED(已暂停) | 每人多次 | PAUSED | 126,761 / 128,500 | — | False |
| 21 | 【微信】短剧会员（每日重复做单） | PAUSED(已暂停) | 每人多次 | PAUSED | 273,977 / 276,634 | — | False |
| 23 | 【京东】风行（首单需解约，每日一次） | PAUSED(已暂停) | 每日一次 | PAUSED | 55,395 / 55,400 | 2026-12-29T23:59:59 | True |
| 27 | 【抖音】华数（签约每周续费服务） | ACTIVE(进行中) | 仅限一次 | ACTIVE | 16,065 / 18,800 | 2027-01-01T23:59:59 | True |

## 配额刷新信号（按北京时间）

| 观测到变化（北京时间） | 之前仍正常（北京时间） | 信号 | 任务 | 变化明细 |
|---|---|---|---|---|
| 2026-12-29 11:21:39 | 2026-12-29 11:16:39 | 任务重新开放 (→ACTIVE)、配额计数重置/上调 | 【京东】风行（首单需解约，每日一次） | 【京东】风行（首单需解约，每日一次）: deadline 2026-12-28T23:59:59 → 2026-12-29T23:59:59；【京东】风行（首单需解约，每日一次）: participationState None → AVAILABLE；【京东】风行（首单需解约，每日一次）: sortOrder 10 → 11；【京东】风行（首单需解约，每日一次）: status PAUSED → ACTIVE；【京东】风行（首单需解约，每日一次）: targetCount 53400 → 55400；【京东】风行（首单需解约，每日一次）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2026-12-29 14:26:39 | 2026-12-29 14:21:39 | 任务重新开放 (→ACTIVE)、配额计数重置/上调 | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: targetCount 262441 → 282441；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2026-12-29 15:26:39 | 2026-12-29 15:21:39 | 任务关闭 (ACTIVE→非ACTIVE) | 【京东】风行（首单需解约，每日一次） | 【京东】风行（首单需解约，每日一次）: participationState AVAILABLE → None；【京东】风行（首单需解约，每日一次）: sortOrder 11 → 10；【京东】风行（首单需解约，每日一次）: status ACTIVE → PAUSED；【京东】风行（首单需解约，每日一次）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2026-12-29 15:51:39 | 2026-12-29 15:46:39 | 任务关闭 (ACTIVE→非ACTIVE) | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2026-12-30 02:56:39 | 2026-12-30 02:51:38 | 任务重新开放 (→ACTIVE)、配额计数重置/上调 | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: targetCount 282441 → 262000；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2026-12-30 11:36:39 | 2026-12-30 11:31:39 | 任务关闭 (ACTIVE→非ACTIVE) | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2026-12-31 14:31:39 | 2026-12-31 14:26:38 | 新任务上架 | 【抖音】华数（签约每周续费服务） | 【抖音】华数（签约每周续费服务）: 新任务(ACTIVE) |
| 2027-01-01 00:01:39 | 2026-12-31 23:56:39 | 任务关闭 (ACTIVE→非ACTIVE) | 【抖音】华数（签约每周续费服务） | 【抖音】华数（签约每周续费服务）: participationState AVAILABLE → None；【抖音】华数（签约每周续费服务）: status ACTIVE → EXPIRED；【抖音】华数（签约每周续费服务）: 可做性.status 'ACTIVE' → 'EXPIRED' |
| 2027-01-01 13:26:40 | 2027-01-01 13:21:39 | 任务重新开放 (→ACTIVE)、配额计数重置/上调 | 【抖音】华数（签约每周续费服务） | 【抖音】华数（签约每周续费服务）: deadline 2026-12-31T23:59:59 → 2027-01-01T23:59:59；【抖音】华数（签约每周续费服务）: participationState None → AVAILABLE；【抖音】华数（签约每周续费服务）: status EXPIRED → ACTIVE；【抖音】华数（签约每周续费服务）: targetCount 16709 → 18800；【抖音】华数（签约每周续费服务）: 可做性.status 'EXPIRED' → 'ACTIVE' |
| 2027-01-01 13:51:39 | 2027-01-01 13:46:40 | 任务重新开放 (→ACTIVE)、配额计数重置/上调 | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: targetCount 262000 → 276634；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2027-01-01 13:56:39 | 2027-01-01 13:51:39 | 任务关闭 (ACTIVE→非ACTIVE) | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2027-01-01 14:36:38 | 2027-01-01 14:31:40 | 任务重新开放 (→ACTIVE) | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2027-01-01 15:41:39 | 2027-01-01 15:36:40 | 任务关闭 (ACTIVE→非ACTIVE) | 【微信】短剧会员（每日重复做单） | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |

## 刷新时刻分布（北京时间，30 分钟窗口）

| 30分钟窗口(北京) | 信号次数 | 最近观测 |
|---|---|---|
| 00:00 | 1 | 01-01 00:01:39 task_closed |
| 02:30 | 1 | 12-30 02:56:39 task_opened/quota_reset |
| 11:00 | 1 | 12-29 11:21:39 task_opened/quota_reset |
| 11:30 | 1 | 12-30 11:36:39 task_closed |
| 13:00 | 1 | 01-01 13:26:40 task_opened/quota_reset |
| 13:30 | 2 | 01-01 13:56:39 task_closed |
| 14:00 | 1 | 12-29 14:26:39 task_opened/quota_reset |
| 14:30 | 2 | 01-01 14:36:38 task_opened |
| 15:00 | 1 | 12-29 15:26:39 task_closed |
| 15:30 | 2 | 01-01 15:41:39 task_closed |

## 最近变化事件（最新 80 条）

| 观测时间（北京时间） | 变化前仍为旧值（北京时间） | 变化 |
|---|---|---|
| 2026-12-29 11:21:39 | 2026-12-29 11:16:39 | 【京东】风行（首单需解约，每日一次）: deadline 2026-12-28T23:59:59 → 2026-12-29T23:59:59；【京东】风行（首单需解约，每日一次）: participationState None → AVAILABLE；【京东】风行（首单需解约，每日一次）: sortOrder 10 → 11；【京东】风行（首单需解约，每日一次）: status PAUSED → ACTIVE；【京东】风行（首单需解约，每日一次）: targetCount 53400 → 55400；【京东】风行（首单需解约，每日一次）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2026-12-29 14:26:39 | 2026-12-29 14:21:39 | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: targetCount 262441 → 282441；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2026-12-29 15:26:39 | 2026-12-29 15:21:39 | 【京东】风行（首单需解约，每日一次）: participationState AVAILABLE → None；【京东】风行（首单需解约，每日一次）: sortOrder 11 → 10；【京东】风行（首单需解约，每日一次）: status ACTIVE → PAUSED；【京东】风行（首单需解约，每日一次）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2026-12-29 15:51:39 | 2026-12-29 15:46:39 | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2026-12-30 02:56:39 | 2026-12-30 02:51:38 | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: targetCount 282441 → 262000；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2026-12-30 11:36:39 | 2026-12-30 11:31:39 | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2026-12-31 14:31:39 | 2026-12-31 14:26:38 | 【抖音】华数（签约每周续费服务）: 新任务(ACTIVE) |
| 2026-12-31 14:56:40 | 2026-12-31 14:51:39 | 【抖音】华数（签约每周续费服务）: sortOrder 7 → 12 |
| 2027-01-01 00:01:39 | 2026-12-31 23:56:39 | 【抖音】华数（签约每周续费服务）: participationState AVAILABLE → None；【抖音】华数（签约每周续费服务）: status ACTIVE → EXPIRED；【抖音】华数（签约每周续费服务）: 可做性.status 'ACTIVE' → 'EXPIRED' |
| 2027-01-01 13:26:40 | 2027-01-01 13:21:39 | 【抖音】华数（签约每周续费服务）: deadline 2026-12-31T23:59:59 → 2027-01-01T23:59:59；【抖音】华数（签约每周续费服务）: participationState None → AVAILABLE；【抖音】华数（签约每周续费服务）: status EXPIRED → ACTIVE；【抖音】华数（签约每周续费服务）: targetCount 16709 → 18800；【抖音】华数（签约每周续费服务）: 可做性.status 'EXPIRED' → 'ACTIVE' |
| 2027-01-01 13:51:39 | 2027-01-01 13:46:40 | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: targetCount 262000 → 276634；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2027-01-01 13:56:39 | 2027-01-01 13:51:39 | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |
| 2027-01-01 14:36:38 | 2027-01-01 14:31:40 | 【微信】短剧会员（每日重复做单）: participationState None → AVAILABLE；【微信】短剧会员（每日重复做单）: status PAUSED → ACTIVE；【微信】短剧会员（每日重复做单）: 可做性.status 'PAUSED' → 'ACTIVE' |
| 2027-01-01 14:56:39 | 2027-01-01 14:51:39 | 【微信】短剧会员（每日重复做单）: category 支付1，单设备可以支付50笔，不能云闪付支付 → 支付1，单设备可以支付10笔，不能云闪付支付 |
| 2027-01-01 15:41:39 | 2027-01-01 15:36:40 | 【微信】短剧会员（每日重复做单）: participationState AVAILABLE → None；【微信】短剧会员（每日重复做单）: status ACTIVE → PAUSED；【微信】短剧会员（每日重复做单）: 可做性.status 'ACTIVE' → 'PAUSED' |

## 采集覆盖（最近 10 天，按北京时间）

| 日期(北京) | 轮询次数 | 运行次数 | 首次轮询 | 末次轮询 |
|---|---|---|---|---|
| 2026-12-28 | 13 | 13 | 2026-12-28 22:48:19 | 2026-12-28 23:56:38 |
| 2026-12-29 | 286 | 286 | 2026-12-29 00:01:38 | 2026-12-29 23:56:39 |
| 2026-12-30 | 288 | 288 | 2026-12-30 00:01:40 | 2026-12-30 23:56:40 |
| 2026-12-31 | 287 | 287 | 2026-12-31 00:01:39 | 2026-12-31 23:56:39 |
| 2027-01-01 | 192 | 192 | 2027-01-01 00:01:39 | 2027-01-01 15:56:39 |

