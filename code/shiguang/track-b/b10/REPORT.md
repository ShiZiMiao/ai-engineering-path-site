# B10 构造示例评估与风险说明

> 本文件是构造示例评估与风险说明（REPORT），对应 `book/track-b/10-business-metrics-experiment.qmd` 的 `b10` 合成夹具。
> **合成夹具，不是数据集；不用于业务读数、不进入案例圣经。**
> 写作环境未实跑命令；以下读数口径为预期，实测值请读者或调度方复跑后填入 `RUNS.md`。

## 1. 数据生成口径

- 生成器：`data.py` 的 `generate(seed=10101)`；运行时生成、不落盘；同一 seed 两次生成完全一致。
- 规模（以代码为准）：指标口径 6 条（`XM0001`–`XM0006`，含 `conversion_rate` 的 `v1`/`v2` 两版）；按天/分群记录 63 行（`XD0001`–`XD0063`，21 天 × 3 个分群）；长期队列 5 个共 70 行（`XH0001`–`XH0005`，每行按 treated/holdout 分）；实验登记 8 条（`XP0001`–`XP0008`）。
- ID：`XM…`、`XD…`、`XH…`、`XP…`；前缀口径是“开头连续字母”token，与已登记前缀及上一章 `XU`/`XR`/`XO` 逐 token 比对不重叠。
- 教学构造：
  - 指标口径：`conversion_rate` v1 用 `eligible_users` 做分母，v2 用 `eligible_users_strict`（排除异常会话）；`complaint_rate` 是合成教学护栏定义，不是平台护栏规则或阈值；
  - 日记录：第 15 天起 `definition_version` 从 v1 切到 v2；第 17 天 `tracking_gap`、第 18 天 `late_report`、第 19 天 `duplicate_events`；分群 `new` 第 8 天起 `eligible_users` 放大 1.4–1.5 倍、转化率下调（结构变化）；分群 `pilot` 每行 `eligible_users=8`（低于切片下限）；`amount` 带小幅正态抖动（`rng.normal(0, 0.004)`）；
  - 长期队列：XH0001 处理组率从 0.150 衰减到 0.103（holdout 固定 0.100）；XH0002 稳定在 0.149–0.151；XH0003 只有 3 周（观察周数不足）；XH0004 衰减、对应非 `ship_pending_long_term` 实验；XH0005 衰减、对应 `not_significant` 实验；
  - 实验登记：XP0001 与 XP0002 同属 `L1_homepage`、时间重叠且占用 0.65+0.45>1；XP0003（L2_search，running，占 0.60）与 XP0004（L2_search，draft，占 0.50）不同时活跃；XP0005（L3_ads，archived，占 0.10）与 XP0006（L3_ads，readout，占 0.10，缺报告）；XP0007 由 `readout` 直接变为 `running`（非法流转）且 `end_day=5` 超过截止 7 天仍未归档；XP0008（L4_growth，archived，`not_significant`，观察与实验方向不一致样例）。
- 不复用案例圣经、基础册第 25 章预演与 P5-B 模拟 A/B 的字段、seed 与读数；不新增数据事实/字段/ID/schema/seed/gold；不改本目录外任何已登记教学数据或 `docs/case-shiguang.md`。

## 2. 方法口径

- 口径校验（`catalog.py`）：必填字段（metric_id/key/name/kind/unit/numerator/window_days/dedup_rule/attribution_window_days/source/version/owner）；`rate`/`ratio` 必须有 denominator、`rate` 的 unit 必须是 `ratio`；`window_days` 为正整数、`attribution_window_days` 为非负整数；`dedup_rule` 属于 `{user, user_day, order, session}`；`(key, version)` 唯一；`XM` 前缀唯一且只含 `XM`。
- 指标树：通用教学抽象结构 `成交额类 = 流量 × 转化率 × 客单价`；干净窗口（第 1–7 天、v1）内 `流量 × 转化率 × 客单价` 与 `reported_gmv` 在容差 `max(1.0, 1% × amount)` 内一致。
- 看板（`dashboard.py`）：按天汇总（Wilson 区间只读调用公共包，`Z_95=1.96`）；转化率分母按当天口径版本取（v1 用 `eligible_users`，v2 用 `eligible_users_strict`），每日输出 `denominator` 与 `denominator_field`；口径版本变化日标 `not_comparable`，含 `quality_flag` 的日标 `data_gap`，只在 `status="ok"` 的干净日检查分群分母相对上日变化是否超过 25%（超过记 `denominator_shift`；缺口/延迟/重复日不报，避免埋点问题副作用）；分群切片取 `definition_version=="v1"` 且 `quality_flag is None` 的 v1 干净窗口，样本低于 `MIN_SLICE_N=200` 标 `small_slice`；有排除日时 `daily_change_allowed=false`。
- 描述性拆解（`attribution.py`）：比率拆解 `delta = (O1−O0)/E0 + [r1 − O1/E0]`，且 `structure_effect + within_effect = delta`（结构贡献 = `Δweight × old_rate`，层内贡献 = `new_weight × Δrate`）；分母按指定 `version` 取（v2 用 `eligible_users_strict`），输出 `denominator_field`；乘法树按固定顺序替换因子（先流量、再转化率、最后客单价），流量同样按版本取分母字段；前置检查要求两窗均为指定口径版本且无 `quality_flag`，否则返回 `ok=false`、`reason="先查口径/数据质量，不拆解"`。
- 长期观察（`longterm.py`）：周度差值 = treated 率 − holdout 率；累计增量 = 差值之和；周数 < 6 判 `pending`；峰值与末周差 > 0.005 判 `decayed`，否则 `stable`；观察 vs 实验对照先查实验窗口覆盖的口径版本（`window_caliber_versions`，所有 case 都带该字段）：窗口跨口径改版（同时含 v1/v2，如 XP0001 第 1–16 天、XP0002 第 10–20 天）标 `not_comparable` 且 `direction="unavailable"`；`invalid_srm`/`guardrail_regression`/无决策状态或无队列的实验标 `not_comparable`；其余按实验方向与首周观察差值方向给 `consistent`/`inconsistent`（XP0005 为 `comparable`+`consistent`，XP0008 为 `inconsistent`）。
- 治理检查（`governance.py`）：同层活跃（running/readout）实验时间重叠 → `conflicts`；同层占用比例之和 > 1.0 → `quota_exceeded`；生命周期合法流转 `draft→running→readout→archived`，其余 → `invalid_transitions`（`reason` 形如 `illegal_transition:...`/`unknown_status:...`）；终态缺报告 → `missing_reports`；活跃且 `AS_OF_DAY − end_day > OVERDUE_DAYS` → `overdue_unarchived`；`ship_pending_long_term` 加 `decayed` 的输出 `long_term_actions` 与 `registry[].long_term_action`（“长期衰减，转复核/回退/复盘行动项”），不改 `decision_state`。
- 报告（`report.py`）：`DECISION_STATES` 固定 5 个（`invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`），不输出 `ship`；`LONG_TERM_STATUSES = ("pending", "stable", "decayed")` 独立于决策状态；`ship_pending_long_term` + `decayed` 时 `decision_state` 不变，只写“长期衰减，转复核/回退/复盘行动项”；主指标口径卡按窗口口径版本选取（单版本窗口取该版本卡，跨版本窗口回退 v1 并标跨改版），`caliber_consistent` 只在窗口版本与主指标卡版本一致时为 true；字段含 `hypothesis`、`design_summary`、`prechecks`（只引用上一章先验检查与样本量/区间、本报告不复算）、`metric_calibers`、`decision_state`、`long_term_status`、`long_term_note`、`caliber_versions_in_window`、`caliber_cross_version`、`caliber_consistent`、`caliber_note`、`data_sources`、`followups`、`limitations`。

