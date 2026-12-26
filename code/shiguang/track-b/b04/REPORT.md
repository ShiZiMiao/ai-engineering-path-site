# B4 构造示例评估与风险说明

> 本文件是构造示例评估与风险说明（REPORT），对应 `book/track-b/04-feature-platform.qmd` 的 `b04` 合成演示。
> **合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。** 表中读数来自 2026-12-24 本机实跑（`out/*.json` 与 `RUNS.md`）；第 1–2 轮修改（`skew` 新增 `details` 与 `fixed`）后 `out/skew.json` 待重跑刷新，其余读数不变。

## 1. 数据生成口径

- 生成器：`data.py` 的 `generate(seed=5201)`；运行时生成、不落盘；同一 seed 两次生成完全一致。
- 规模（区间）：60 用户、40 商品、5 天；每个用户约 10–30 条行为事件（`click`/`view`，带 `event_time`）；每个用户 12 个预测样本（`sample_time`、`label_time` 比 `sample_time` 晚 1–8 小时、`label` 为 0/1）。
- ID：`U001`、`P001`、`E000001`、`S000001` 泛化顺序编号，不使用已登记教学集 ID 前缀。
- 不新增数据事实/字段/ID/schema/seed/gold；不改本目录外任何已登记教学数据或 `docs/case-shiguang.md`。

## 2. 特征定义与窗口语义

- 窗口语义：所有特征统一半开区间 `(t - window_seconds, t]`；离线批量按查询时点 t 从历史事件聚合，在线增量按事件时间推进、只摄入 `event_time <= t` 的事件并淘汰 `<= t - window` 的旧事件。
- 三条合成特征定义（`registry.py` 的 `default_registry`）：
  - `user_click_count_6h`：user，6h，click，default 0，ttl 12h，streaming，v1；
  - `user_event_count_24h`：user，24h，click+view，default 0，ttl 24h，batch，v1；
  - `item_click_count_6h`：item，6h，click，default 0，ttl 12h，streaming，v1。
- 注册表校验：重名、非法 entity/value_type、非正 window/ttl、非法 refresh、空 event_types/version/owner。

## 3. 构造示例检查项与限制

| 检查项 | 命令 | 本机实跑读数（2026-12-24，`out/*.json`） | 说明 |
|---|---|---|---|
| 基线一致率（离线 vs 在线） | `python main.py platform` / `skew` | baseline：一致率 1.0、不一致 0（checks 2160） | 同一组定义、同一窗口语义下两条路径一致 |
| 偏差注入检出 | `python main.py skew` | window 0.3778（1344）、default 0.6810（689）、timezone 0.7671（503）；`fixed` 预期 1.0 | 仅教学注入：窗口翻倍、缺失默认 +1、样本时点 +1h；`details` 为第 1 轮新增（按三类各列样例）、`fixed` 为第 2 轮新增（无偏差复验），待重跑 |
| as-of 泄漏检查 | `python main.py pit` | `n_samples=720`、`samples_with_future_events=689`、`as_of_future_leaks=0`、`naive_value_changed=1524` | as-of 只读样本时点及之前窗口内事件 |
| 特征 AUC 对照 | `python main.py pit` | `user_click_count_6h`：as-of 0.5483 vs 最新快照 0.5620（positive_rate≈0.3486） | 构造演示，不构成任何业务/平台结论 |
| 在线学习对照 | `python main.py online` | online：`update_count=660`、AUC 0.5367、LogLoss 0.6506；periodic：`update_count=44`、AUC 0.5057、LogLoss 0.6579；`snapshot_pairing_ok=true` | 延迟标签配预测时快照；660 = 720 − 60（最后 60 条标签晚于最后一个样本时点才到达，回放结束前未用于更新）；44 = 660 / 15；periodic 每 15 条到达标签重训一次；教学最小实现，不是生产模型 |

## 4. 限制与不适用项

- 合成事件是独立同分布的小样本，不是平台真实日志；不用于推断线上效果、延迟、吞吐、成本或选型结论。
- 一致性检查只覆盖“同一特征定义的离线批量值 vs 在线增量/在线存储值”，不含 PSI、分布漂移监控与完整告警体系（留后续风控/监控章）。
- 在线存储为内存 KV + TTL 模拟，不接真实 KV/数据库/流处理引擎；不验证真实服务性能。
- 在线学习对照只用于说明“延迟标签必须配预测时快照”与“在线/周期更新的流程差异”，不对模型优劣下结论；`online`/`periodic` 的 AUC/LogLoss 差值只反映这套合成夹具与这两个超参。
- 第 1–2 轮修改后（`skew` 增 `details` 与 `fixed`、正文/图改为“最新快照联结”措辞）的重跑与 `quarto render` 待本机实跑；未验证项见 `RUNS.md` 与 `CHECKLIST.md`。
