# B10 业务指标与实验体系：合成指标夹具上的指标树、看板、描述性拆解、长期观察、实验治理与报告

> **数据声明**：本目录 `data.py` 运行时生成合成指标夹具，是**合成夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 `GEN_SEED=10101`；ID 用泛化顺序编号，前缀 `XM`（指标口径）、`XD`（按天/分群记录）、`XH`（长期/holdout 队列）、`XP`（实验登记），按“开头连续字母”字母 token 判定，与已登记前缀逐 token 比对不重叠，也不与上一章 `XU`/`XR`/`XO` 重叠；本章使用独立运行时合成夹具，不复用其他章预演/模拟教学集的字段、seed 与读数。所有读数只作本机复跑演示，不是平台结论，也不作为验收标准答案。本目录不调用真实指标平台/实验平台/BI/外部 API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 10 章（B10）的专属代码：合成指标夹具、口径校验与指标树、看板汇总、描述性拆解、长期观察与 holdout、实验登记治理与报告，以及测试与文档。Python 3.12；纯 Python/NumPy、CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 pandas/scipy/statsmodels/scikit-learn/PyTorch、实验平台 SDK、消息队列、数据库或外部服务。

## 1. 目录

```text
code/shiguang/track-b/b10/
├── README.md            # 本文件
├── requirements.txt     # numpy、pytest、ruff
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成夹具（固定 GEN_SEED=10101；不是数据集）
├── catalog.py           # 口径校验、指标树、护栏绑定
├── dashboard.py         # 看板汇总、Wilson 区间、切片下限、可比性/漂移标记
├── attribution.py       # 比率与乘法树的描述性拆解（前置不通过拒绝）
├── longterm.py          # 长期累计、衰减判定、holdout、观察 vs 实验对照
├── governance.py        # 实验登记治理检查（互斥/正交/配额/生命周期/报告）
├── report.py            # 最小实验报告、决策状态与独立长期字段
├── metrics.py           # 公共评测包只读别名加载（Wilson 区间）
├── main.py              # CLI：check / tree / dashboard / attribution / longterm / governance / report
├── practice.py          # 5 个自选 TODO；不做时 pytest.skip（5 skipped 是预期）
├── tests/               # pytest：数据、口径、树、看板、拆解、长期、治理、报告、CLI
├── REPORT.md            # 构造示例评估与风险说明
├── RUNS.md              # 实际跑过的命令与结果（未跑标“未验证”）
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成夹具，不是数据集**；固定内部 `GEN_SEED=10101`，不落盘 |
| ID 前缀 | `XM`（指标口径）、`XD`（日/分组指标）、`XH`（长期/holdout 队列）、`XP`（实验登记）；按“开头连续字母”判定（`XM0001 -> XM`），清单在 `data.PREFIXES`/`data.REGISTERED_PREFIXES`，测试逐 token 断言与已登记前缀及上一章前缀不交 |
| 规模（以代码为准） | 指标口径 6 条（含 `conversion_rate` 的 v1/v2 两版）；按天/分群记录 63 行（21 天 × 3 个分群）；长期队列 5 个共 70 行（每行按 treated/holdout 分）；实验登记 8 条 |
| 口径字段 | `metric_id`、`key`、`name`、`kind`、`unit`、`numerator`、`denominator`、`window_days`、`dedup_rule`、`attribution_window_days`、`filter_rule`、`source`、`version`、`owner`、`change_note` |
| 日记录字段 | `record_id`、`day`、`segment`、`eligible_users`、`eligible_users_strict`、`orders`、`amount`、`complaints`、`definition_version`、`quality_flag` |
| 长期队列字段 | `cohort_id`、`experiment_id`、`week`、`group`（treated/holdout）、`n`、`successes` |
| 实验登记字段 | `experiment_id`、`layer`、`hypothesis`、`primary_metric`、`guardrail_metric`、`start_day`、`end_day`、`previous_status`、`status`、`traffic_share`、`decision_state`、`long_term_status`、`report_id`、`experiment_lift` |
| 教学构造 | ① 第 15 天起口径从 `v1` 切到 `v2`（`not_comparable`）；② 第 17–19 天分别是埋点缺失、延迟上报、重复事件（`data_gap`）；③ 分群 `new` 第 8 天起分母结构变化（`denominator_shift`）；④ 分群 `pilot` 样本低于切片下限（`small_slice`）；⑤ 长期队列 XH0001 衰减、XH0002 稳定、XH0003 周数不足（`decayed`/`stable`/`pending`）；⑥ 实验 XP0001 与 XP0002 同层重叠且配额超限、XP0007 流转非法且超期未归档、XP0006 缺报告；⑦ XP0001 是 `ship_pending_long_term` 加 `decayed` 的固定样例 |
| 决策状态 | 与上一章同名、同序的 5 个枚举：`invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`；**本章不输出 `ship`**；长期结果用独立字段 `long_term_status`，取值 `pending`/`stable`/`decayed`（常量 `LONG_TERM_STATUSES`），与 `decision_state` 并列、不计入 5 个状态；遇到 `ship_pending_long_term` 加 `decayed` 时 `decision_state` 不变，只写“长期衰减，转复核/回退/复盘行动项” |
| 参数（教学假设，不是平台规则） | `MIN_SLICE_N=200`；`OVERDUE_DAYS=7`、`AS_OF_DAY=21`；`QUOTA_LIMIT=1.0`；`DECAY_THRESHOLD=0.005`、`MIN_LONGTERM_WEEKS=6`；分母变化阈值 `0.25`；护栏教学阈值 `0.03`；这些都不是平台护栏规则或阈值 |
| 与公共模块 | Wilson 区间只读复用 `code/shiguang/common/evaluation/intervals.py`（按路径别名 `common_eval_intervals` 加载，不复制、不改写）；口径校验、看板、拆解、长期累计与治理检查在本目录本地实现 |
| 治理边界 | 治理只做规则层（登记、分层互斥/正交、流量配额、生命周期、缺报告/超期归档、报告生成）；分流哈希、SRM/AA、样本量与统计检验见上一章，本目录不重做、不引入分流库或平台 SDK |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集”；“指标拆解 / 描述性归因”是描述性拆解，不是因果 |
| 边界 | 不实现生产级指标平台/语义层/实验平台/BI 看板；不调用真实服务/API/GPU/联网；不写平台结论或业务提升百分比 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b10
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b10
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

只读阅读路径可不装依赖；L1 验收需按 README 跑通并装 NumPy（pytest/ruff 为开发依赖，首次安装联网，之后运行离线）。

## 4. 命令与预期输出

```powershell
cd code/shiguang/track-b/b10
python main.py check
python main.py tree
python main.py dashboard
python main.py attribution
python main.py longterm
python main.py governance
python main.py report
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准；正文不预填读数，见 `RUNS.md`）：

