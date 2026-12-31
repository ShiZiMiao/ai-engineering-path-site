# B7 构造示例评估与风险说明

> 本文件是构造示例评估与风险说明（REPORT），对应 `book/track-b/07-advertising-algorithm.qmd` 的 `b07` 合成夹具。
> **合成夹具，不是数据集；不用于业务读数、不进入案例圣经。**
> 本轮起草环境未执行 `python`/`pytest`/`ruff`/`quarto render`（命令被沙箱拦截）；表中读数均标“按本机复跑回填”。

## 1. 数据生成口径

- 生成器：`data.py` 的 `generate(seed=7101)` 与 `generate_auction_stream(seed=7111)`；运行时生成、不落盘；同一 seed 两次生成完全一致。
- 规模（区间）：6 家广告主（`ADV001`–`ADV006`）、12 条广告（`AD001`–`AD012`）、train/calib/test 三段曝光日志各 1,000–1,500 条、竞价请求流 4,800 条分 12 个时段；数量以代码为准。
- 计费与出价：广告主 `ADV001`–`ADV004` 为 CPC、预算 6–22 元教学单位；`ADV005`–`ADV006` 为 CPA、预算 12/14 元；每条广告有 `bid`、`base_ctr`、`base_cvr`、`quality`（`quality` 只作夹具字段，不进入本章最小基线特征）。
- 真实点击概率：`base_ctr × SLOT_CTR_FACTOR[slot] × (类目匹配 1.3 / 不匹配 0.8)`；真实转化概率：`base_cvr × (类目匹配 1.2 / 不匹配 0.9)`。
- 切分与分布：`exposure_id` 顺序编号 `EXP000001…`，三段不交；train 段广告位分布 `(0.80, 0.15, 0.05)`（集中在高点击广告位），calib/test 与竞价请求流为 `(0.20, 0.40, 0.40)`；这使训练日志估出的原始 pCTR 在近期段系统性偏高。
- 曝光选择偏差：日志段每个请求随机抽 4 条候选，按真实 pCTR 加 25% 噪声挑赢家（不是随机曝光），模拟“历史排序器选择曝光”带来的样本偏差。
- 竞价请求流：每个候选带预抽样的 `true_pctr`/`true_pcvr`/`clicked`/`converted` 与 `bid`/`billing`；同一请求流可在 GFP/GSP、原始分/校准后分、四种预算策略之间做配对比较。
- 业务阈值代价（教学假设，不是平台规则）：判展示但未点击记 1.0，漏掉会点击记 3.0；阈值网格 0.005–1.0、步长 0.005。
- ID：`ADV…`/`AD…`/`AUID…`/`ARQ…`/`EXP…` 泛化顺序编号；前缀口径是开头连续字母 token，与已登记教学集的字母 token（如 `IM`、`U`、`E`、`EV`、`PR`、`IP`、`SM`、`FAM` 等）逐 token 比对不重叠，不使用已登记教学集 ID 前缀。
- 不新增数据事实/字段/ID/schema/seed/gold；不改本目录外任何已登记教学数据或 `docs/case-shiguang.md`。

## 2. 模型、校准、竞价与预算口径

