# B8 review record

> 状态：第 4 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-b`（见 `RUNS.md`）。

> 状态：评审通过后第 3 轮小修（文字口径与运行记录回填）；第 2 轮调度方实跑见 `RUNS.md`；第 3 轮仅改文字，工程门待调度方重跑，未写成“已通过”。

- 日期：2026-12-25
- 范围：`book/track-b/08-risk-anomaly-detection.qmd`；`book/track-b/assets/images/b08/fig-b8-1-risk-pipeline-{light,dark}.svg`、`fig-b8-2-threshold-review-{light,dark}.svg`；`book/track-b/_quarto.yml`（仅本地预览加入本章）；`code/shiguang/track-b/b08/`（`data.py`、`rules.py`、`graph.py`、`sequence.py`、`scorecard.py`、`stability.py`、`threshold.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`GLOSSARY.md`（补 B8 术语与边界说明）
- 依赖：Python 3.12；NumPy（`numpy==2.5.5`）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only；无 GPU、无 API key、无 Docker；不引入 PyTorch、SHAP 库、NetworkX、图数据库驱动、决策引擎、消息队列、数据库或外部服务
- 数据边界：`data.py` 运行时生成合成风控夹具，不是数据集；不用于正文读数、不进入案例圣经；不新增数据事实/字段/ID/schema/seed/gold；不改任何已登记教学数据
- AI 生成说明：正文、图与代码由 AI 代理起草；本轮修改由 AI 代理按主编 15 条 + 试读 7 条逐条落实；未验证项如实列在下方

## 意图

交付方向 B 第 8 章 B8《风控与异常检测》的最小可运行教学章：规则、关系图与序列三视角，评分卡与 WOE/IV、拒绝推断、分数贡献解释，PSI/特征稳定性与模型漂移，类别不平衡下代价敏感阈值与复核容量，以及合成夹具上的对照、构造示例评估与测试。

## 第 1 轮修改：我跑了什么 / 查出什么 / 改了什么

- **执行环境**：沙箱未授予 `python`/`pytest`/`ruff`/`quarto` 执行权限；**未实跑任何命令**。以下“查出什么”来自静态读代码与逐条对照主编/试读意见，非运行结果；工程门待调度方实跑。
- **检查项与发现**（逐条对应主编清单）：
  1. `metrics.topk_metrics` 第 97 行 `capture_rate = found / len(selected)`，与 docstring“查到的正例/全部正例”不符，实际等于 `precision_at_k`；测试未断言该字段 → 改为 `found / positives`（与 `recall_at_k` 同口径），补 `labels=[1,0,0,0], k=2` 用例。
  2. `threshold.select_threshold_on_val` 只调用 `cost_at_threshold` 未传容量，`review_k` 仅用于展示 → `cost_at_threshold` 增加 `review_capacity` 参数，复核清单限制为“≥ 阈值里最高的前 k 条”，代价在清单内算；`select_threshold_on_val` 传入 `review_k`；补容量约束与完整 `cost_curve` 断言。
  3. `rejection_inference` 算 `weighted_labels` 后未用，没有两套模型对照 → `fit_scorecard`/`_fit_logistic` 支持 `sample_weights`；`rejection_inference` 新增 `comparison`（仅获批样本 vs 分层重加权，两套权重、AP、topk、`delta_average_precision`）；`main.scorecard` 传入特征与 train/eval id 并输出；补测试。
  4. 正文写 `240/170/150` 与 `GEN_SEED=8101`，实际去重后设备 130、IP 118 → 正文 §6 改为“二百个左右账户…以 README/RUNS 为准”并删去正文 seed；头文件第 21 行同步；README/REPORT 改为按构造口径的实际去重数（重构后为 226/227，以 `generate()` 为准）。
  5. `hidden_synthetic` 取团伙前 4 + 2 新号，排序后按 `%3` 切分导致 train 正例全是非团伙、val/test 全是团伙，`shared_neighbors` 权重为 0、test AP 低于正例率 → 教学正例改为 12 个团伙账户全部（按排序轮转 train/val/test 各 4）+ 2 个非团伙新号放 train；团伙事件集中 `[0,30]` 分钟且动作全 `listing_view`；团伙单独成分量，train/val/test 正例模式一致。
  6. 正文称“图神经网络与图数据库只在 §8 地图里”，§8 未列 GNN → §8 补 GNN/GraphSAGE/GAT 与托管图数据库类别句（不实现、不进 L1/L2）。
  7. `graph.py` 的 `shared_neighbors` 实为同设备同 IP 同址账户数 → 改为账户图上真正的共同邻居数（与邻居共享的邻居最大值）；团伙 12 人共用设备/IP 时为 10；正文/术语/GLOSSARY/测试/`practice` 同步。
  8. 随机设备/IP 抽样把正常账户连成 173 人巨分量 → 改写设备/IP 分配：团伙 12 人共用一组，正常账户各自独立，另留 3 对正常共设备 + 2 对正常共 IP；不再随机抽 `N_DEVICES`/`N_IPS`；`graph` 输出说明正常小范围共用。
  9. `drift_report` 收到 `labels_available=False` 但仍返回 `review_required` → `labels_available=False` 时整体 `skip` 并给 `overall_reason`；`main.stability` 同时输出 `drift`（标签未到）与 `drift_with_labels_available`。
  10. 稳定性只查两个互补二值列、无分数分布 → 改为 `is_new`、`account_age_days`（固定边界）、`events_10m`（固定边界）与 `model_score`（`score_drift_check` 等宽 5 箱）；移除 `prior_events` 检查；`data` 老账户 `prior_events` 可 <12；`main.stability` 传入分数。
  11. 评分卡特征缺序列与规则分 → `FEATURE_NAMES` 增 `degree`、`events_10m`、`burst_ratio`、`action_switch_ratio`、`rule_score`；`data.generate` 先算图/序列/规则再拼特征；`check` 新增 `features_include_three_views`。
  12. 代价曲线只返回 `curve_head` → 返回完整 `cost_curve` 与 `min_cost_thresholds`；`threshold` 命令输出完整曲线；`check` 新增 `cost_curve_complete`。
  13. `practice.ring_score_quick` 与 `graph.ring_score` 口径不一致 → 统一为 `(device_share, shared_neighbors, cc_size)` 与同公式；`test_practice.py` 增同口径断言。
  14. 测试与 `check` 未覆盖核心契约 → 补 `capture_rate`、容量约束、共同邻居语义、团伙单独分量、拒绝对照、标签延迟 `skip`、分数漂移等断言；`check` 的 `features_no_labels` 同时检查特征清单与每账户特征字典；删除误名 `open_review_labels_hidden`，新增 `features_include_three_views`、`graph_ring_isolated`、`shared_neighbors_semantics`、`splits_have_positive`、`capture_rate_equals_recall`、`threshold_respects_capacity`、`cost_curve_complete`、`rejection_comparison_present`、`label_delay_returns_skip`。
  15. 记录与交付不一致 → 正文去掉正文 seed 与精确规模；CHECKLIST 如实说明；本 review record 补“我跑了什么/查了什么/发现/结论/残余风险”；RUNS/REPORT 标“待调度方实跑”。
  16. 试读 16/19：容量内代价 + 正例模式一致后，阈值不再退化为“全不查”；正文 §5 解释容量硬约束；`test_topk_only` 改名 `test_capacity_only` 并注明阈值 0；`main.stability`/`scorecard` 输出与正文一致。
  17. 试读 17/18：`stability` 标签未到 `skip` 已改；`scorecard` 输出 `bins`（边界、WOE、逐箱计数）、`iv_caution` 与 `rejection_inference.comparison`；正文 §3 说明本夹具 IV 不可按常规定性读。
  18. 试读 20/21/22/23：`graph` 不再出现巨分量；正文不再写 170/150；`rules` 删未使用 `new_account_share`，输出教学正例命中/漏报与 `injected_positive`/`review_label`；`sequence` 团伙事件集中、动作单一，`burst_ratio` 按 720 分钟观察窗归一。
