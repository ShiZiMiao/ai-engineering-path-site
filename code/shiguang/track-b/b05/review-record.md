# B5 review record

> 状态：初稿 2026-12-24 经调度方本机实跑（`pytest` 13 passed、5 skipped；`ruff`/`format`/`compileall` 通过，见 `RUNS.md`）；第 1–2 轮主编/试读修改完成，复跑与双审待调度方进行。

- 日期：2026-12-24
- 范围：`book/track-b/05-recommender-advanced.qmd`；`book/track-b/assets/images/b05/fig-b5-1-sequence-attention-{light,dark}.svg`、`fig-b5-2-two-tower-negatives-{light,dark}.svg`；`book/track-b/_quarto.yml`（仅本地预览加入本章）；`code/shiguang/track-b/b05/`（`data.py`、`negatives.py`、`two_tower.py`、`sequence_model.py`、`multitask.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`GLOSSARY.md`（补 B5 术语与边界说明）
- 依赖：Python 3.12；NumPy（`numpy==2.5.5`，与 b01–b04 对齐）；PyTorch CPU（`torch==2.15.0+cpu`，与基础册第 38 章对齐，只进 `b05/requirements.txt`）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only；无 GPU、无 API key、无 Docker；不引入 ANN 引擎/向量库、推荐训练框架或外部服务
- 数据边界：`data.py` 运行时生成合成曝光日志、行为序列与多标签，不是数据集；不用于正文读数、不进入案例圣经；不新增数据事实/字段/ID/schema/seed/gold；不改任何已登记教学数据
- AI 生成说明：正文、图与代码由 AI 代理起草；未验证项如实列在下方

## 意图

交付方向 B 第 5 章 B5《推荐模型进阶》的最小可运行教学章：行为序列与兴趣建模（DIN/DIEN 结构与代价）、双塔向量召回与 Embedding、负样本采样（四类来源与假负例清洗、采样偏差、时间窗一致）、多目标排序（共享底层 + 三任务头、掩码、融合评估），以及构造示例与测试。

## 辅助编辑裁决落实（六条）

1. 最小深度模型用 PyTorch CPU：`torch==2.15.0+cpu` 与 `--extra-index-url` 只写进 `b05/requirements.txt`，不动 b01–b04；README 写清 CPU 安装；CI 留到上线/起草阶段，未跑标“未验证”。
2. DIEN 的 L2 深度：§2 只讲 DIN 结构与两个基线对照，DIEN 讲清兴趣演化（门控/GRU）+辅助损失的结构与代价，并明示“最小演化实现为选做，不纳入验收”；L2 必做只做 DIN + 两个基线。
3. 多目标：三目标（点击 0/1、转化 0/1 含延迟/缺失掩码、停留时长连续）；融合分固定权重并标注“教学演示，非业务权重”；`multitask.py` 对转化缺失/延迟显式掩码并写进测试；不写校准曲线或业务结论。
4. 合成曝光日志：`data.py` 含时间、位置、曝光未点击、延迟转化字段，固定内部 seed 与泛化顺序 ID；模块头、README、REPORT 三处都标“合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经”；`negatives.py` 时间窗检查（train 过去/val 未来、未来泄漏计数）写进测试。
5. 图片：固定 `fig-b5-1-sequence-attention-light/dark.svg`、`fig-b5-2-two-tower-negatives-light/dark.svg` 两对，加 §5 一张 `{mermaid}` 多目标图；不加第 3 对、不做动画。
6. ANN：`two_tower.py` 只做精确 top-K 测试打分并回链基础册第 54 章 ANN 与重合率，不引入任何 ANN 或向量库依赖；近似 vs 精确对照只保留在 L3 选做/挑战点名。

## 改动摘要

- 新增 B5 正文：H1 `# 推荐模型进阶`、轻量章首与折叠读法、§1 真实一天、§2–§7 覆盖行为序列（DIN/DIEN）、双塔向量召回、负样本采样、多目标排序、最小合成对照、排查、§8 L3 地图、章末练习/验收/自检/用时/下一章问题；
- 新增 2 对深浅 SVG：`fig-b5-1-sequence-attention`、`fig-b5-2-two-tower-negatives`；多目标结构用 Mermaid 放 §5；
- 新增 `b05` 代码：合成曝光/行为/多标签、四类负样本来源与假负例清洗/采样偏差/时间窗检查、双塔精确 top-K 对照与时间窗错配对照、DIN 与无序列/平均池化基线、共享底层三目标与单目标 CTR、CLI、练习 TODO、测试与文档；
- 公共指标沿用 b03/b04 的只读别名加载（`common_eval_metrics`）复用；公共包未提供的 LogLoss/Recall@K/热门占比/秩相关/top-K 重合在 `metrics.py` 本地补充并在 README 注明；不改 `code/shiguang/common/evaluation/`。

