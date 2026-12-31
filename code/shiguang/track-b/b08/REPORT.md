# B8 构造示例评估与风险说明

> 本文件是构造示例评估与风险说明（REPORT），对应 `book/track-b/08-risk-anomaly-detection.qmd` 的 `b08` 合成夹具。
> **合成夹具，不是数据集；不用于业务读数、不进入案例圣经。**
> 第 2 轮修改后第 3 轮小修；调度方第 2 轮实跑读数见 `RUNS.md`（`check status="pass"`、`scorecard` 与 `threshold` 关键读数已回填）。

## 1. 数据生成口径

- 生成器：`data.py` 的 `generate(seed=8101)`；运行时生成、不落盘；同一 seed 两次生成完全一致。
- 规模（区间）：账户 240（基线段 140 / 当前段 100）、事件 3,600、审批/复核记录 240；设备/IP：团伙 12 人共用 `RD0001`/`RI0001`，正常账户各自独立设备/IP，另留 3 对正常账户共设备、2 对共 IP；去重后设备 226、IP 227（以 `generate()` 为准）。
- ID：`RU…`（账户，`RU0001`–`RU0240`）、`RD…`（设备）、`RI…`（IP）、`RE…`（事件，`RE000001`–`RE003600`）、`RC…`（审批/复核记录，`RC0001`–`RC0240`）；前缀口径是“开头连续字母”，与已登记前缀（`R`、`U`、`E`、`F`、`K`、`L`、`S`、`G`、`X`、`IM`、`C`、`OC`、`EV`、`PR`、`IP`、`Q`、`SM`、`FAM` 等）逐 token 比对不重叠（例如 `RU` ≠ `R`）。
- 教学构造：
  - 团伙：12 个随机账户共用 `RD0001`/`RI0001`，在关系图上单独成一个 12 人连通分量（不再与正常账户连成巨分量）；其 60 条/账户事件集中在 `[0, 30]` 教学分钟、动作全部为 `listing_view`；隐藏团伙集合只用于构造检查，不进特征；
  - 漂移：生成参数为基线段 `BASELINE_NEW_PROB=0.20`、当前段 `CURRENT_NEW_PROB=0.70`（生成概率/设计参数，不是实测比例；实际 `is_new` 计数与比例以 `stability` 输出为准）；老账户的 `prior_events` 也可小于 12，避免与 `is_new` 严格互补；
  - 历史审批偏差：新账户或历史事件很少的账户获批率 0.45，其余 0.92；被拒样本 `review_flag=-1`（标签缺失）；
  - 注入正例：12 个团伙账户（按排序 10/1/1 分到 train/val/test，保证 val/test 正例率仍在 1%–5%）+ 2 个非团伙新账户（仅放 train）；三段都各有正例，但 train 另含 2 个非团伙新号正例。
- 特征与标签：`FEATURE_NAMES = ["account_age_days", "is_new", "prior_events", "device_share", "ip_share", "degree", "cc_size", "shared_neighbors", "events_10m", "burst_ratio", "action_switch_ratio", "rule_score"]`（账户 + 关系图 + 序列 + 规则分三路信号）；`review_flag`、`approved`、`review_time_min` 不进特征；特征口径只用决策前可得信息。`shared_neighbors` 是共同邻居数（与某邻居共同拥有的邻居数最大值），团伙 12 人共用设备/IP 时等于 10。
- 切分：账户按 `split` 分 train/val/test，三段不交；阈值只在 val 按容量内代价选，test 只评估一次。
- 复核容量与代价（教学假设，不是平台规则）：复核容量 top-K = 10；漏报代价 5.0、误报代价 1.0；复核人数任何阈值下不超过 k；阈值网格 0.00–1.00、步长 0.01。
- 漂移阈值与分箱（教学参数）：PSI 关注阈值 0.1、复核阈值 0.25；最小样本 20；空桶占比平滑 `1e-6`；特征稳定性检查 `is_new`、`account_age_days`（固定边界 300/600/900）、`events_10m`（固定边界 1/4/8），并检查模型分数分布 `score_drift_check`（[0.2,0.4,0.6,0.8] 等宽 5 箱）；标签未到整体输出 `skip`。
- 不新增数据事实/字段/ID/schema/seed/gold；不改本目录外任何已登记教学数据或 `docs/case-shiguang.md`。

