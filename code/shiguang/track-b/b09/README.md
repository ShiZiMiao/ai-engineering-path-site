# B9 A/B 实验与因果：合成实验/观察性夹具上的设计、分流、SRM/AA、功效、结果解读、DID 与双模型 uplift

> **数据声明**：本目录 `data.py` 运行时生成合成实验/观察性夹具，是**合成夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 `GEN_SEED=9101`（AA 模拟使用 `AA_SEED=9121`）；实验单位 6,000（两个分层各 3,000，50/50 精确随机分流）、日汇总 14 行、观察性面板 12,000（平行趋势 6,000 + 预趋势违例 6,000）、失配夹具翻转 300 个处理组单元；ID 用泛化顺序编号（`XU…`/`XR…`/`XO…`），前缀口径是“开头连续字母”的字母 token，与已登记教学集的字母 token 逐 token 比对不重叠，不使用已登记教学集的 ID 前缀；本章使用独立运行时合成夹具，不复用基础册第 25 章预演的字段、seed 与读数。所有读数只作本机复跑演示，不是平台实验结论，也不作为验收标准答案。本目录不调用真实实验平台/线上流量/因果库/外部 API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 9 章（B9）的专属代码：合成实验与观察性夹具、哈希/分层分流、SRM 与 AA 检验、样本量与功效、主指标/护栏/新奇首因/分层辛普森对照与 5 个决策状态、DID（含预趋势）、双模型 uplift，以及测试与文档。Python 3.12；纯 Python/NumPy、CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 pandas/scipy/statsmodels/DoWhy/EconML/CausalML/scikit-learn/PyTorch、实验平台 SDK、消息队列、数据库或外部服务。

## 1. 目录

```text
code/shiguang/track-b/b09/
├── README.md            # 本文件
├── requirements.txt     # numpy、pytest、ruff
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成夹具（固定 GEN_SEED=9101；不是数据集）
├── stats.py             # 正态、两比例检验、卡方/SRM、样本量/功效、逻辑回归最小实现
├── design.py            # 哈希/分层分流、SRM、样本量与功效、AA 模拟
├── experiment.py        # 主指标/护栏、分层/辛普森、新奇/首因、5 个决策状态
├── causal.py            # DID 与预趋势检查（ITS/倾向得分不进主线）
├── uplift.py            # 双模型差分 uplift、十分位观测增量与分群摘要
├── metrics.py           # 公共评测包只读别名加载（Wilson 区间）
├── main.py              # CLI：power / aa / experiment / causal / uplift / check
├── practice.py          # 5 个自选 TODO；不做时 pytest.skip（5 skipped 是预期）
├── tests/               # pytest：数据、分流、SRM、AA、功效、实验解读、DID、uplift、CLI
├── REPORT.md            # 构造示例评估与风险说明
├── RUNS.md              # 实际跑过的命令与结果（未跑标“未验证”）
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成夹具，不是数据集**；固定内部 `GEN_SEED=9101`、`AA_SEED=9121`，不落盘 |
| ID 前缀 | `XU`（实验单位）、`XR`（日汇总记录）、`XO`（观察性面板单位）；按“开头连续字母”判定，`XU` 与已登记的 `X` 不是同一前缀；清单与比对规则在 `data.PREFIXES`/`data.REGISTERED_PREFIXES`，测试逐 token 断言不重叠 |
| 规模（区间，不作验收线） | 实验单位 6,000（`low_base`/`high_base` 各 3,000，层内 50/50 随机分流）、日汇总 14 行、观察性面板 12,000（`parallel`/`violation` 各 6,000）、失配夹具翻转 300 个处理组单元；数量以代码为准 |
| 实验单位字段 | `unit_id`、`stratum`（low_base/high_base）、`segment`（core/high_intent/low_intent）、`bucket`（control/treatment）、`day`（1–14 教学天）、`conversion`（主指标 0/1）、`negative_feedback`（护栏事件，合成教学字段）、`split`（train/eval） |
| 日汇总字段 | `day_id`、`day`、`n_control`、`n_treatment`、`control_rate`、`treatment_rate`、`diff` |
| 观察性面板字段 | `unit_id`、`scenario`（parallel/violation）、`segment`（low/high）、`treated`（0/1）、`pre1`、`pre2`、`post` |
| 教学构造 | ① 两个分层按 50/50 精确随机分流；② 分群提升 `core=0.04`、`high_intent=0.25`、`low_intent=0`，早期窗口（第 1–3 天）+0.08、晚期窗口（第 10–14 天）−0.07（供新奇/首因对照）；③ `units` 为护栏退化版（处理组 0.048 vs 对照组 0.030），`clean_units` 为干净版（处理组 0.026 vs 对照组 0.030，供 `guardrail_regression` 与 `ship_pending_long_term` 对照）；④ 观察性面板低基线层更常被处理（0.8 vs 0.2），构造合并比较与 DID 的对比；`violation` 场景处理组 `pre2` 与 `post` 有预趋势违例；⑤ 失配夹具把 300 个处理组单元改为对照组（供 SRM 检查） |
| 决策状态 | 按判定顺序固定 5 个：`invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`；其中 `not_significant`、`significant_below_threshold`、`guardrail_regression` 沿用基础册第 25 章同名，`invalid_srm`、`ship_pending_long_term` 为本章新增；判定顺序 SRM → 护栏 → 不显著 → 低于阈值 → 待长期确认；本章护栏已模拟、长期效应留下一章，故不输出 `ship`、不设 `ship_pending_guardrail`（第 25 章预演护栏未模拟时用 `ship_pending_guardrail`） |
| 参数（教学假设，不是平台规则） | α=0.05；业务阈值 0.01（1pp）；护栏余量 0.005；SRM α=0.001；AA 模拟 `AA_SEED=9121`；预趋势警告阈值 0.07；uplift 特征为截距 + 分层 + 分群 |
| 与公共模块 | Wilson 区间只读复用 `code/shiguang/common/evaluation/intervals.py`（按路径别名 `common_eval_intervals` 加载，不复制、不改写）；两比例检验、SRM 卡方、样本量/功效、DID、uplift 分位在本目录模块本地补充 |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集”；A/B 实验的 testing 是实验，不是软件测试 |
| 边界 | 不实现生产级实验平台/分流服务/因果库；不调用真实服务/API/GPU/联网；不写平台实验结论或业务提升百分比；ITS 与倾向得分 IPW 只到概念层与 L3 选做，不进 L1/L2 验收 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b09
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b09
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

只读阅读路径可不装依赖；L1 验收需按 README 跑通并装 NumPy（pytest/ruff 为开发依赖，首次安装联网，之后运行离线）。规模按 CPU 秒级到几十秒设计。

## 4. 命令与预期输出

```powershell
cd code/shiguang/track-b/b09
python main.py check
python main.py power
python main.py aa
python main.py experiment
python main.py causal
python main.py uplift
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准；正文不预填读数，见 `RUNS.md`）：

