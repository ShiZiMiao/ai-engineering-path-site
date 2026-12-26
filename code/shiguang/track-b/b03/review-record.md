# B3 review record

> 状态：第 6 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-b`（见 `RUNS.md`）。

- 日期：2026-12-24（第 1 轮修改同日）
- 范围：`book/track-b/03-recommender-system.qmd`；`book/track-b/assets/images/b03/fig-b3-1-recommend-chain-{light,dark}.svg`、`fig-b3-2-ctr-models-task-map-{light,dark}.svg`；`book/track-b/_quarto.yml`（仅本地预览加入本章）；`code/shiguang/track-b/b03/`（`data.py`、`metrics.py`、`models.py`、`pipeline.py`、`bandit.py`、`main.py`、`practice.py`、`tests/`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`GLOSSARY.md`（补 B3 术语与边界说明）
- 依赖：Python 3.12；NumPy（`numpy==2.5.5`，与 b01 对齐）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 PyTorch
- 数据边界：`data.py` 运行时生成合成演示/测试夹具，不是数据集；不用于正文读数、不进入案例圣经；不新增数据事实/字段/ID/schema/seed/gold；不改任何已登记教学数据
- AI 生成说明：正文、图与代码由 AI 代理起草；未验证项如实列在下方

## 意图

交付方向 B 第 3 章 B3《推荐系统全链路》的最小可运行教学章：四阶段推荐链路、阶段指标与离线/线上差异、经典 CTR 模型按业务任务组织、LR/FM NumPy 对照、冷启动与探索利用，以及构造示例评估与测试。

## 改动摘要（初稿）

- 新增 B3 正文：H1 `# 推荐系统全链路`、轻量章首与折叠读法、§1 真实一天、§2–§7 覆盖四阶段链路/指标/CTR 模型/最小合成对照/冷启动与探索利用/排查、§8 L3 生成式推荐地图、章末练习/验收/自检/用时/下一章问题；
- 新增 2 对深浅 SVG；
- 新增 `b03` 代码：合成数据生成、阶段指标（复用公共评测包）、LR 与 FM NumPy 最小实现、四阶段链路与三档故障注入、ε-greedy 与 Thompson sampling、CLI、练习 TODO、测试与文档。

## 调度方复跑补记（2026-12-24，Windows `.venv` Python 3.12，CPU-only，离线）

- `python main.py check` / `chain`（lr、fm、popularity_only、kill_new_items）/ `models` / `bandit`：退出码 0；
- `python -m pytest -q`：10 passed、5 skipped；`ruff check .`、`ruff format --check .`、`compileall -q .` 通过；
- 发现并修复：`pipeline.py` `train_rows` 漏 `clicked` 标签导致 `models.fit` KeyError；修复后 `check` 与 `pytest` 通过；
- 复核发现（第 1 轮修改处理）：`_ranking` 只把 final 前 5 条传入公共评测包，未进 final 的相关项被从 Recall@K/NDCG@K 分母里删掉，导致默认链路 `recall_at_k=1.0`、`popularity_only` 仍为 1.0 甚至 `ndcg_at_k` 升高。已改为分母含该用户全部 val 点击项（未进 final 的条目补在 K 名之后，列表不足 K 条补 0 占位），MRR 仍只看 final 返回列表；新增 `final_hit_users`；`check` 新增 `ranking_not_trivial`、`fault_recall_not_inflated`；测试新增 `test_ranking_counts_missed_relevant_items_in_denominator` 并加强链路/故障/CLI 断言（共 11 条）。

## 第 4 轮修改（2026-12-24，对应主编审核与试读）

- `book/track-b/03-recommender-system.qmd` §7：`tbl-b3-4-triage` 前段（:199）与表头（:200）之间缺空行（第 3 轮拆表头/分隔行时把空行吃掉）；本轮在段落与 `| 症状 | 首查 | 对应检查 | 修法 |` 之间补回空行。现 4 张表（`tbl-b3-1-stages`、`tbl-b3-2-metrics`、`tbl-b3-3-ctr`、`tbl-b3-4-triage`）表头前均有空行，表头与 `|---|` 分隔行均分行；`quarto render book/track-b` 待调度方实跑确认 4 张表、8 行表 4 与 `@tbl-b3-4-triage` 正常解析。
- `book/track-b/03-recommender-system.qmd` §8 L3：上一轮写的“本节不含外部链接”与同段 NumPy/scikit-learn 链接自相矛盾，改为“生成式推荐/LLM 推荐的 L3 地图不含外部链接（上面的 NumPy/scikit-learn 是主线工具入口）；地图按本节四类位置在后续章节与项目里展开”。
- 本条修正上一轮记录失实：第 3 轮写的“`quarto render book/track-b` 由调度方实跑确认 8 行表 4 与 `@tbl-b3-4-triage` 正常解析”撤回，改为“待调度方实跑确认”。