- 所有子命令都把 JSON 打印到终端；加 `--out <路径>` 时同时写入文件（默认不写）。
- `check`：退出码 0，JSON `status="pass"`；`checks` 含 `reproducible`、`seed_fixed`（`GEN_SEED=10101`）、`seed_not_registered`、`id_prefix_ok`、`prefixes_exact`、`prefixes_disjoint`、`not_other_chapter_fields`、`definition_keys_fixed`、`experiment_keys_fixed`、`definitions_valid`、`tree_consistent`、`guardrail_bound`、`seen_not_comparable_day`、`seen_data_gap_day`、`seen_denominator_shift`、`small_slice_flagged`、`wilson_available`、`attribution_clean_ok`、`attribution_consistent`、`attribution_cross_version_refused`、`attribution_gap_refused`、`product_tree_consistent`、`longterm_statuses`、`longterm_holdout_present`、`observation_direction_cases`、`observation_not_comparable_present`、`governance_conflict`、`governance_quota_exceeded`、`governance_invalid_transition`、`governance_missing_report`、`governance_overdue`、`governance_long_term_action`、`report_cross_version_flagged`、`orthogonal_layers`、`decision_states_fixed`、`no_ship_state`、`long_term_statuses_fixed`、`decayed_sample_keeps_state`、`report_longterm_consistent`、`no_network_no_sdk`、`fixture_declared`、`clean_terms`；输出含 `decision_states`（5 个）与 `long_term_statuses`（3 个）以及“不是数据集”声明。
- `tree`：`catalog` 给口径校验结果（`ok=true`、`checked=6`、`issues={}`）；`tree` 给乘法树校验（`consistent=true`，因子 `traffic`/`conversion_rate`/`aov` 与 `reported_gmv`）；`guardrail` 给护栏绑定（`key=complaint_rate`、`bound_to=orders`、`over_threshold`）。
- `dashboard`：`daily` 按天给 `definition_version`、`quality_flag`、`status`（`ok`/`not_comparable`/`data_gap`）、`eligible_users`/`denominator`/`denominator_field`/`orders`/`conversion_rate`/`wilson_low`/`wilson_high`（分母按当天口径版本取：v1 用 `eligible_users`，v2 用 `eligible_users_strict`）；`slices` 给分群切片与 `small_slice`；`anomalies` 给 `not_comparable`/`data_gap`/`denominator_shift`（分母结构变化只在 `status="ok"` 的干净日检查，缺口/延迟/重复日不报）；`excluded_days` 与 `daily_change_allowed=false`。
- `attribution`：`attribution.clean_window` 给 `delta`、`numerator_contribution`/`denominator_contribution`、`structure_contribution`/`within_contribution`、`reconstructed_delta`、`denominator_field` 与 `note`（描述性拆解，不是因果）；`cross_version_refused` 与 `gap_window_refused` 给 `ok=false` 与 `problems`；`product_tree` 给 `contributions`（traffic/conversion_rate/aov）与还原校验。
- `longterm`：`cohorts` 每队列给 `weeks_observed`、`lifts`、`status`（`decayed`/`stable`/`pending`）、`drop_from_peak`、`cumulative_lift`、`holdout_present`、`decay_action`；`observation_vs_experiment.cases` 给 `consistent`/`inconsistent`/`not_comparable` 三类对照，所有 case 都带 `caliber_versions_in_window`；窗口跨口径改版（如 XP0001 1–16 天、XP0002 10–20 天覆盖 v1→v2）标 `not_comparable`、`direction="unavailable"`；XP0005 在 v1 窗口内 `comparable` 且 `consistent`；XP0008 `inconsistent`。
- `governance`：`governance` 给 `conflicts`（XP0001/XP0002 同层重叠）、`quota_exceeded`（L1_homepage 占用和 > 1）、`invalid_transitions`（XP0007）、`missing_reports`（XP0006）、`overdue_unarchived`（XP0007）、`long_term_actions`（XP0001 长期衰减行动项）、`orthogonal_layers=true`；`registry` 给实验列表摘要（`decision_state` 与 `long_term_status` 并列，`long_term_action` 给衰减行动项）。
- `report`：`decayed_sample` 给 `decision_state="ship_pending_long_term"`、`long_term_status="decayed"`、`action="长期衰减，转复核/回退/复盘行动项"`、`decision_state_unchanged=true`；`reports` 每份含 `hypothesis`、`design_summary`、`prechecks`（只引用上一章，不复算）、`metric_calibers`、`decision_state`、`long_term_status`、`long_term_note`、`caliber_versions_in_window`、`caliber_cross_version`、`caliber_consistent`、`caliber_note`、`data_sources`、`followups`、`limitations`；XP0001/XP0002 的 `caliber_cross_version=true` 并提示先按统一口径重算；XP0005 的 `caliber_consistent=true`；`consistency` 给 `longterm_mismatches=[]`。
- `pytest`：`tests/test_b10.py` 主测试通过；`tests/test_practice.py` 5 条自选 TODO 不做时默认 skipped（5 skipped 是预期结果）。5 个 TODO（函数名 → 测试）：`validate_definition` → `test_validate_definition`、`comparable_status` → `test_comparable_status`、`decompose_ratio_change` → `test_decompose_ratio_change`、`cumulative_lift` → `test_cumulative_lift`、`governance_issues` → `test_governance_issues`；填写 `practice.py` 对应函数后逐个删掉 `tests/test_practice.py` 的 `pytest.skip`。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。
- 运行时间：CPU-only，各子命令按秒量级；实际耗时记在 `RUNS.md`。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 公共 Wilson 区间只读复用 `code/shiguang/common/evaluation/intervals.py`：按文件路径以别名 `common_eval_intervals` 加载 `wilson_interval`，加载时临时处理公共 `intervals.py` 对同目录 `metrics` 的引用（加载后恢复 `sys.modules["metrics"]`），不复制、不改写公共包；口径校验、看板、拆解、长期与治理在各自模块本地实现。
- 指标树是通用教学抽象结构：`成交额类 = 流量 × 转化率 × 客单价`，不绑定任何平台事实；不借用案例圣经口径与读数。
- 描述性拆解：比率拆解验证 `分子贡献 + 分母贡献 = delta` 与 `结构贡献 + 层内贡献 = delta`；乘法树验证三因子贡献还原总变化；口径版本不一致或窗口含 `quality_flag` 时返回 `ok=false` 并拒绝拆解；结论明确“描述性，不是因果”。
- 长期观察：周度差值 = treated 率 − holdout 率；周数不足 `MIN_LONGTERM_WEEKS` 判 `pending`；峰值与末周差超过 `DECAY_THRESHOLD` 判 `decayed`，否则 `stable`；只有 `decision_state == "ship_pending_long_term"` 且 `decayed` 时输出“长期衰减，转复核/回退/复盘行动项”，不改 `decision_state`；观察 vs 实验对照先查 `window_caliber_versions`，窗口跨口径改版（如 XP0001、XP0002 覆盖 v1→v2）标 `not_comparable`。
- 治理检查：同层 `running`/`readout` 实验时间重叠记入 `conflicts`；同层占用比例之和超过 1.0 记入 `quota_exceeded`；生命周期只允许 `draft→running→readout→archived`，其余记入 `invalid_transitions`（`reason` 形如 `illegal_transition:...`/`unknown_status:...`）；终态（`readout`/`archived`）缺 `report_id` 记入 `missing_reports`；活跃实验超过 `OVERDUE_DAYS` 未归档记入 `overdue_unarchived`；`long_term_actions` 与 `registry[].long_term_action` 输出长期衰减行动项。
- 报告字段：`hypothesis`、`design_summary`、`prechecks`（只引用上一章先验检查与样本量/区间，本报告不复算）、`metric_calibers`、`decision_state`、`long_term_status`、`long_term_note`、`caliber_versions_in_window`、`caliber_cross_version`、`caliber_consistent`、`caliber_note`、`data_sources`、`followups`、`limitations`；主指标口径卡按窗口口径版本选取（v2 窗口取 v2 卡），`caliber_consistent` 只在与窗口版本一致时为 true。
- 运行状态：以本机复跑为准；`RUNS.md` 记录命令与结果，未跑项标“未验证”。
- 本章 §1 保持通用指标与实验复盘工作日场景；不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。

## 6. 边界与不适用项

- 合成指标夹具不是数据集，不用于推断平台真实指标、业务效果、延迟、成本或选型结论；所有读数只反映本套合成夹具与固定超参。
- 指标树、口径校验、看板、描述性拆解、长期观察、实验登记治理与报告均为教学最小实现，不是生产指标平台、语义层、实验平台或 BI 看板；不处理实时指标管道、权限与租户、看板前端、真实分流服务。
- 分流哈希、SRM/AA、样本量与统计检验见上一章，本章不重做；治理只做规则层。
- 指标拆解是描述性拆解，不是因果；不实现因果推断、增量模型或 uplift；观察性指标不能替代随机实验。
- 数据质量与指标漂移只讲指标层五类原因；特征/分数 PSI 与漂移回链上一章，平台告警/SLO/事故复盘留《监控与 MLOps》。
- 决策状态固定为上一章 5 个枚举，本章不新增、不改名、不输出 `ship`；长期状态 `long_term_status` 独立于 `decision_state`。
- 不调用真实指标平台/实验平台/BI/外部服务/GPU；不把 `out/` 当数据集发布；不写版本号、价格、榜单或产品结论。
