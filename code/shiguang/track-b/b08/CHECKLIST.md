# B8 自检清单

> 合成夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 第 3 轮小修：只改文字口径（`val_test_note`、阈值说明、数据边界措辞、运行记录回填），未改代码逻辑；此前第 2 轮实跑结果见 `RUNS.md`。工程门待调度方重跑。

## 第 1 轮修改逐项落实（主编 15 条 + 试读 7 条）

- [x] P0-1 `metrics.topk_metrics`：`capture_rate` 改为 `found / positives`（= 查到的正例 / 全部正例，与 `recall_at_k` 同口径），不再是 `found / len(selected)`；补充测试断言 `labels=[1,0,0,0], k=2` 时 precision=0.5、recall=1.0、capture=1.0；README/正文/自检口径同步。
- [x] P0-2 `threshold.select_threshold_on_val`：把 `review_k` 作为硬约束传入 `cost_at_threshold(..., review_capacity=k)`；复核清单 = 分数 ≥ 阈值里最高的前 k 条，代价只在清单内计算（漏报=未进清单正例、误报=进清单负例）；测试断言所有阈值点 `reviewed <= k` 且完整 `cost_curve` 输出。
- [x] P0-3 `scorecard.rejection_inference`：新增 `comparison`（`plain_approved_only` 仅获批样本训练 vs `reweighted_by_stratum` 分层重加权两套模型；`fit_scorecard`/`_fit_logistic` 支持 `sample_weights`；都在 train 获批样本上训练、val/test 带标签账户上评估一次，给两套权重、AP、topk、`delta_average_precision`）；`main.cmd_scorecard` 输出该对照；正文 §4、必做 6、L2 验收同步。
- [x] P0-4 数据规模与 seed：正文 §6 不再写 `240/170/150` 与 `GEN_SEED=8101`，改为“二百个左右账户…具体数量与 seed 以 README/RUNS 为准”；头文件第 21 行数据边界同步去掉 `GEN_SEED=8101`；README/REPORT 改为实际去重后设备 226、IP 227（以 `generate()` 为准）。
- [x] P0-5 教学正例与切分：团伙 12 个账户全部作为正例并按排序轮转分到 train/val/test（各 4），另 2 个非团伙新账户放 train；团伙账户各 60 条事件集中在 `[0,30]` 分钟、动作全为 `listing_view`；`prior_events` 老账户也含 <12 值；团伙共用关系不再随机碰撞（见 P0-8）。
- [x] P0-6 §8 L3 地图补 GNN/GraphSAGE/GAT 与托管图数据库一句（只点名类别、不实现、不进 L1/L2）；§2 的“只在 §8 地图里”引用不再悬空。
- [x] P0-7 `graph.py`：`shared_neighbors` 改为真正的共同邻居数（账户图中，某账户与它的任一邻居共同拥有的邻居数最大值）；团伙 12 人共用设备/IP 时为 10（= 12 − 2）；正文/术语/GLOSSARY/测试/`practice.ring_score_quick` 统一为“共同邻居”口径。
- [x] P0-8 连通分量结构：团伙 12 人共用 `RD0001`/`RI0001` 单独成 12 人分量；正常账户各自独立设备/IP，另留 3 对正常共设备、2 对正常共 IP（小分量）；`N_DEVICES`/`N_IPS` 随机抽样移除；`graph_components_ok` 断言最大分量 12 人且无巨分量，`graph_ring_isolated` 断言团伙单独分量；`check` 与测试同步。
- [x] P0-9 `stability.drift_report`：`labels_available=False` 时 `overall="skip"` 并给 `overall_reason`；`main.cmd_stability` 同时输出 `drift`（标签未到）与 `drift_with_labels_available`（标签可用）；正文 §4/排查表/自检/验收同步。
- [x] P0-10 稳定性特征与分数分布：检查 `is_new`、`account_age_days`（固定边界 300/600/900）、`events_10m`（固定边界 1/4/8）与 `model_score`（`score_drift_check`，等宽 5 箱）；移除 `prior_events` 检查（与 `is_new` 互补导致 PSI 重复），最小样本 20；`main.cmd_stability` 传入分数；测试断言含 `model_score` 与 `score_drift_check` 正常/偏移用例。
- [x] P0-11 三路信号进评分卡：`FEATURE_NAMES` 扩为账户 + 关系图 + 序列（`events_10m`、`burst_ratio`、`action_switch_ratio`）+ `rule_score`；`data.generate` 先算图/序列/规则再拼特征；正文 §6 特征清单同步；`check` 新增 `features_include_three_views`。
- [x] P0-12 完整代价曲线：`select_threshold_on_val` 返回整条 `cost_curve` 与 `min_cost_thresholds`（不再截 `curve_head`）；`main.threshold` 输出完整曲线；`check` 新增 `cost_curve_complete`；必做 7 可记录曲线要点与最优点。
- [x] P0-13 `practice.ring_score_quick` 与 `graph.ring_score` 同口径：参数改为 `(device_share, shared_neighbors, cc_size)`，公式 `0.35*min(max(device_share-1,0)/3,1) + 0.4*min(max(shared_neighbors,0)/3,1) + 0.25*min(max(cc_size-1,0)/5,1)`；`tests/test_practice.py` 增加与 `graph` 同口径断言。
- [x] P0-14 测试与 `check` 补核心契约：`test_threshold_selection_and_topk` 增 `capture_rate`、容量约束、完整曲线、`cost_at_threshold(review_capacity=...)` 断言；`test_graph_components_and_ring_score` 增共同邻居=10、单独账户=0、团伙单独分量断言；`test_rejection_inference_*` 增两套模型对照断言；`test_psi_*` 增标签未到 skip 与分数分布断言；`check` 的 `features_no_labels` 改为同时检查特征清单与每账户特征字典，移除误名的 `open_review_labels_hidden`，新增 `features_include_three_views`、`graph_ring_isolated`、`shared_neighbors_semantics`、`splits_have_positive`、`capture_rate_equals_recall`、`threshold_respects_capacity`、`cost_curve_complete`、`rejection_comparison_present`、`label_delay_returns_skip`。
- [x] P0-15 记录与正文一致：正文已去掉 `GEN_SEED=8101` 与精确规模；CHECKLIST 如实记录“正文不写具体行数/seed/读数”；review-record 补“我跑了什么/查了什么/发现/结论/残余风险”；RUNS/REPORT 标“待调度方实跑”；不写成“已通过”。
- [x] 试读 16/19 阈值退化：容量内代价使漏报代价恒存在，阈值不再退化为“全不查”（`selected_on_val.reviewed <= k` 且可大于 0）；正文 §5 解释容量是硬约束、与“全判不查最优”退化的区别；`test_capacity_only` 改名并注释（阈值 0 的容量内读数）。
- [x] 试读 17/18：`stability` 标签未到输出 `skip` 与正文一致；`scorecard` 输出 `bins`（分箱边界、WOE、逐箱计数）与 `rejection_inference.comparison`，必做 6 可记录“分箱/WOE”和“获批 vs 重加权对照”；正文 §3 说明本夹具 IV 被小样本放大、不可按常规定性读。
- [x] 试读 20/21/22/23：`graph` 输出说明正常账户小范围共用；正文 §6 说明设备/IP 按账户独立构造（不再写 170/150）；`rules` 删除未使用的 `new_account_share` 并输出教学正例命中/漏报与 `injected_positive`/`review_label`；`sequence` 团伙账户事件集中且动作单一，`burst_ratio` 改按观察窗归一。