## 第 1 轮修改（2026-12-24，对应主编审核与读者试读）

- 正文 `05-recommender-advanced.qmd`：
  - 多目标段：改为“点击与停留时长用全部样本（未点击记 0 秒，是有效观测）；转化损失只对‘点击且标签已到达’的样本计”，与 `multitask.py` 一致；图注仍只写“转化任务带掩码”。
  - 负样本：随机负采样改回“从全库随机抽”（与 `negatives.py`、GLOSSARY 一致）；假负例清洗写明是对前几类负样本的过滤、不是独立来源，`cleaned` 是三类清洗后合并；增补 `neg` 的 `hot_item_share`（负样本集合）与 `tower` 的 `hot_share`（推荐 top-K 列表）两个口径的区分；排查表同步。
  - 挑战新增第 4 条“精确 top-K vs 简单分桶近似对照（不引入 ANN 库）”，使 §3/§8 的“近似 vs 精确对照只在挑战里点名”有落点。
  - 自检“参考思路”补第 6 题作答，并修正“转化缺失/延迟按掩码、点击与时长用全样本”表述。
  - 时间窗：`data.py` train 转化标签只认 `TRAIN_CUTOFF` 前已到达、val 以观测终点为界；正文 §6 写明；`time_window` 检查增补 `train_label_future_count`，正文与排查表同步。
  - §2 补 Embedding、softmax、GRU 的一句话定义；DIEN 的“辅助损失”给定义；§3 补余弦相似度一句；回链 44/45 保留但不重推。
- 代码：
  - `data.py`：`split` 先用于 `label_horizon`（train 用 `TRAIN_CUTOFF`，val 用 `HORIZON_SECONDS`）。
  - `negatives.py`：随机负采样改回 `rng.integers` 全库均匀抽；`clean_false_negatives` 增加 `cutoff` 参数并改名为 `_clicked_before`；`build_negatives` 按 `split` 传 `cutoff`；`time_window_check` 增加 `split`、`window_start`/`window_end`、`train_label_future_count`，按所选切分窗口判泄漏。
  - `sequence_model.py`：`build_sequences` 输出 `seq_event_times` 供测试断言严格过去。
  - `tests/test_b05.py`：`test_sequences_only_use_strict_past` 断言每个非 padding 事件时间严格早于曝光时点；新增 `test_time_window_check_accepts_val_split_and_detects_future_leak`、`test_train_convert_labels_arrive_before_cutoff`、`test_fixture_declaration_and_no_network_imports`、`test_no_banned_terms_in_sources`（主测试 13 → 16 条）。
- 文档：
  - `README.md`/`REPORT.md`/`CHECKLIST.md`/`review-record.md` 补“调度方初稿实跑”状态，未跑项写“待调度方复跑”；`RUNS.md` 更正文件数为 10 个 `.py`、补第 1 轮修改待复跑项。
  - `GLOSSARY.md`：补行为序列、门控循环单元（GRU）、兴趣演化、辅助损失、多任务学习条目；假负例清洗去掉“降权/曝光不确定”；边界说明补随机负采样为均匀抽、两个热门口径区分。

## 第 2 轮修改（2026-12-24，对应主编审核与读者试读）

- 正文 `05-recommender-advanced.qmd`：
  - §4 热门打压段与 §7 排查表：写明 `b05` 的 `popularity_downsample` 只做负样本重采样、**未做 logQ 校正**，只压低负样本集合热门占比（`hot_item_share`），不保证推荐 top-K `hot_share` 下降（可能不降反升）；要压 top-K 需配 logQ 校正；选做 2 补“或补上 logQ 采样概率校正”。
  - §2 词条：Embedding 定义改为“训练后常一起出现或语义/行为相近的 ID，向量才相近，不是编号相近就相近”；“四类负样本来源 + 假负例清洗”口径在章首/§2/§4/§6/必做/验收/自检统一（原“五类来源”改掉）；§4 假负例清洗写明是过滤而非独立来源、`cleaned` 为三类清洗后合并。
  - §3 补“**点积**（dot product，把两个向量对应分量相乘再相加，得一个标量）与**余弦相似度**（点积除以各自长度，只看方向）”。
  - 图注/fig-alt 与两对 SVG 中的“五类来源/五张卡片”改为“四类负样本来源与假负例清洗（过滤后合并）”；画布中“热门打压”卡片与底注同步 logQ 口径。