- pCTR 分层统计：全局 → 广告 → (广告, 类目匹配)，平滑权重 20 / 10；pCVR 同理，平滑权重 10 / 10，只在 train 点击样本上拟合；特征 `FEATURE_NAMES = ["ad_id", "match"]`，不含标签。
- 校准（`calibrate.py`）：Platt scaling 为取 logit 后在 logit 上拟合逻辑回归 `sigmoid(a·logit(p)+b)`（Newton 迭代、极小 L2）；Isotonic regression 先把同分样本聚合成 (标签和, 样本数) 再做 PAVA 保序分块，保证重复分数取加权均值；校准器只在 calib 段拟合，test 段只评估一次。
- 校准读数（`metrics.py` 本地补充）：等宽 10 箱；空箱跳过并在 `empty_bins` 记下标；ECE = Σ(箱内样本数/n)·|平均预测−实际正例率|；Brier = mean((p−y)²)；LogLoss 裁剪到 [1e-12, 1−1e-12]。
- eCPM：CPC 为 `pCTR × bid × 1000`；CPA（按转化出价）为 `pCTR × pCVR × bid × 1000`；每次曝光期望成本 = eCPM / 1000。
- GFP：赢家付自己的出价，期望成本 = 自己的 eCPM / 1000。
- GSP：赢家按下一位 eCPM 反推每次事件单价 `next_ecpm / 1000 ÷ 事件概率 + 0.01`，再按自己的事件概率折算为每次曝光期望成本，并封顶到自己的出价；无下一位时按保留价或 0 兜底。
- 保留价：eCPM 低于 `reserve_ecpm` 的候选不参与排序；默认 0。
- VCG：只作机制直觉与选做小算例，主流程不实现。
- 预算策略：`greedy`（无 pacing）、`budget_cap`（时段配额 = 预算/12）、`uniform_pacing`（按进度偏差调乘子，gain 0.8、裁剪 [0.25, 1.6]）、`freq_cap`（在 uniform pacing 上加同一用户/同一广告主曝光上限 2）；预算耗尽即退出，花费不超过预算。

## 3. 构造示例检查项与读数

| 检查项 | 命令 | 预期/待复跑回填 | 说明 |
|---|---|---|---|
| 合成夹具可复现与 ID 前缀 | `python main.py check` | `reproducible=true`、`id_prefix_ok=true` | 同一 seed 两次生成一致；`ADV/AD/AUID/ARQ/EXP` 前缀（字母 token 口径） |
| 三段切分不交 | `python main.py check` | `splits_disjoint=true` | train/calib/test 的 `exposure_id` 不交 |
| pCTR/pCVR 范围与无标签特征 | `python main.py check`、`pytest` | `pctr_in_range=true`、`features_no_labels=true` | 特征只用广告 ID 与类目匹配 |
| 最小 pCTR/pCVR 基线 | `python main.py pctr` | 按本机复跑回填 | 预期 calib 段 `mean_pred > actual_rate`；AUC 接近 0.5 是预期 |
| 校准对照与业务阈值 | `python main.py calibrate` | 按本机复跑回填 | 预期 Platt/Isotonic 的 test ECE 低于原始分；Platt AUC 不变，Isotonic 合并同值后 AUC 可能变；阈值在本夹具代价下会落到 1.0（全不展示） |
| eCPM 与 GFP/GSP | `python main.py auction` | 按本机复跑回填 | 对照原始分与 Platt 校准后的赢家/收入/花费；`--rounds-out` 得逐轮明细 |
| 预算控制与流量分配 | `python main.py budget` | 按本机复跑回填 | 四种策略配对比较；`total_spend <= total_budget` |
| 工程门 | `pytest`、`ruff check .`、`ruff format --check .`、`compileall -q .` | 按本机复跑回填 | 未跑项标“未验证” |

## 4. 限制与不适用项

- 合成夹具是小规模、按参数模板构造的测试夹具，不是平台真实广告主/广告/竞价日志；不用于推断线上效果、延迟、吞吐、成本或选型结论。
- 最小 pCTR/pCVR 故意只用两个特征，原始分偏高是夹具设计（训练段广告位分布与近期段不同导致）的预期现象；换特征、换校准集大小或换模型都会改变读数，对照只用于跑通口径与流程。
- 校准为最小实现：Platt 用 Newton 迭代、Isotonic 用 PAVA；不处理多分类、多目标、联合校准或多个校准器的选择。
- 竞价只做 GFP/GSP 与保留价的最小实现；不实现多槽位拍卖、质量度加权、预算约束下的机制设计、策略性出价均衡或 VCG 批处理。
- 预算模拟为单请求逐条模拟，不实现实时广告服务器、分布式预算一致性、频控跨设备/跨会话、延迟转化归因与反馈回路治理。
- 所有读数只反映本套合成夹具与固定超参；本轮起草环境未执行命令，读数需调度方或主编按 README 复跑后回填。