- **残余风险 / 未验证**：
  - 未实跑：`python main.py check/rules/graph/sequence/scorecard/stability/threshold`、`pytest`、`ruff check .`、`ruff format --check .`、`compileall -q .`、`scripts/count_cjk.py`、`quarto render book/track-b` 与深浅图/Mermaid 目检；
  - 正文字数：本轮 grep 粗算全文汉字约 9,300（高于 8,300 上限），压缩可能影响本轮新增的说明；需主编裁决是否接受当前篇幅或后续再压（不能压掉必做/验收）；
  - 夹具读数（AP、IV、PSI、阈值）均为静态推理，未实跑确认；尤其新教学正例布置下 train/val/test 的“全判不查退化是否消除”需实跑 `scorecard`/`threshold` 验证；
  - 发布配置/索引/CI 仍止于 B7，按任务书留待发布阶段；
  - L3 地图的真实系统/GNN 未实机验证。

## 第 2 轮修改：我跑了什么 / 查出什么 / 改了什么

- **执行环境**：沙箱仍未授予 `python`/`pytest`/`ruff`/`quarto` 执行权限；**未实跑命令**。第 1 轮调度方实跑结果见 `RUNS.md`：`scripts/count_cjk.py` 正文 8297 CJK 未超上限，`main.py check` 通过、各子命令可跑通；第 2 轮“查出什么”来自调度方实跑输出与主编/试读清单。
- **检查项与发现**（逐条对应主编/试读清单）：
  1. `scorecard.bin_edges` 分位边界对离散特征塌缩（`edges=[1.0,1.0,1.0]`），图/规则六项 IV 与权重为 0 → 唯一取值 ≤ n_bins 时按取值中点建箱、连续分位去重；`check` 新增 `bin_edges_no_duplicate` 与 `graph_rule_features_non_degenerate`；补 `test_bin_edges_discrete_unique_values_and_no_collapse`、`test_fixture_graph_rule_features_non_degenerate`。
  2. 正文“正例 1%–5%、Accuracy>95%”与实跑 val/test 正例率约 10% 不符 → 教学正例切分改为团伙 10/1/1 + 2 新号（仅 train），使 val/test 正例率落回 1%–5%；`check` 新增 `val_test_positive_rate_in_range`；正文 §5 说明本夹具正例率口径与小验证集。
  3. `rejection_inference` 重加权只作用于逻辑回归、未进 WOE/IV，实跑两边 AP 相同 → `woe_iv` 支持 `sample_weights` 且 `fit_scorecard` 透传，使加权贯穿 WOE/IV 与逻辑回归；正文/README/REPORT 写明加权贯穿两阶段。
  4. 验证集选出阈值在测试段反而比容量内 top-k 基线差 → 正文 §5、README §4 增小样本说明（验证集过拟合、val/test 分布差异、`test_evaluation_once` 与 `test_capacity_only` 两种口径）；必做 7 要求记录差异。
  5. RUNS/CHECKLIST 字数记录写“超 8,300”与实跑 8297 不符 → RUNS/CHECKLIST/review-record 更正为实测 8297，删“需压缩”错误判断。
  6. README `compute` 字段名笔误 → 改为 `cost`。
  7. REPORT 新账户比例 0.20/0.70 为生成参数 → 明确写成生成概率/设计参数，实际比例以 `stability` 输出为准。
  8. README“三段正例模式一致”与 `test_practice.py` 过期注释 → 改为“团伙 12 个正例 10/1/1 + 2 个非团伙新号仅放 train”；practice 注释改为当前团伙实际值 device_share=12/shared_neighbors=10/cc_size=12。
  9. 试读 P0 分箱塌缩同第 1 条；试读 P0 `scorecard` 固定 0.5 阈值 → 改为与 `threshold` 一致用验证集选出的阈值，输出 `selected_threshold_on_val` 与 `val_test_note`。
  10. `precision_above_threshold` 用了容量内分母 → 改为 `above_threshold` 计数为分母，`precision_in_capacity` 用容量内清单；补测试断言；README/正文说明两个字段分母。
  11. “正例仅十余人”表述与实跑不符 → 统一改为“训练段 12 个正例、全部正例 14 个”（正文/README/REPORT/`iv_caution`）。
  12. `metrics.py` 文档称含 WOE/IV，实际 WOE/IV 在 `scorecard.py` → 更新 `metrics.py` 文档、README、正文 §6 模块分工。
  13. 正文 §4 讲 `prior_events` 重复 PSI 但稳定性检查已不查它 → 删除该段说明。
  14. 运行记录只有字段名无读数 → RUNS 补第 1 轮实跑结果（含 8297、check 通过）、REPORT/README 补小样本注意与预期读数字段说明。
  15. `threshold` 选阈值测试段与 top-k 差异 → 正文 §5/README §4 增加解释；必做 7 要求记录两者差异。
  16. “并查集”“度数”“代理指标”“外推”未定义、正文缺 ROC-AUC 对照 → 正文 §2 补并查集/度数一句，§4 补代理指标/外推一句，§5 补 ROC-AUC 与 PR-AUC 对照半句。