## 3. 构造示例检查项与读数

| 检查项 | 命令 | 预期 | 说明 |
|---|---|---|---|
| 夹具可复现与 seed | `check` | `reproducible=true`、`seed_fixed=true`、`seed_not_registered=true` | `GEN_SEED=10101` |
| ID 前缀与字段 | `check` | `id_prefix_ok=true`、`prefixes_exact=true`、`prefixes_disjoint=true`、`not_other_chapter_fields=true` | `XM`/`XD`/`XH`/`XP`，不与已登记及 `XU`/`XR`/`XO` 重叠 |
| 口径与指标树 | `tree`、`check` | `definitions_valid=true`、`tree_consistent=true`、`guardrail_bound=true` | 教学抽象结构，不绑定平台事实 |
| 看板标记 | `dashboard`、`check` | `seen_not_comparable_day=true`、`seen_data_gap_day=true`、`seen_denominator_shift=true`、`small_slice_flagged=true` | 口径切换日、缺口日、第 8 天 new 结构变化（缺口/延迟/重复日不报）、pilot 小切片 |
| 描述性拆解与拒绝 | `attribution`、`check` | `attribution_clean_ok=true`、`attribution_consistent=true`、`attribution_cross_version_refused=true`、`attribution_gap_refused=true`、`product_tree_consistent=true` | 前置不通过即拒绝；不是因果 |
| 长期观察 | `longterm`、`check` | `longterm_statuses=true`、`longterm_holdout_present=true`、`observation_direction_cases=true`、`observation_not_comparable_present=true` | XH0001 decayed / XH0002 stable / XH0003 pending；XP0001/XP0002 跨口径标不可比，XP0005 一致，XP0008 不一致 |
| 实验治理 | `governance`、`check` | `governance_conflict=true`、`governance_quota_exceeded=true`、`governance_invalid_transition=true`、`governance_missing_report=true`、`governance_overdue=true`、`governance_long_term_action=true`、`orthogonal_layers=true` | 互斥、配额、生命周期、缺报告、超期、长期衰减行动项、正交层 |
| 决策状态与长期字段 | `report`、`check` | `decision_states_fixed=true`、`no_ship_state=true`、`long_term_statuses_fixed=true`、`decayed_sample_keeps_state=true`、`report_longterm_consistent=true`、`report_cross_version_flagged=true` | 5 个枚举不改名、不输出 `ship`；长期衰减样例不改 `decision_state`；XP0001/XP0002 窗口跨口径标 `caliber_cross_version=true` |
| 工程门 | `pytest`/`ruff`/`compileall` | 待调度方实跑 | 未跑项标“未验证” |

## 4. 限制与不适用项

- 合成指标夹具是小规模、按参数模板构造的测试夹具，不是平台真实指标、看板或实验记录；不用于推断线上效果、延迟、吞吐、成本或选型结论。
- 指标树、口径校验、看板、描述性拆解、长期观察、实验登记治理与报告均为教学最小实现，不是生产指标平台、语义层、实验平台或 BI 看板；不处理实时指标管道、权限与租户、看板前端、真实分流服务。
- 指标拆解是描述性拆解，不是因果；不实现因果推断、增量模型或 uplift；观察性指标不能替代随机实验。
- 数据质量与指标漂移只讲指标层五类原因；特征/分数 PSI 与漂移回链上一章，平台告警/SLO/事故复盘留《监控与 MLOps》。
- 决策状态固定为上一章 5 个枚举，本章不新增、不改名、不输出 `ship`；长期状态独立于决策状态。
- 分流哈希、SRM/AA、样本量与统计检验见上一章，本章不重做；治理只做规则层。
