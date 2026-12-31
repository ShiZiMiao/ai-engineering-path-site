# B8 风控与异常检测：合成风控夹具上的规则/图/序列、评分卡与 WOE/IV、稳定性/漂移与不平衡阈值对照

> **数据声明**：本目录 `data.py` 运行时生成合成风控夹具，是**合成夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 `GEN_SEED=8101`；账户 240（基线段 140 / 当前段 100）、事件 3,600、审批/复核记录 240；设备/IP 按“每账户各自独立、团伙 12 人共用一组、另留 3 对正常共设备与 2 对正常共 IP”构造（去重后的设备 226、IP 227，以 `data.generate()` 为准）；ID 用泛化顺序编号（`RU…`/`RD…`/`RI…`/`RE…`/`RC…`），前缀口径是“开头连续字母”的字母 token，与已登记教学集的字母 token（`R`、`U`、`E`、`F`、`K`、`L`、`S`、`G`、`X`、`IM`、`C`、`OC`、`EV`、`PR`、`IP`、`Q`、`SM`、`FAM` 等）逐 token 比对不重叠，不使用已登记教学集的 ID 前缀。所有读数只作本机复跑演示，不是平台风控结论，也不作为验收标准答案。本目录不调用真实风控系统/图数据库/反作弊服务/外部 API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 8 章（B8）的专属代码：合成风控夹具（账户、设备/IP、事件序列、审批/复核记录）、规则基线、关系图与序列特征、分箱/WOE/IV/评分卡、拒绝推断、分数贡献解释、PSI/漂移检查、类别不平衡下阈值与复核容量对照，以及测试与文档。Python 3.12；纯 Python/NumPy、CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 PyTorch、SHAP 库、NetworkX、图数据库驱动、决策引擎、消息队列、数据库或外部服务。

## 1. 目录

