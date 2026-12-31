# B9 构造示例评估与风险说明

> 本文件是构造示例评估与风险说明（REPORT），对应 `book/track-b/09-ab-experiment-causal.qmd` 的 `b09` 合成夹具。
> **合成夹具，不是数据集；不用于业务读数、不进入案例圣经。**
> 本章未实跑命令（沙箱未授予执行权限）；以下读数口径为预期，实测值待调度方回填 `RUNS.md`。

## 1. 数据生成口径

- 生成器：`data.py` 的 `generate(seed=9101)`；运行时生成、不落盘；同一 seed 两次生成完全一致。
- 规模（区间）：实验单位 6,000（`low_base`/`high_base` 各 3,000，层内 50/50 随机分流）；日汇总 14 行；观察性面板 12,000（`parallel`/`violation` 各 6,000）；失配夹具翻转 300 个处理组单元。
- ID：`XU…`（实验单位，`XU0001`–`XU6000`）、`XR…`（日汇总，`XR0001`–`XR0014`）、`XO…`（观察性面板，`XO0001`–`XO12000`）；前缀口径是“开头连续字母”，与已登记前缀逐 token 比对不重叠（例如 `XU` ≠ `X`）。
- 教学构造：
  - 实验夹具：两个分层按 50/50 精确随机分流；分群提升 `core=0.04`、`high_intent=0.25`、`low_intent=0`；早期窗口（第 1–3 天）额外 +0.08、晚期窗口（第 10–14 天）额外 −0.07（新奇/首因对照）；
  - 护栏字段 `negative_feedback` 是合成教学字段：`units`（护栏退化版）处理组 0.048、对照组 0.030；`clean_units`（干净版）处理组 0.026、对照组 0.030；按固定数量在组内随机放置；
  - 观察性面板：低基线层更常被处理（0.8 vs 0.2）；`parallel` 场景处理组 `post` 相对基线增加 0.10（`OBS_EFFECT=0.10`）；`violation` 场景处理组 `pre2` 相对基线增加 0.14（`OBS_PRETREND_SHIFT=0.14`），`post` 相对基线增加 0.12（`OBS_VIOLATION_POST=0.12`），即从 `pre2` 到 `post` 回落 0.02，用来构造预趋势违例；
  - 失配夹具：把 300 个处理组单元改为对照组；
  - `split` 按（分组 × 分群）前半 `train`、后半 `eval`。
- 不复用案例圣经、基础册第 25 章预演与 P5-B 模拟 A/B 的字段、seed 与读数；不新增数据事实/字段/ID/schema/seed/gold；不改本目录外任何已登记教学数据或 `docs/case-shiguang.md`。

## 2. 方法口径