- 代码：
  - `negatives.py`：模块/类/`build_negatives` docstring 改为“四类来源 + 假负例清洗（对前三类过滤后合并成 cleaned）”；`random` 与 `popularity_downsample` 改为 `while drawn < 2` 抽满 2 条（遇到正商品重抽）；热门打压注释改为“只做负样本重采样，未做 logQ 校正”。
  - `main.py`：`neg` 子命令帮助改为“四类负样本来源与假负例清洗、采样偏差与时间窗检查”。
  - `tests/test_b05.py`：`test_negative_strategies_and_diagnostics` 新增 `len(random) == 2 * len(positives)` 与 `len(popularity_downsample) == 2 * len(positives)` 断言。
- 文档：
  - `README.md`/`REPORT.md`/`RUNS.md`/`CHECKLIST.md` 统一为“第 1–2 轮修改后待复跑”，`README.md` §4/§5、`REPORT.md` 开头/§2/§3、`RUNS.md` 第 1–2 轮节、`CHECKLIST.md` 实跑节写明第 2 轮内容；`GLOSSARY.md`“热门打压”与边界说明同步“未做 logQ/四类来源”。
  - 两对 SVG 的标题/desc/卡片/底注与正文同步。

## 第 2 轮小修（2026-12-24，审核方复核）

- 五份文档统一为“第 1–2 轮修改后待复跑”：`REPORT.md` 第 36/44 行、`README.md` §4/§5、`RUNS.md` 第 1–2 轮节与字数段、`CHECKLIST.md` 开头与实跑节标题、`review-record.md` 状态行均改为“第 1–2 轮”；`RUNS.md` 增补第 2 轮改动说明，`review-record.md` 增补本节。
- 正文 §4 与 `negatives.py` 注释：把“训练后 logQ 校正”改为“logQ 校正”（logQ 是训练采样概率/损失上的校正，不是训练后步骤）。

## 我跑了什么 / 我查了什么（本轮，作者环境无执行权限）

- 已做静态检查：正文 CJK 计数（去代码块、去章首口径，与 `scripts/count_cjk.py` 同口径）、禁用术语与图片路径扫描、图表引用 `@fig-`/`@tbl-` 扫描、五份文档（README/RUNS/REPORT/CHECKLIST/review-record）状态一致性逐份核对。
- 未执行：`python main.py check / seq / neg / tower / multitask`、`pytest`、`ruff`、`format`、`compileall`、`quarto render`。

## 发现与结论

- 问题 1/11（多目标时长掩码）：正文与代码口径不一致 → 正文改为“点击与时长用全样本、转化按掩码”，与 `multitask.py`/`README`/图注一致。
- 问题 2（随机负采样）：正文与 GLOSSARY/任务书冲突 → 代码与正文统一为全库均匀随机抽。
- 问题 3（近似/精确对照无落点）：挑战补第 4 条。
- 问题 4（第 6 题无参考）：参考思路已补全。
- 问题 5/13（train 转化标签时点）：`data.py` 改按 `TRAIN_CUTOFF` 截断 train 标签、`time_window_check` 增 `train_label_future_count` 并写进测试。
- 问题 6（`time_window_check` 只认 train）：支持 `split` 与窗口区间，val 切分不再误报。
- 问题 7（严格过去测试与工程/边界测试缺失）：已用 `seq_event_times` 断言；补夹具声明、无网络导入、禁用术语测试。
- 问题 8/10（五份文档状态矛盾）：以 `RUNS.md` 初稿实跑为准，四份文档统一写“初稿已实跑、第 1 轮修改待调度方复跑”，更正 15→10 文件数，补齐 review record 的“我跑了什么/我查了什么/发现/结论/残余风险”。
- 问题 12（两个热门口径未区分）：正文、README、REPORT、排查表写明。
- 问题 14（假负例清洗措辞）：正文、GLOSSARY、README/REPORT 改为“对前几类负样本的过滤、非独立来源，`cleaned` 为三类清洗后合并”。
- 问题 15（核心词无定义）：正文补 Embedding/softmax/GRU/余弦相似度/辅助损失一句话定义，GLOSSARY 补条目。

## 残余风险与未验证项（待调度方复跑）

- 第 1–2 轮修改后：`python main.py check / seq / neg / tower / multitask`、`pytest`（预期主测试 16 passed、练习 5 skipped；第 2 轮新增 2 条负样本数断言仍在该测试内）、`ruff check .`、`ruff format --check .`、`compileall -q .`、`scripts/count_cjk.py`、`quarto render book/track-b`；
- 正文 CJK 计数为作者静态统计（目标 8,000、上限 8,300），以调度方 `preflight` 为准；
- 浏览器深浅图/Mermaid 目检、macOS/Linux/CI、干净环境重装 PyTorch CPU 依赖与 CPU 耗时实测；
- 未验证：真实深度推荐模型/ANN 引擎/业务效果（L3 地图）。