## 第 3 轮修改（2026-12-24，对应主编审核与试读）

- `book/track-b/03-recommender-system.qmd` §7：`tbl-b3-4-triage` 的表头行与分隔行原写作同一行 `| 症状 | 首查 | 对应检查 | 修法 ||---|---|---|---|`（第 2 轮补空行时未拆行，且本记录误记为“已恢复解析”）；本轮拆为 `| 症状 | 首查 | 对应检查 | 修法 |` 与 `|---|---|---|---|` 两行，与其余三张表格式一致。`quarto render book/track-b` 待调度方实跑确认 8 行表 4 与 `@tbl-b3-4-triage` 正常解析（第 3 轮拆行后段落与表头之间仍缺空行，第 4 轮已补）。
- `book/track-b/03-recommender-system.qmd` 必做 1：要求改为“每段至少一个离线指标；给出整体线上指标（如最终曝光项 CTR），并说明召回/粗排为什么只能离线回看或借助专项实验”，与 `tbl-b3-2-metrics` 的召回/粗排线上列一致。
- `book/track-b/03-recommender-system.qmd` §8 L3：地图入口说明改为“生成式推荐/LLM 推荐的 L3 地图不含外部链接（上面的 NumPy/scikit-learn 是主线工具入口）；地图按本节四类位置在后续章节与项目里展开”（第 4 轮修正上一轮与同段链接自相矛盾的说法）。
- 图片 `fig-b3-1-recommend-chain-{light,dark}.svg`：`<desc>` 去掉图内不存在的 `NDCG@K`，与精排框内“指标：AUC/LogLoss”一致；`CHECKLIST.md` 同步。
- `RUNS.md` / `CHECKLIST.md`：改为“第 1–4 轮修改后待实跑”，补记 2026-12-24 调度方复核读数与字数约 8,265（≤ 8,300）；本记录与 CHECKLIST 更正值错误：第 2 轮“补空行”与第 3 轮“拆表头/分隔行”分两次改，且第 3 轮拆行时空行被吃掉；第 4 轮补回空行后表 4 解析仍待调度方 `quarto render` 实测确认。

## 第 2 轮修改（2026-12-24，对应主编审核与试读）

- `book/track-b/03-recommender-system.qmd` §7：排查段与 `tbl-b3-4-triage` 之间补空行（**注：仅补空行，表头与分隔行仍同行导致表 4 未解析，第 3 轮已拆行修正**）；必做 1 与必做 2 拆成两个独立列表项，必做 1–6 编号恢复完整。
- `book/track-b/03-recommender-system.qmd` §5、必做 3：故障判据由“Recall@K/NDCG@K 下降 / `new_item_share` 归零”改为 `stage_hit_rate.recall`（及 recall→final 落差）、`stages.recall_candidates_total`、`coverage`、`new_item_exposure`；写明两档故障的 `new_item_share` 都会归零、不能单独作判据，Recall@K/NDCG@K 在 final top-5 上样本小可能小幅波动甚至反升、只作辅助。
- `book/track-b/03-recommender-system.qmd` 其他：`coverage`/`diversity` 改为“按前文‘从全量商品到一屏结果’一节给出的指标定义”；章首与读法改“前两章《数据管道与标注》《评测体系》”；fig/table 交叉引用统一去掉 `@` 前的“图/表”前缀（与 YAML prefix 不叠加）；覆盖率定义限定“最终列表里”；表 `tbl-b3-2-metrics` 精排行补 MRR、召回/粗排线上列改为“线上只能观察最终曝光项的 CTR，未进最终列表的候选不曝光”；“脚本日志”改“历史日志”；DCN 写“Deep & Cross Network（深度交叉网络）”；DeepFM 记忆/泛化列改“泛化（低阶+高阶）”、Wide & Deep 列写“记忆（Wide）+泛化（Deep）”；`evaluate_ctr` 描述改为“训练并评估单个模型，`main.py models` 对 LR 与 FM 各调一次”；命令块补 `python main.py bandit` 与 `python -m ruff format --check .` 并注明完整命令见 README §4；Thompson 句改为“按 README 复跑对比 `cold_arm_impression_share` 与 `cumulative_regret`（读数以本机复跑为准，见 RUNS）”；L3 点名 UCB、上下文 bandit 与多目标排序；用时补 4–8 GB 内存、无 GPU/Docker/联网、只读 L1 可不装依赖；交叉编码器补半句解释。
- `code/shiguang/track-b/b03/pipeline.py`：MRR 改为未命中（或无 final 行）记 0、按全部 `evaluated_users` 平均（用 `per_query` 聚合），docstring 同步。
- `code/shiguang/track-b/b03/main.py`：`check` 的故障检查由 `fault_recall_not_inflated` 改为 `fault_popularity_lowers_stage_hit`（`popularity_only` 的 `stage_hit_rate.recall` 低于默认值、两档故障 `new_item_exposure==0`、`kill_new_items` 阶段命中率不变）。
- `code/shiguang/track-b/b03/tests/test_b03.py`：`test_ranking_counts_missed_relevant_items_in_denominator` 期望改为 MRR 0.25 / 全未命中 0.0；链路测试改为断言 `popularity_only` 阶段命中率与覆盖率下降、两档 `new_item_share==0.0`、`kill_new_items` 阶段命中率不变、`mrr` 在 [0,1]；CLI 测试断言新检查键。
- 图片：`fig-b3-1-recommend-chain-{light,dark}.svg` 指标行字号 8.5→10px 并缩短为关键词（命中率/覆盖率、命中率/压缩比、AUC/LogLoss、覆盖/多样/新曝光）；`fig-b3-2-ctr-models-task-map` 不变。
- `README.md` / `REPORT.md` / `RUNS.md` / `CHECKLIST.md`：MRR 口径、故障预期（不再写 Recall@K/NDCG@K 下降）、`is_new` 用途、`check` 新键、命令与未验证状态同步。