```text
code/shiguang/track-b/b08/
├── README.md            # 本文件
├── requirements.txt     # numpy、pytest、ruff
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成风控夹具（固定 GEN_SEED=8101；不是数据集）
├── rules.py             # 规则基线：高频、共享设备/IP、新号突发、动作单一
├── graph.py             # 关系图：连通分量（并查集）、共享邻居、度数、团伙规模与打分
├── sequence.py          # 序列行为：滑窗计数、突发比、事件间隔、动作转移
├── scorecard.py         # 分箱、WOE/IV、最小逻辑回归评分卡、拒绝推断、分数贡献解释
├── stability.py         # PSI（基线段 vs 当前段）、特征稳定性与漂移检查（ok/review_required/skip）
├── threshold.py         # PR-AUC、top-k 复核容量、验证集代价阈值与测试段一次性评估
├── metrics.py           # 公共评测包只读别名加载 + 本地补充（PR-AUC、PSI、top-k、cost）
├── main.py              # CLI：rules / graph / sequence / scorecard / stability / threshold / check
├── practice.py          # 5 个自选 TODO；不做时 pytest.skip（5 skipped 是预期）
├── tests/               # pytest：数据、规则、图、序列、评分卡、PSI、阈值、CLI、边界
├── REPORT.md            # 构造示例评估与风险说明
├── RUNS.md              # 实际跑过的命令与结果（未跑标“未验证”）
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成夹具，不是数据集**；固定内部 `GEN_SEED=8101`，不落盘 |
| ID 前缀 | `RU`（账户）、`RD`（设备）、`RI`（IP）、`RE`（事件）、`RC`（审批/复核记录）；按“开头连续字母”判定，`RU` 与已登记的 `R` 不是同一前缀；清单与比对规则在 `data.PREFIXES`/`data.REGISTERED_PREFIXES`，测试逐 token 断言不重叠 |
| 规模（区间，不作验收线） | 账户 240（基线段 140 + 当前段 100）、去重后设备约 226、IP 约 227、事件 3,600、审批/复核记录 240；数量以代码为准 |
| 账户字段 | `account_id`、`device_id`、`ip_id`、`split`（train/val/test）、`segment`（baseline/current）、`account_age_days`、`is_new`、`listing_category`、`prior_events`、`events_10m`（由事件聚合，供稳定性分箱） |
| 事件字段 | `event_id`、`account_id`、`timestamp_min`（0–720 教学分钟）、`segment`、`action`（browse/listing_view/contact/publish）、`source`、`device_id`、`ip_id` |
| 审批/复核字段 | `record_id`、`account_id`、`segment`、`approved`（0/1）、`review_flag`（1/0/-1；-1 表示被拒/未获批、标签缺失）、`review_time_min` |
| 教学构造 | ① 12 个团伙账户共用 `RD0001`/`RI0001`，单独成一个 12 人连通分量；正常账户各自独立设备/IP，另有 3 对正常账户共设备、2 对共 IP（小分量），避免随机共享形成巨型分量；② 当前段新账户更多（PSI 漂移）；③ 新账户获批率更低（历史审批偏差，供拒绝推断对照）；④ 教学正例 = 12 个团伙账户（10/1/1 分到 train/val/test）+ 2 个非团伙新账户（仅放 train），保证 val/test 正例率仍落在 1%–5%；⑤ 团伙账户各 60 条事件集中在 `[0,30]` 分钟、动作单一（`listing_view`） |
| 切分 | 账户按 `split` 分 train/val/test，三段不交；阈值只在 val 选，test 只评估一次 |
| 特征与标签 | `data.FEATURE_NAMES = ["account_age_days", "is_new", "prior_events", "device_share", "ip_share", "degree", "cc_size", "shared_neighbors", "events_10m", "burst_ratio", "action_switch_ratio", "rule_score"]`：账户 + 关系图 + 序列 + 规则分三路信号；`review_flag`、`approved`、`review_time_min` 不进特征。`shared_neighbors` 是真正的共同邻居数（与某邻居共同拥有的邻居数最大值），团伙 12 人共用设备/IP 时为 10（= 12 − 2），不是“同设备同 IP 的同址账户数” |
| 复核容量与代价 | 教学假设：复核容量 top-K（`REVIEW_CAPACITY_K=10`）；漏报代价 5.0、误报代价 1.0；复核容量为硬约束——任何阈值下进复核清单的都是“分数 ≥ 阈值里最高的前 k 条”，代价只在清单内计算；不是平台规则 |
| 漂移阈值与分箱 | PSI 关注阈值 0.1、复核阈值 0.25；最小样本 20；空桶占比用 `1e-6` 平滑；特征稳定性检查 `is_new`、`account_age_days`（固定边界 300/600/900）、`events_10m`（固定边界 1/4/8），加上模型分数分布 `score_drift_check`（[0.2,0.4,0.6,0.8] 等宽 5 箱）；标签未到整体输出 `skip`；阈值来自教学参数，不是平台规则 |
| 与公共模块 | 分类指标（`roc_auc_score`、`classification_metrics`）只读复用 `code/shiguang/common/evaluation/metrics.py`（按路径别名 `common_eval_metrics` 加载，不复制、不改写）；公共包未提供可直接复用的 PR-AUC、PSI、top-k 复核容量与代价曲线，在 `metrics.py` 本地补充；WOE/IV 在 `scorecard.py`（依赖分箱边界与标签），不在 `metrics.py` |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集”；本章的“复核/人工复核”是人工判断，不是“模型回归评测” |
| 边界 | 不实现生产级决策引擎/风控系统/反作弊服务/图数据库/图神经网络；不调用真实服务/API/GPU/联网；不做处置决定（不写封号、处罚、冻结、违规判定）；不写版本号、价格、榜单、产品结论；SHAP 只做业务解释与口径边界，不装 SHAP 库 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b08
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b08
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

只读阅读路径可不装依赖；L1 验收需按 README 跑通并装 NumPy（pytest/ruff 为开发依赖，首次安装联网，之后运行离线）。规模按 CPU 秒级到几十秒设计。

## 4. 命令与预期输出

```powershell
cd code/shiguang/track-b/b08
python main.py check
python main.py rules
python main.py graph
python main.py sequence
python main.py scorecard
python main.py stability
python main.py threshold
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准；正文不预填读数，见 `RUNS.md`）：