- **残余风险 / 未验证**：
  - 未实跑：第 2 轮修改后的 `check`/`rules`/`graph`/`sequence`/`scorecard`/`stability`/`threshold`、`pytest`、`ruff`、`compileall`、`scripts/count_cjk.py`（第 2 轮正文加了定义句，需重新计数确认 ≤8,300）、`quarto render` 与目检；
  - 新正例切分（val/test 各 1 正例）下 `graph_rule_features_non_degenerate` 与 `val_test_positive_rate_in_range` 须由调度方实跑确认；
  - 发布配置/索引/CI 仍止于 B7；L3 真实系统/GNN 未实机验证。

## 第 3 轮小修（评审通过后）

- 按试读/主编 4 条：`main.py` `val_test_note` 改为“正例率约 3%（教学假设 1%–5%）…可能更好也可能更差”；正文 §5 与 README §4、必做 7 的阈值差异说明改为“可能更好也可能更差”，并点明本夹具阈值 0.99 只复核 1 人、容量口径复核 top-10，以及 `precision_above_threshold` 与 `precision_in_capacity` 分母不同；正文 §21 数据边界措辞改为“不写数据规模、seed 与本机读数（夹具构造正例数除外）”；`REPORT.md`/`CHECKLIST.md`/`RUNS.md`/`review-record.md` 更新轮次与第 2 轮实跑读数（`check status="pass"`、`scorecard` `training_positives=12`/`selected_threshold_on_val=0.99`、`test_evaluation_once` 与 `test_capacity_only` 读数）。
- 本轮只改文字，不改代码逻辑；工程门待调度方重跑。

## 结论

第 1 轮按主编 15 条 + 试读 7 条、第 2 轮按主编/试读 18 条、第 3 轮按评审后 4 条小修完成代码、正文、图表与文档修改；第 2 轮调度方实跑通过，第 3 轮仅文字修改待调度方重跑工程门，不写成“已通过”。残余风险见上。