## 2. 方法口径

- 规则（`rules.py`）：`events_10m ≥ 8`（burst）、`device_share ≥ 4`（shared_device）、`ip_share ≥ 6`（shared_ip）、新账户且 `events_10m ≥ 4`（new_account_burst）、`action_switch_ratio < 0.1` 且 `events_10m ≥ 5`（repetitive_actions）；`RULE_THRESHOLDS` 只保留实际使用的 3 个键；规则分加总裁剪到 [0,1]，`priority` 分 high/medium/low；只作复核建议。`main.py rules` 同时输出夹具教学正例命中/漏报数（`injected_positive_*`），用于判断漏报样例。
- 关系图（`graph.py`）：以并查集在“账户—共享设备/IP”上求连通分量；再建账户图（共享设备或共享 IP 即连边），每个账户特征为 `device_share`、`ip_share`、`degree`、`cc_size`、`shared_neighbors`（共同邻居数）；团伙分 `0.35×设备共享归一 + 0.4×共同邻居归一 + 0.25×连通规模归一`，即 `0.35*min((device_share-1)/3,1) + 0.4*min(shared_neighbors/3,1) + 0.25*min((cc_size-1)/5,1)`。
- 序列（`sequence.py`）：`events_10m` 为 10 分钟滑窗内最大事件数（双指针）；`burst_ratio = events_10m ÷ max(该账户 720 分钟观察窗内平均每 10 分钟事件数, 1)`；`median_gap_min` 为相邻事件间隔中位数；`action_switch_ratio` 为相邻动作切换比例。
- 评分卡（`scorecard.py`）：分箱边界：唯一取值 ≤ n_bins（4）时按取值中点建箱（二值/离散计数/规则分不会塌缩），连续特征按分位切分并去重；`WOE = ln(坏占比 / 好占比)`，`IV = Σ(坏占比 − 好占比) × WOE`（两项占比均先取 `max(x, 1e-6)`）；以各特征 WOE 为输入做批量梯度下降逻辑回归（学习率 0.3、L2 0.05、200 轮，支持样本权重），分数为 `sigmoid(截距 + Σ 权重 × WOE)`。`scorecard` 输出每个特征的 `edges`/`woe`/逐箱计数，并提示：训练段仅 12 个正例（全部正例 14 个），空箱/极少正例会被平滑常数放大，IV 不能按常规定性阈值读。
- 拒绝推断（`scorecard.rejection_inference`）：按“新/老账户”分层统计获批/被拒数，重加权系数 = `1 / 获批率`；并以同一组特征给出两套模型对照：`plain_approved_only`（仅获批样本训练，权重全 1）与 `reweighted_by_stratum`（按分层系数加权；加权贯穿 WOE/IV 与逻辑回归拟合两阶段），都在 train 段获批样本上训练，在 val/test 带标签账户上评估一次，给出两套权重、AP、topk 与 `delta_average_precision`；假设写明“被拒样本真实风险用同层获批样本坏率近似，缺失标签不能硬填”。
- 分数解释：`linear_contributions` 给出 `权重 × WOE` 各项与 `total_logit`；`exact_shapley` 对小特征集精确枚举子集并做相加性检查 `sum_contributions ≈ predict(row) − predict(baseline)`；只标“教学最小实现”，不装 SHAP 库。
- PSI（`metrics.psi` / `stability.py`）：`PSI = Σ(当前占比 − 基线占比) × ln(当前占比 ÷ 基线占比)`；空桶占比取 `max(rate, 1e-6)`；样本 < 20 单项 `skip`；`labels_available=False` 时 `drift_report` 整体 `skip` 并给原因；标签可用时 ≥ 0.1/0.25 输出 `review_required`（只触发复核，不直接判退化）。
- 不平衡与阈值（`threshold.py` / `metrics.py`）：PR-AUC 用 average precision 口径；top-k 输出 `precision_at_k`、`recall_at_k`、`capture_rate`（捕获率 = 查到的正例 / 全部正例，与 `recall_at_k` 同口径，不是精确率）；`cost_at_threshold(..., review_capacity=k)` 把复核清单限制为“分数 ≥ 阈值里分数最高的前 k 条”，代价只在清单内计算（漏报=未进清单的正例，误报=进清单的负例）；`select_threshold_on_val` 扫完整阈值网格并返回整条 `cost_curve`、`min_cost_thresholds`；测试段只评估一次。