## 第 1 轮修改（2026-12-24，对应主编审核与试读）

- `code/shiguang/track-b/b03/pipeline.py`：`_ranking` 修正 Recall@K/NDCG@K 口径（全部 val 点击项进分母，补 0 占位保证未返回项不进 top-K）；新增 `final_hit_users`；`stages` 新增 `fine_scored_total`、`coarse_compression_ratio`；传入 `compression_ratio`。
- `code/shiguang/track-b/b03/metrics.py`：新增 `compression_ratio`（召回候选总数 ÷ 粗排输出候选总数）并导出。
- `code/shiguang/track-b/b03/main.py`：`check` 增加 `ranking_not_trivial` 与 `fault_recall_not_inflated` 两项语义检查，替代单纯的 `chain_ok is not None`。
- `code/shiguang/track-b/b03/tests/test_b03.py`：新增口径单测；链路/故障/CLI 断言加强（Recall@K 在 (0,1)、`popularity_only` 下 Recall@K/NDCG@K < 1、`fine_scored_total == coarse_candidates_total`、`compression_ratio >= 1`）。
- `book/track-b/03-recommender-system.qmd`：补阶段命中率/覆盖率/候选压缩比/多样性定义与代码输出字段口径；趋势改为“召回→粗排→一屏逐段减少、精排不缩量、单条成本以精排最高”；粗排线上指标改为“粗排候选曝光后的 CTR（淘汰项不曝光，只能在离线回看）”；§7 目标与表行数、§8 目标与三类风险一致；§5 说明 Recall@K/NDCG@K 分母口径与 `final_hit_users`；§6 补本机实跑对比（Thompson 冷启动臂曝光占比更高但 regret 更高，读数见 `out/bandit.json`）；去掉正文裸章号（B1/B2/B4/B5…）与内部节号（§1/§8/§2/§3），改用“上一章/下一章《标题》”与“下一节”。
- 图片：`fig-b3-1-recommend-chain-{light,dark}.svg` 每段框内补离线阶段指标与“精排不缩量/重排是规则”说明，`desc`、图注、alt 与实际内容一致；`fig-b3-2-ctr-models-task-map-{light,dark}.svg` Wide & Deep 改为“Deep 学高阶泛化”。
- `GLOSSARY.md`：补 B3 术语与“位置偏差/重排/覆盖率”同名不同义的边界说明。
- `README.md` / `CHECKLIST.md` / `review-record.md`：与 `RUNS.md` 的调度方实跑记录对齐，写明“初稿已复跑、第 1 轮修改后待再次实跑”，不再互相矛盾。

## 我跑了什么 / 我查了什么