- 所有子命令都会把 JSON 打印到终端；加 `--out <路径>` 时同时写入文件（默认不写）。
- `check`：退出码 0，JSON `status="pass"`；`checks` 含 `reproducible`、`seed_fixed`（`GEN_SEED` 固定为 8101）、`id_prefix_ok`（前缀按开头连续字母判定且不与已登记前缀重叠）、`prefixes_disjoint`、`features_no_labels`（检查特征清单与每个账户特征字典都不含标签/后验字段）、`features_include_three_views`（关系图 + 序列 + 规则分都在特征里）、`bin_edges_no_duplicate`（每个特征边界严格递增、无退化边界）、`graph_rule_features_non_degenerate`（图/规则特征 IV 与权重非退化）、`val_test_positive_rate_in_range`（val/test 正例率在 1%–5%）、`splits_disjoint`、`scores_in_range`、`scorecard_iv_nonnegative`、`graph_components_ok`（最大分量 12 人且无巨分量）、`graph_ring_isolated`（团伙单独分量）、`shared_neighbors_semantics`（团伙 `shared_neighbors == 10`）、`burst_window_ok`、`val_test_nonempty`、`splits_have_positive`、`capture_rate_equals_recall`、`threshold_respects_capacity`（任何阈值复核人数 ≤ k）、`cost_curve_complete`（代价曲线覆盖完整阈值网格）、`rejection_comparison_present`（拒绝对照两套模型存在）、`label_delay_returns_skip`；输出含“不是数据集”声明。
- `rules`：规则阈值与命中数（`n_hit`、`n_high`）、夹具教学正例命中/漏报数（`injected_positive_total`/`hit`/`missed`）、前 20 条命中账户与命中原因；命中账户带 `injected_positive` 与 `review_label`（教学正例不是平台真值，用于判断漏报）；`RULE_THRESHOLDS` 只保留实际使用的阈值键（高频、共享设备、共享 IP）；边界声明“教学规则，不是平台规则；命中只作复核建议”。
- `graph`：连通分量数 `n_components`、最大几个分量规模 `largest_components`（预期团伙单独成 12 人分量，另有 3 个 2 人共设备对 + 2 个 2 人共 IP 对，其余为单人分量）、团伙分前 10 的账户（`graph_score` 与 `device_share`/`ip_share`/`degree`/`cc_size`/`shared_neighbors`）；边界声明“共享设备/IP 不等于团伙、正常账户也可能小范围共用、`shared_neighbors` 是共同邻居数”。
- `sequence`：序列分前 10 的账户（`sequence_score` 与 `events_10m`/`burst_ratio`/`median_gap_min`/`action_switch_ratio`）；本夹具团伙账户各 60 条事件集中在 `[0,30]` 分钟、动作单一，预期序列分前列以团伙账户为主；边界声明正常高频与异常重叠。
- `scorecard`：`training_n`、`training_positives`、`total_positives`、`intercept`、`weights`、`iv_by_feature`、`iv_caution`（训练正例很少时 IV 会被 `eps` 平滑放大，本夹具 IV 不能按常规定性阈值读）、`bins`（每个特征的 `edges`/`woe`/逐箱 `good`/`bad`/`woe`/`iv_contribution`；二值/离散计数/规则分按唯一取值建箱，避免重复边界塌缩）、`selected_threshold_on_val`（与 `threshold` 命令同一验证集选出阈值）、`val_eval`/`test_eval`（在该阈值上评估：`positive_rate`、`above_threshold`、`reviewed`、`accuracy`、`precision_above_threshold`/`recall_above_threshold`（分母为超阈值候选）、`precision_in_capacity`/`recall_in_capacity`（分母为容量内复核清单）、`average_precision`、`topk`、`cost`（复核清单内代价））、`rejection_inference`（分层获批/被拒数、重加权系数、各层获批坏率、`comparison` 两套模型：`plain_approved_only` 仅获批样本训练与 `reweighted_by_stratum` 分层重加权，各给权重、评估 AP、topk，并给 `delta_average_precision`；加权贯穿 WOE/IV 与逻辑回归）、`explanation`（test 段分数最高账户的得分、线性贡献、`total_logit`；注明“解释是模型行为，不等于业务原因”）。
- `stability`：基线段/当前段账户数、`drift`（`labels_available=false` 时 `overall="skip"`；含 `overall_reason`、三类+输出分数漂移说明、`is_new`/`account_age_days`/`events_10m`/`model_score` 各特征的 `status`/`reason`/`psi`/计数）、`drift_with_labels_available`（标签可用时的报告；本夹具 `is_new` 当前段新账户更多，预期 `review_required`）、`small_sample_check`（3 条样本 → `status="skip"` 并给原因）、`psi_formula` 与边界声明。
- `threshold`：复核容量 `review_capacity_k`、代价假设、`val_selection`（`selected_on_val` 阈值/复核人数/漏报/误报/总代价、`n_grid`、完整 `cost_curve`、`min_cost_thresholds`、`review_capacity_k`）、`test_evaluation_once`（验证集选定阈值上对 test 评估一次，`reviewed <= k`）、`test_capacity_only`（阈值 0 的容量内读数，复核清单为 top-k；`precision_above_threshold`/`recall_above_threshold` 的分母是超阈值候选，`precision_in_capacity`/`recall_in_capacity` 的分母是容量内复核清单）；边界声明“阈值只在验证集按容量内代价选、测试段只评一次；复核人数不超过 k；校准与阈值不是一回事”。**小样本注意**：val/test 各只有约 1 个正例（正例率约 3%，教学假设 1%–5%），选出的阈值与容量内 top-k 基线相比可能更好也可能更差（本夹具阈值只复核少数高分账户，`test_capacity_only` 把 top-k 全放进清单；`precision_above_threshold` 分母为超阈值候选，`precision_in_capacity` 分母为容量内复核清单）。`test_evaluation_once` 与 `test_capacity_only` 是两种口径，按实际读数解释，不要误以为实现有误。
- `pytest`：`tests/test_b08.py` 主测试通过（含 `test_woe_iv_formula_and_scorecard`、`test_exact_shapley_additivity`、`test_psi_identical_zero_and_drift_and_small_sample` 等）；`tests/test_practice.py` 5 条自选 TODO 不做时默认 skipped（5 skipped 是预期结果）。5 个 TODO（函数名 → 测试）：`woe_value` → `test_woe_value`、`psi_value` → `test_psi_value`、`ring_score_quick` → `test_ring_score_quick`、`threshold_cost` → `test_threshold_cost`、`reweight_approved` → `test_reweight_approved`；填写 `practice.py` 对应函数后逐个删掉 `tests/test_practice.py` 的 `pytest.skip`。具体条数以本机复跑为准。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。
- 运行时间：CPU-only，各子命令按秒到几十秒量级；实际耗时记在 `RUNS.md`。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 公共评测指标只读复用 `code/shiguang/common/evaluation/metrics.py`：按文件路径以别名 `common_eval_metrics` 加载 `roc_auc_score` 与 `classification_metrics`；本目录 `metrics.py` 的 `classification_summary` 只做“行格式 + 契约角色映射”的薄封装并调用公共包；PR-AUC、top-k 复核容量、代价曲线与 PSI 在 `metrics.py` 本地补充（公共包未提供可直接复用的适配，本目录本地补充），WOE/IV 在 `scorecard.py`（依赖分箱边界与标签），不复制、不改写公共包，也不往公共包新增代码。
- 特征与标签边界：`data.FEATURE_NAMES` 只用决策前字段（账户 + 关系图 + 序列 + 规则分三路信号）；复核/审批标签与后验字段不进特征；评分卡在 train 段获批且有标签的账户上拟合；拒绝推断对照的“仅获批样本 vs 分层重加权”两套模型也只在 train 段获批样本上训练、在 val/test 带标签账户上评估一次；阈值只在 val 段按容量内代价选，test 段只评估一次；PSI 的基线段/当前段画在 `segment` 上，与 train/val/test 的 `split` 分开。
- 阈值与复核容量：`metrics.cost_at_threshold(..., review_capacity=k)` 把复核清单限制为“分数 ≥ 阈值里分数最高的前 k 条”，复核人数不超过 k；漏报 = 未进清单的正例，误报 = 进清单的负例；`select_threshold_on_val` 在完整阈值网格上按该容量内代价选阈值并返回整条 `cost_curve`。
- SHAP 边界：`scorecard.py` 只做线性贡献或对少量特征精确计算 Shapley 值（`exact_shapley` 含相加性检查），不装 SHAP 库；公式与定义回链基础册第 31 章；解释反映模型行为，不等于业务原因。
- 运行状态：以本机复跑为准；`RUNS.md` 记录命令与结果，未跑项标“未验证”。
- 本章 §1 保持通用风控/审核工作日场景（沿用拾光集市既有设定），不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。