## 正文与图片

- [x] 正文 `book/track-b/08-risk-anomaly-detection.qmd`：YAML `crossref`、H1 `# 风控与异常检测`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§7、§8 L3 地图、章末练习/验收/自检/用时/下一章问题与主流做法句
- [x] 概念预算固定 3 簇：C-B8-1 规则、图模型与序列模型；C-B8-2 评分卡、WOE/IV、稳定性/漂移与拒绝推断；C-B8-3 类别不平衡与阈值选择；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b8-1-risk-pipeline-{light,dark}.svg`、`fig-b8-2-threshold-review-{light,dark}.svg`；正文写 `assets/images/b08/...` 并成对引用；风控反馈环用 Mermaid `{mermaid}` 放 §4；不加第 3 对、不做动画；SVG 中“共享邻居”改为“共同邻居”
- [x] §1 用“疑似异常流量／疑似刷量／建议人工复核／不在会上做处置决定”，不出现处置类表述；拾光集市只作背景，不新增其风控规则、标签、字段、处置流程或数字；不写内部案例编号、不写行数/seed/读数
- [x] 内容边界按定稿 §3.4 第 8 条：规则、图模型、序列模型、类别不平衡与阈值选择；评分卡、WOE/IV、PSI、特征稳定性、模型漂移、拒绝推断、SHAP；校准回链上一章《广告算法》
- [x] 只回链不重推：基础册第 29 章指标/阈值/校准、第 30 章 LR、第 31 章 SHAP 基础、第 32 章距离型异常、B3–B7 同层内容；PSI 公式本章保留一次；漂移三类+输出分数分布；`ok`/`review_required`/`skip`
- [x] 图模型 L2 停在关系图、并查集/连通分量、共同邻居/度数/团伙规模、滑窗/突发/间隔/转移特征；GNN、GraphSAGE、GAT、图数据库、深度序列模型只在 §8 L3 地图与边界句，不进 L1/L2 验收、练习与测试
- [x] SHAP 段落只写业务解释、口径边界与“解释是模型行为”，公式一句回链基础册第 31 章；不装 SHAP 库、无 SHAP 依赖
- [x] E5 只在 §8 L3 保留一句“系统设计模板见 E5 风控/反作弊案例”，不列题单、不写架构步骤
- [x] 下一章统一写《A/B 实验与因果》；监控平台、告警、SLO、事故复盘、重训流水线只写“留监控与 MLOps 章节”；《监控与 MLOps》回链本章
- [x] 不写“模型回归评测”，统一“模型能力回归评测”/“退化评测”；不混用测试集/评测集；不写“显然/易得/众所周知”
- [x] 正文图表自动编号用 `@fig-`/`@tbl-`，不手写图表号；正文相对项目根写 `assets/images/b08/...`；正文不写内部案例编号、方向名、裸章号

## 代码与文档

- [x] `code/shiguang/track-b/b08/`：`data.py`、`rules.py`、`graph.py`、`sequence.py`、`scorecard.py`、`stability.py`、`threshold.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、README/REPORT/RUNS/CHECKLIST/review record
- [x] 依赖：`requirements.txt` 唯一入口，`numpy==2.5.5`、`pytest==9.0.3`、`ruff==0.14.0` 与 b01/b03–b07 一致；不引入 PyTorch、SHAP 库、NetworkX、图数据库驱动、决策引擎或外部服务
- [x] 公共指标只读复用沿用 b03–b07 的只读别名加载方式（`common_eval_metrics`）；不重写分类指标公式；不改 `code/shiguang/common/evaluation/`
- [x] 合成夹具与文档统一标“合成夹具，不是数据集；不用于业务读数/不进入案例圣经”；ID 前缀按开头连续字母判定，测试断言不与已登记前缀重叠，README 写出 seed 与前缀清单；不新增数据登记条目；不改 `docs/case-shiguang.md`
- [x] 未改主 `book/_quarto.yml`、未发布、未写 `published.txt`；未改其他章、其他册、`book/common/`、`pipeline/`；`book/track-b/_quarto.yml` 仅本地预览加入本章；`GLOSSARY.md` 补 B8 术语与边界
- [x] 第 2 轮修改（按主编/试读 18 条）：分箱改为“唯一取值 ≤ n_bins 按取值中点建箱、连续分位去重”，补 `bin_edges_no_duplicate`/`graph_rule_features_non_degenerate`；`scorecard` 改用验证集选出阈值并输出 `selected_threshold_on_val`；`rejection_inference` 重加权贯穿 WOE/IV；`precision_above_threshold` 改超阈值分母；正例切分 10/1/1 使 val/test 正例率仍在 1%–5%；`stability` 段落删除 `prior_events` 重复说明；正文补并查集/度数/代理指标/外推/ROC-AUC 定义与小样本阈值说明；README/REPORT/RUNS/CHECKLIST 同步
- [x] 本轮未改定稿、案例圣经、已保存的 B1–B7 与 `published.txt`

