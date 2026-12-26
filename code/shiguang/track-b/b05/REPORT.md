# B5 构造示例评估与风险说明

> 本文件是构造示例评估与风险说明（REPORT），对应 `book/track-b/05-recommender-advanced.qmd` 的 `b05` 合成演示。
> **合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。**
> 初稿 2026-12-24 经调度方本机实跑（`pytest` 13 passed、5 skipped，`ruff`/`format`/`compileall` 通过，见 `RUNS.md`）；第 1–2 轮修改后复跑待调度方，本文件读数在复跑后按实际输出回填，正文不预填。

## 1. 数据生成口径

- 生成器：`data.py` 的 `generate(seed=5301)`；运行时生成、不落盘；同一 seed 两次生成完全一致。
- 规模（区间）：60 用户、40 商品、5 个品类、7 天；每用户每天 4 条曝光（千级）；每次点击生成一条行为记录（数百条）；数量以代码为准。
- 时间切分：前 5 天 `train`、后 2 天 `val`；`exposure_time < TRAIN_CUTOFF` 记 `train`。
- 多标签：`clicked` 0/1；`converted` 只在点击后可能为正；`convert_known=0` 时 `converted=None`——train 样本的转化时间晚于 `TRAIN_CUTOFF`（延迟标签在切点时尚未回填）或 10% 模拟缺失；val 样本以观测终点 `HORIZON_SECONDS` 为界或 10% 模拟缺失；`dwell_seconds` 连续秒（未点击为 0，是有效观测）。
- ID：`U001`、`P001`、`X000001`、`H000001` 泛化顺序编号，不使用已登记教学集 ID 前缀。
- 不新增数据事实/字段/ID/schema/seed/gold；不改本目录外任何已登记教学数据或 `docs/case-shiguang.md`。

## 2. 负样本与时间窗口径

- 四类来源 + 假负例清洗（`negatives.py`）：`random`（全库均匀随机抽，每个正样本抽满 2 条，抽到正商品重抽，故 `n_negatives = n_positives × 2`）、`exposure_unclicked`（所选切分曝光未点击全部保留）、`in_batch`（批大小 4，同批其他正样本商品）、`popularity_downsample`（按 `1/popularity` 重采样，每个正样本抽满 2 条）、`cleaned`（对随机/曝光未点击/Batch 内过滤已点击与同品类商品后合并；不是独立来源）。
- 热门打压说明：`popularity_downsample` 只做负样本重采样、不做 logQ 校正，因此只压低负样本集合的热门占比，不保证推荐 top-K `hot_share` 下降（可能不降反升）。
- 假负例清洗（`clean_false_negatives`）：去掉该用户 cut 点前已点击过的商品，以及该用户点击过的品类中的商品；只做过滤，不做降权；返回清洗后的负样本与去掉条数。
- 采样偏差诊断：热门定义为热度前 20% 商品；输出各策略负样本数、覆盖商品数、`hot_item_share`（**负样本集合**里热门占比）与覆盖用户数。`tower` 的 `hot_share` 是**推荐 top-K 列表**里热门占比，两个口径不同。
- 时间窗检查（`time_window_check(..., split=)`）：按所选切分确定窗口 `[window_start, window_end)`，负样本时点须落在窗口内（`t=0` 补位记录不算泄漏）；另统计 `train_label_future_count`（train 已知转化标签晚于 `TRAIN_CUTOFF` 的条数，应为 0）；`train_before_val`、`future_leak_count == 0`、`train_label_future_count == 0` 都满足才 `time_window_aligned=true`。

## 3. 构造示例检查项与限制

| 检查项 | 命令 | 预期/待复跑回填 | 说明 |
|---|---|---|---|
| 合成数据可复现与 ID 前缀 | `python main.py check` | `reproducible=true`、`id_prefix_ok=true` | 同一 seed 两次生成一致；`X` 曝光 / `H` 行为 ID |
| 时间切分与时间窗 | `python main.py neg` | `train_before_val=true`、`future_leak_count=0`、`train_label_future_count=0`、`time_window_aligned=true` | train 过去 / val 未来 |
| 四类负样本来源与假负例清洗 | `python main.py neg` | 四类来源与 `cleaned` 均非空；`false_negatives_removed` 三键为整数；`cleaned` 不大于三类清洗前之和 | 清洗计数按本机复跑回填 |
| 采样偏差诊断 | `python main.py neg` | 预期 `random` 的 `hot_item_share` 高于 `popularity_downsample`（`check` 硬断言） | 合成演示，不构成日志结论 |
| 双塔召回对照 | `python main.py tower` | 五行策略（四类来源 + `cleaned`）的 `recall_at_k`、`hot_share`、`train_seconds` 按本机复跑回填 | `hot_share` 是推荐 top-K 列表口径；精确 top-K，不建 ANN 索引；未做 logQ 校正时 `popularity_downsample` 的 top-K `hot_share` 可能最高 |
| 时间窗错配对照 | `python main.py tower` | `leaked_val_positives > 0`；预期 `delta_recall > 0`（构造演示，只说明时间窗一致的必要性） | 不构成模型结论 |
| DIN 与基线 | `python main.py seq` | `no_sequence`、`mean_pool`、`din` 三行 AUC/LogLoss/耗时按本机复跑回填 | 小样本，不作模型优劣结论 |
| 多目标与单目标 | `python main.py multitask` | `single_task_ctr` 的转化/时长指标为 `null`；`multitask` 的转化/时长指标按本机复跑回填；`n_val_convert_known>0` | 转化损失按掩码只算已到达标签；点击与时长用全样本；融合权重为教学演示 |
| 工程门 | `pytest`、`ruff check .`、`ruff format --check .`、`compileall -q .` | 初稿实跑 13 passed、5 skipped、ruff/format/compileall 通过；第 1–2 轮修改后待调度方复跑 | 复跑后回填；未跑项标未验证 |

## 4. 限制与不适用项

- 合成曝光是独立同分布的小样本，不是平台真实日志；不用于推断线上效果、延迟、吞吐、成本或选型结论。
- 模型为教学最小实现：双塔只做精确 top-K；DIN 只用 8 条行为序列与 4 个时间桶；多任务用共享底层 MLP；超参数固定、无调参。
- 转化缺失/延迟按掩码处理只演示“只对已到达标签计损失”，不涉及标签延迟校正模型；融合分固定权重为教学演示，不代表业务权重，也不涉及概率校准与竞价。
- 负样本策略构造基于合成日志的简单规则；假负例清洗的同品类定义依赖合成品类字段，不代表业务同族定义。
- 所有读数只反映本套合成夹具与固定超参；第 1–2 轮修改后复跑前一律按“未验证”处理。