## 6. 边界与不适用项

- 合成风控夹具不是数据集，不用于推断线上效果、延迟、吞吐、成本或选型结论；所有读数只反映本套合成夹具与固定超参。
- 规则基线、关系图（连通分量/共同邻居/度数/团伙规模）与序列（滑窗/突发/间隔/转移）均为教学最小实现，不是生产风控规则、风控图数据库或图神经网络；不实现 GNN、GraphSAGE、GAT、图数据库与深度序列模型；`shared_neighbors` 是共同邻居数，不是同设备且同 IP 的同址账户数。
- 评分卡为最小 WOE 线性评分卡 + 批量梯度下降逻辑回归，不替代成熟风控建模栈；不处理多分类、多模型融合与特征工程自动化；训练段正例仅 12 个（全部正例 14 个），IV 被平滑常数放大，不能按常规定性阈值读。
- 拒绝推断只做“仅获批样本训练 vs 按新/老账户分层重加权”的两套模型教学对照，假设已写明；缺失标签不是真值，不按正例/负例硬填。
- 分数解释只做线性 WOE 贡献与少量特征精确 Shapley（带相加性检查），不是因果推断，也不替代 SHAP 工具库。
- PSI/漂移只做基线段与当前段对比、特征与模型分数的 `ok`/`review_required`/`skip` 三态；标签未到整体输出 `skip`；不做监控平台、告警规则、SLO 与事故复盘（留监控与 MLOps 章节）。
- 阈值只在验证集按容量内漏报/误报代价选，复核人数不超过 k，测试段只评估一次；`capture_rate` 与 `recall_at_k` 同口径（查到的正例 / 全部正例），不是 `precision_at_k`；不做处置决定（不写封号、处罚、冻结、违规判定），不做平台风控规则。
- 不调用真实风控系统/反作弊服务/图数据库/外部服务/GPU；不把 `out/` 当数据集发布；不写版本号、价格、榜单或产品结论。