## 本机实跑（待调度方实跑）

## 本机实跑（部分已实跑，见 RUNS）

- [x] 第 1 轮调度方实跑：`scripts/count_cjk.py` 输出正文 8297 CJK（未超 8,300）；`main.py check` 通过、各子命令可跑通（发现的 P0/P1 已在第 2 轮修改）
- [x] 第 2 轮调度方实跑：`main.py check` `status="pass"`；`scorecard` 输出 `training_n=93`、`training_positives=12`、`total_positives=14`、`selected_threshold_on_val=0.99`、`val_eval.positive_rate=0.028571`、`test_eval.positive_rate=0.029412`；`threshold`：`test_evaluation_once` reviewed=1、precision_above_threshold=1.0、recall_above_threshold=1.0、total_cost=0.0；`test_capacity_only` reviewed=10、precision_in_capacity=0.1、false_alarm=9、total_cost=9.0
- [ ] 第 3 轮小修后重跑：`python main.py check` / `rules` / `graph` / `sequence` / `scorecard` / `stability` / `threshold`（待调度方实跑）
- [ ] `python -m pytest -q`（待调度方实跑；预期主测试通过、练习 5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`（待调度方实跑）
- [ ] `scripts/count_cjk.py book/track-b/08-risk-anomaly-detection.qmd`（待调度方实跑；以脚本为准）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检（待调度方实跑）
- [ ] CI（`track-b.yml` 是否加 b08 行）、发布配置（`_quarto-publish.yml` 是否加 b08）与索引（`index.qmd` 是否加 b08）实跑验证，未实跑前标“未验证”；当前发布配置/索引/CI 仍止于 B7，发布前必补