- 哈希分流（`design.py`）：`sha256(f"{salt}:{unit_id}")` 前 64 位映射到 `[0, 1)`；`< treatment_share` 为 treatment；同一 `unit_id` 稳定落桶；默认 salt `b09-bucket-salt`。
- 分层随机：按 `stratum` 分层，层内 50/50 shuffle（seed 9102）。
- SRM：观测计数 vs 期望比例（默认 50/50）的卡方检验，df=1，`p < 0.001` 判 `invalid_srm`，否则 `ok`；总数为 0 时 `skip`。
- 样本量与功效：两比例、每组等量正态近似公式；`power` 同时给 MDE 0.5x/1.0x/1.5x 的样本量对照与达到的功效。
- AA 模拟：`AA_SEED=9121`，默认每组 500、2000 次，无真实差异下统计 `p < 0.05` 的比例；`within_band` 要求 0 ≤ rate ≤ 0.15。
- 两比例检验：Wald 差值区间 + 合并比例 z 检验；Wilson 区间只读调用公共评测包 `intervals.py`；正态分位数用二分法反解 Φ；卡方只实现 df=1（`erfc(√(x/2))`）。
- 结果解读（`experiment.py`）：主指标按 bucket 汇总；护栏 `degraded` 要求处理组护栏率高于对照组超过余量 0.005 且 p<0.05；新奇/首因用早期/晚期/全周期差值对比；分层 vs 合并用每层差值与对照组层占比加权，`reversal` 在合并方向与各层方向相反时置 true（随机化后的实验夹具 `strata`/`segments` 为 `reversal=false`；辛普森式反转演示在 `causal` 的 `naive_strata` 与 `tests/test_b09.py` 的构造例）。
- 决策状态：`DECISION_STATES` 按判定顺序固定 5 个 `invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`（判定顺序 SRM → 护栏 → 不显著 → 低于阈值（业务阈值 0.01）→ 待长期确认）；不输出 `ship`，不设 `ship_pending_guardrail`。
- DID（`causal.py`）：`did = (treated_post − treated_pre) − (control_post − control_pre)`（默认 `pre2`/`post`）；预趋势检查用 `(treated_pre2 − treated_pre1) − (control_pre2 − control_pre1)`，绝对值超过 0.07 时 `parallel_trend_warning=true`；并与朴素 post 比较对照；`naive_strata` 按 `segment`（low/high）分层给出各组 post 均值差，观察性面板合并差值 < 0、各层差值 > 0（`reversal=true`，辛普森式反转）。ITS 与倾向得分 IPW 不进主线。
- Uplift（`uplift.py`）：双模型差分；特征为截距 + 是否 high_base + 是否 high_intent + 是否 core；在 `train` 段按 bucket 分别拟合逻辑回归，在 `eval` 段预测 `u = p_treatment − p_control`；按 uplift 排序做 10 个分位，输出每桶组别转化率与观测增量 `observed_uplift`、高分群占比；`summary` 给最高/最低分位观测增量、`spread` 与 `top_high_intent_share`。

## 3. 构造示例检查项与读数

| 检查项 | 命令 | 预期 | 说明 |
|---|---|---|---|
| 夹具可复现与 seed | `check` | `reproducible=true`、`seed_fixed=true`、`seed_not_case_bible=true` | `GEN_SEED=9101`、`AA_SEED=9121` |
| ID 前缀与字段 | `check` | `id_prefix_ok=true`、`not_case_bible_fields=true` | `XU`/`XR`/`XO`，不复用第 25 章字段 |
| 分流与 SRM | `check`、`experiment` | `srm_normal_ok=true`、`srm_mismatch_invalid=true` | 失配夹具判 `invalid_srm` |
| AA 与功效 | `check`、`power`、`aa` | `aa_false_positive_in_band=true`、`sample_size_monotonic=true`、`sample_size_increases_with_power=true` | 实测值待回填 |
| 结果解读与决策状态 | `experiment` | `decision=guardrail_regression`、`mismatched=invalid_srm`、`clean=ship_pending_long_term` | 5 个状态名称一致 |
| DID 与预趋势 | `causal` | `pretrend_warning_only_violation=true`、`causal_naive_strata_reversal=true` | 平行/违例对照；观察性面板 `naive_strata` 合并为负、各层为正（辛普森式反转） |
| Uplift | `uplift` | `uplift_top_bin_higher_than_bottom=true`、`uplift_bins_complete=true` | 十分位观测增量待回填 |
| 工程门 | `pytest`/`ruff`/`compileall` | 待调度方实跑 | 未跑项标“未验证” |

## 4. 限制与不适用项

- 合成实验/观察性夹具是小规模、按参数模板构造的测试夹具，不是平台真实实验、分流日志或业务指标；不用于推断线上效果、延迟、吞吐、成本或选型结论。
- 哈希分流、分层随机、SRM、AA、样本量/功效、两比例检验、逻辑回归、DID 与双模型 uplift 均为教学最小实现，不是生产实验平台、统计平台或因果库；不处理多臂/析因/序贯设计、CUPED、工具变量、断点回归、合成控制、双重机器学习等。
- ITS 与倾向得分 IPW 只在 L1 概念层与 L3 选做；不进 L2 统一验收、必做练习与主测试。
- 护栏事件为合成教学字段，不是平台护栏规则或阈值；决策状态不输出 `ship`；合成夹具读数不能当平台实验结论。
- 本轮未实跑命令（沙箱未授予执行权限），所有预期读数以调度方 `RUNS.md` 为准。