| 项 | 状态 | 说明 |
|---|---|---|
| 第 1–4 轮修改后的 `python main.py check/chain/models/bandit`、`pytest`、`ruff`、`format`、`compileall` | 待调度方实跑 | 本轮作者环境不能执行命令；2026-12-24 调度方复核读数（默认 `recall_at_k=0.1364`、`ndcg_at_k=0.1218`、`mrr≈0.1732`、`evaluated_users=76`、`final_hit_users=24`；`popularity_only` `stage_hit_rate.recall=0.474`、候选 `960`、`coverage=0.083`、`recall_at_k=0.1345`、`ndcg_at_k=0.1249`；`kill_new_items` `recall_at_k=0.1625`、`ndcg_at_k=0.1412`、`coverage=0.400`、`new_item_exposure=0`）已写入 RUNS，最终以调度方复跑为准 |
| 静态核对：口径逻辑与补 0 占位、MRR 记 0 | 已查（静态） | `_ranking` 对每个有点击用户写 rank 1..max(len(final),K)，final 之后补 0，missed 相关项写在 K+1 之后；MRR 用 `per_query` 在全部 `evaluated_users` 上按 `mrr or 0.0` 求均值；`test_ranking_counts_missed_relevant_items_in_denominator` 手算期望 Recall 0.25 / MRR 0.25、全未命中 MRR 0.0 |
| 静态核对：正文与图片一致 | 已查（静态） | 图内每段有关键词指标且字号 10px；图 `<desc>` 已去掉 `NDCG@K`；图注/alt/desc 无“单条成本逐段升高”失实表述；`Wide & Deep` 三处（图、正文、参考思路）均为“高阶泛化” |
| 静态核对：无裸章号/内部节号；引用与表格格式统一 | 已查（静态） | 正文无 B1/B2/B4/B5…（概念簇短号 C-B3-* 保留）；无 §1/§8/§2/§3；`@fig-`/`@tbl-` 前无“图/表”前缀；4 张表（`tbl-b3-1-stages`、`tbl-b3-2-metrics`、`tbl-b3-3-ctr`、`tbl-b3-4-triage`）表头前均有空行、表头与 `|---|` 分隔行均分行（第 4 轮补回 `tbl-b3-4-triage` 前空行）；必做 1–6 为独立列表项；必做 1 与表 `tbl-b3-2-metrics` 线上口径一致；L3 明确“L3 地图不含外部链接（NumPy/scikit-learn 是主线工具入口）” |
| 静态核对：术语进 GLOSSARY | 已查（静态） | 新增 21 条 B3 术语，边界说明登记位置偏差、重排、覆盖率、特征交叉的区别 |
| 未验证项 | 未验证 | 第 1–4 轮修改后的 `pytest`/`ruff`/`compileall`/`count_cjk.py`（第 2 轮后调度方实测约 8,265 ≤ 8,300，第 3–4 轮后需复测）、`quarto render book/track-b`（含 4 张表、8 行表 4 与 `@tbl-b3-4-triage` 解析、必做 1–6 编号、图内 10px 指标行目检）、macOS/Linux、CI |

## 发现与结论

- 发现：初稿 `_ranking` 把未返回的相关项从分母删掉，导致 Recall@K 恒为 1、故障对照失真；图/图注/alt 失实；粗排线上指标口径错误；术语未定义、未进 GLOSSARY；RUNS 与其余记录矛盾。
- 结论：上述问题已按主编审核逐条修改；核心口径在代码、测试、`check`、正文、README 五处对齐。工程门与字数以调度方复跑为准。

## 残余风险

- 第 1–4 轮修改未经完整实跑，需调度方复跑确认：`test_ranking_counts_missed_relevant_items_in_denominator` 手算期望（Recall@5=0.25、MRR=0.25、全未命中 0.0）、`popularity_only` 下 `stage_hit_rate.recall` 下降且 `new_item_share==0.0`、两档故障下 `kill_new_items.stage_hit_rate.recall == normal.stage_hit_rate.recall`；
- `quarto render book/track-b` 待调度方实跑确认 4 张表、`tbl-b3-4-triage` 8 行表与 `@tbl-b3-4-triage` 正常解析（第 4 轮补回 :199 与 :200 之间的空行后首次可验证）；
- 改口径后默认链路与故障链路的 Recall@K/NDCG@K/MRR 读数都会变化，`RUNS.md` 的旧读数需调度方复跑后更新；
- 第 2 轮后调度方实测正文约 8,265 字（≤ 8,300）；第 3–4 轮改动后需用 `count_cjk.py` 复测；
- `fig-b3-1-recommend-chain` 每段指标行已提到 10px 并缩短为关键词，仍需浏览器目检深浅两张图不溢出；
- 必做 2 与必做 1 之间的空行依赖 Pandoc 列表规则：空行后接 `2.` 仍应是同一有序列表；需 `quarto render` 确认必做 1–6 编号连续。