- 所有子命令都会把 JSON 打印到终端；加 `--out <路径>` 时同时写入文件（默认不写）。
- `check`：退出码 0，JSON `status="pass"`；`checks` 含 `reproducible`、`seed_fixed`（`GEN_SEED=9101`）、`seed_not_case_bible`、`id_prefix_ok`、`prefixes_disjoint`、`not_case_bible_fields`（不复用第 25 章预演与 P5-B 模拟 A/B 字段）、`field_list_fixed`、`minimal_guardrail_field`、`buckets_present`、`srm_normal_ok`、`srm_mismatch_invalid`、`aa_false_positive_in_band`、`sample_size_monotonic`、`sample_size_increases_with_power`、`hash_deterministic`、`hash_ratio_near_half`、`stratified_keeps_layer_ratio`、`segments_present`、`split_assign_present`、`novelty_windows_present`、`guardrail_degraded`、`clean_guardrail_not_degraded`、`decision_states_fixed`（含 `invalid_srm`/`ship_pending_long_term` 对照）、`decision_states_unique`、`main_diff_positive`、`did_parallel_closer`、`pretrend_warning_only_violation`、`causal_naive_strata_reversal`、`uplift_top_bin_higher_than_bottom`、`uplift_top_bin_observed_positive`、`uplift_bins_complete`、`segments_balanced`、`wilson_available`、`no_its_or_ipw_in_main`；输出含 `decision_states`（按判定顺序排列的 5 个名称）与“不是数据集”声明。
- `power`：`sample_size_1pp` 与 `sample_size_2pp` 各给 `n_per_arm`、`total_n`、`achieved_power`、`mde_sensitivity`（0.5x/1.0x/1.5x）；MDE 越小样本量越大。
- `aa`：`aa` 给 `n_per_arm`、`iterations`、`false_positive_rate`、`two_se_band`、`mean_diff`、`within_band`、`seed`（`AA_SEED=9121`）。
- `experiment`：`srm`（正常夹具 `status="ok"`）、`main`（主指标差值/CI/p）、`strata`/`segments`（随机化后各层与合并方向一致，`reversal=false`，即读者可见夹具没有辛普森反转；反转演示见 `causal` 的 `naive_strata` 与 `tests/test_b09.py` 构造例）、`novelty`（`early`/`late`/`novelty_warning`）、`guardrail`（`degraded=true`、`field_note` 标“合成教学字段”）、`decision`（`state="guardrail_regression"` 与判定顺序）、`mismatched`（`srm.status="invalid_srm"`、`decision.state="invalid_srm"`）、`clean_guardrail`（`degraded=false`、`decision.state="ship_pending_long_term"`）、`wilson_main`（只读公共包 Wilson 区间）。
- `causal`：`causal` 含 `true_effect` 与 `scenarios.parallel`/`scenarios.violation`；各给 `did`、`pretrend`（`parallel_trend_warning`：平行场景 false、违例场景 true）、`naive`、`naive_strata`（按 `segment` 的 low/high 分层对照；合并 `naive_diff < 0`、各层 `naive_diff > 0`，`reversal=true`，即辛普森式反转）。
- `uplift`：`uplift` 含 `average_effect`、`models`、`bins`（10 个十分位）、`summary`（`top_observed_uplift`、`bottom_observed_uplift`、`spread`、`top_high_intent_share`）、`segments`（`high_intent` 平均预测 uplift 高于 `low_intent`）。
- `pytest`：`tests/test_b09.py` 主测试通过；`tests/test_practice.py` 5 条自选 TODO 不做时默认 skipped（5 skipped 是预期结果）。5 个 TODO（函数名 → 测试）：`required_sample_size_per_arm` → `test_required_sample_size_per_arm`、`srm_p_value` → `test_srm_p_value`、`did_estimate` → `test_did_estimate`、`guardrail_degraded` → `test_guardrail_degraded`、`top_bin_observed_uplift` → `test_top_bin_observed_uplift`；填写 `practice.py` 对应函数后逐个删掉 `tests/test_practice.py` 的 `pytest.skip`。具体条数以本机复跑为准。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。
- 运行时间：CPU-only，各子命令按秒到几十秒量级；实际耗时记在 `RUNS.md`。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 公共 Wilson 区间只读复用 `code/shiguang/common/evaluation/intervals.py`：按文件路径以别名 `common_eval_intervals` 加载 `wilson_interval`，加载时临时处理公共 `intervals.py` 对同目录 `metrics` 的引用（加载后恢复 `sys.modules["metrics"]`），不复制、不改写公共包；两比例检验、SRM 卡方、样本量/功效、DID、uplift 分位在本目录模块本地补充。
- 特征与标签边界：`units` 只有实验字段（分层/分群/分组/天/主指标/合成教学护栏/split）；不复用第 25 章预演的 `listing_id`/`converted` 与 P5-B 的 `event_id`/`position`/`ab_seed` 等字段；观察性面板 `treated`、`pre1`、`pre2`、`post` 只作 DID 与预趋势练习；`split` 按（分组 × 分群）前半 train、后半 eval，uplift 在 train 上拟合、eval 上评估。
- 决策状态：`experiment.DECISION_STATES` 按判定顺序固定 5 个（`invalid_srm`、`guardrail_regression`、`not_significant`、`significant_below_threshold`、`ship_pending_long_term`），代码、README、REPORT、测试一致；`not_significant`、`significant_below_threshold`、`guardrail_regression` 沿用基础册第 25 章同名，`invalid_srm`、`ship_pending_long_term` 为本章新增；不输出 `ship`、不设 `ship_pending_guardrail`（与第 25 章预演“护栏未模拟时 `ship_pending_guardrail`、三层全过 `ship`”口径不同）；护栏事件 `negative_feedback` 是合成教学字段，不是平台护栏规则或阈值。
- 运行状态：以本机复跑为准；`RUNS.md` 记录命令与结果，未跑项标“未验证”。
- 本章 §1 保持通用实验/策略工作日场景（沿用拾光集市既有设定），不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。

## 6. 边界与不适用项

- 合成实验/观察性夹具不是数据集，不用于推断线上效果、延迟、吞吐、成本或选型结论；所有读数只反映本套合成夹具与固定超参。
- 哈希分流、分层随机、SRM、AA、样本量/功效、两比例检验、逻辑回归、DID 与双模型 uplift 均为教学最小实现，不是生产实验平台、统计平台或因果库；不处理多臂/析因/序贯设计、CUPED、工具变量、断点回归、合成控制、双重机器学习等（只在 L3 点名）。
- ITS 最小分段回归与倾向得分 IPW 只到 L1 概念层（能说出用途、数据要求与关键假设）与 L3 选做，不进 L2 统一验收、必做练习和主测试（如保留代码，单独标选做并在 CHECKLIST 注明不纳入统一验收）。
- 护栏事件是合成教学字段，不写成平台护栏规则或阈值；决策状态不输出 `ship`；合成夹具读数不能当平台实验结论。
- 不调用真实实验平台/线上流量/因果库/外部服务/GPU；不把 `out/` 当数据集发布；不写版本号、价格、榜单或产品结论。