## 3. 构造示例检查项与读数

| 检查项 | 命令 | 第 2 轮实跑/预期 | 说明 |
|---|---|---|---|
| 合成夹具可复现与 seed 固定 | `python main.py check` | `status="pass"`，`checks` 全 true | `GEN_SEED=8101`，两次生成一致 |
| ID 前缀不重叠 | `python main.py check`、`pytest` | `id_prefix_ok=true`、`prefixes_disjoint=true` | 前缀按开头连续字母判定：`RU`/`RD`/`RI`/`RE`/`RC` |
| 特征三路信号且不含标签 | `python main.py check`、`pytest` | `features_no_labels=true`、`features_include_three_views=true` | 含 `bin_edges_no_duplicate`、`graph_rule_features_non_degenerate` |
| 三段切分不交且都有正例 | `python main.py check` | `splits_disjoint=true`、`splits_have_positive=true`、`val_test_positive_rate_in_range=true` | val/test 正例率约 2.9%（1 个正例） |
| 团伙单独连通分量与共同邻居语义 | `python main.py check`、`graph` | `graph_components_ok=true`、`graph_ring_isolated=true`、`shared_neighbors_semantics=true` | 最大分量 12 人；团伙 `shared_neighbors == 10` |
| 规则基线 | `python main.py rules` | 可跑通（待调度方回填读数） | 命中共享设备/IP、突发等；含教学正例命中/漏报数 |
| 序列特征 | `python main.py sequence` | 可跑通（待调度方回填读数） | 团伙账户突发比与滑窗计数偏高、动作单一 |
| 评分卡、WOE/IV、拒绝对照与解释 | `python main.py scorecard` | `training_n=93`、`training_positives=12`、`total_positives=14`、`selected_threshold_on_val=0.99`、`val_eval.positive_rate=0.028571`、`test_eval.positive_rate=0.029412` | 分箱/WOE、IV 提醒、val/test 读数、两套模型对照、线性贡献；具体 IV/权重读数待调度方回填 |
| PSI 与漂移 | `python main.py stability` | `drift.overall="skip"`；`drift_with_labels_available` 含 `review_required`；含 `model_score` 分布；3 条样本 `skip` | 标签未到整体 `skip` |
| 阈值与 top-k 复核容量 | `python main.py threshold` | `selected_on_val` 阈值 0.99；`test_evaluation_once`：reviewed=1、precision_above_threshold=1.0、recall_above_threshold=1.0、total_cost=0.0；`test_capacity_only`：reviewed=10、precision_in_capacity=0.1、false_alarm=9、total_cost=9.0 | 完整代价曲线；任何阈值复核人数 ≤ k；测试段只评一次；两口径读数按实际解释 |
| 工程门 | `pytest`、`ruff check .`、`ruff format --check .`、`compileall -q .` | 待调度方实跑 | 未跑项标“未验证” |

## 4. 限制与不适用项

- 合成夹具是小规模、按参数模板构造的测试夹具，不是平台真实账户/事件/审批日志；不用于推断线上效果、延迟、吞吐、成本或选型结论。
- 规则、关系图（连通分量/共同邻居/度数/团伙规模）与序列特征均为教学最小实现；不实现图神经网络、图数据库或深度序列模型。
- 评分卡为最小 WOE 线性评分卡 + 批量梯度下降逻辑回归，权重对分箱、学习率与样本量敏感；训练段正例仅 12 个，IV 被平滑常数放大，不能按常规定性阈值读；不替代成熟风控建模栈。
- 拒绝推断只做“仅获批样本训练 vs 分层重加权”两套模型教学对照，假设已写明；不能把缺失标签当作真值。
- 分数解释是模型行为解释，不是因果推断；SHAP 定义与公式回链基础册第 31 章，本目录不装 SHAP 库。
- PSI/漂移只做基线段与当前段对比、特征与分数的三态输出；监控平台、告警、SLO、事故复盘与重训流水线留监控与 MLOps 章节。
- 所有读数只反映本套合成夹具与固定超参；本轮小修未重跑命令，第 3 轮仅为文字口径修正（render 与目检待调度方实跑）。
