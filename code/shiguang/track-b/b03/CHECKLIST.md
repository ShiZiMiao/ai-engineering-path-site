# B3 自检清单

> 合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
> 初稿由作者环境起草；2026-12-24 调度方本机实跑（结果见 `RUNS.md`）；第 1–4 轮修改后的代码、测试、字数与 `quarto render` 待调度方再次实跑（2026-12-24 调度方复核：正文约 8,265 字 ≤ 8,300；`tbl-b3-4-triage` 表头与分隔行已于第 3 轮拆分、第 4 轮补回段落与表头之间的空行，`quarto render` 待调度方确认 4 张表与 `@tbl-b3-4-triage` 正常解析）。

## 正文与图片

- [x] 正文 `book/track-b/03-recommender-system.qmd` 已创建：YAML `crossref`、H1 `# 推荐系统全链路`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§8、章末练习/验收/自检/用时/下一章问题与主流做法句
- [x] 概念预算固定 3 簇：C-B3-1 推荐全链路与分层指标、C-B3-2 经典 CTR 模型与特征交叉、C-B3-3 冷启动/探索利用与反馈回路；“真实一天”不计簇；L3 地图不计簇
- [x] 只建 2 对深浅 SVG：`fig-b3-1-recommend-chain-{light,dark}.svg`、`fig-b3-2-ctr-models-task-map-{light,dark}.svg`；正文写 `assets/images/b03/...` 并成对引用；反馈回路用 Mermaid；不加第 3 对、不做动画
- [x] 第 1 轮：图 `fig-b3-1-recommend-chain` 每段框内补离线阶段指标（召回命中率/覆盖率、粗排命中率/压缩比、AUC/LogLoss、覆盖/多样性/新曝光），图注/alt/desc 与实际内容一致；趋势改为“候选量在召回、粗排、一屏之间减少，精排不缩量；单条成本以精排最高”
- [x] 第 1 轮：图 `fig-b3-2-ctr-models-task-map` Wide & Deep 卡片改为“Deep 学高阶泛化”，与正文一致
- [x] 第 1 轮：正文补齐阶段命中率、覆盖率、候选压缩比、多样性定义；粗排“线上阶段指标”改为“粗排候选曝光后的 CTR（淘汰项不曝光，只能在离线回看）”；§7 目标与表行数、§8 目标与三类风险一致；正文去掉裸章号（B1/B2/B4/B5…）与内部节号（§1/§8/§2/§3），改用“上一章/下一章《标题》”与“下一节”
- [x] 第 1 轮：`GLOSSARY.md` 补 B3 术语（推荐系统、多路召回、粗排、精排、业务重排、CTR、CVR、特征交叉、FM、Wide & Deep、DeepFM、DCN、Thompson sampling、冷启动、曝光偏差、推荐位置偏差、反馈回路、阶段命中率、候选压缩比、推荐覆盖率、推荐多样性），并在术语边界注明与第 50 章位置偏差、第 54 章 Rerank、第 25 章覆盖率的区别
- [x] 正文 §1 只写通用推荐工作日场景，不写内部案例编号（`§6.x`/`§3.x`/`case-shiguang`）、不写行数/seed/读数；§1 结尾不写“公共源”或“公共核心”措辞
- [x] 不写“模型回归评测”，统一“模型能力回归评测”/“退化评测”；不混用测试集/评测集

## 代码与文档

- [x] `code/shiguang/track-b/b03/`：`data.py`（合成演示、`seed=5101`、泛化 ID）、`metrics.py`（阶段指标 + 公共评测包只读适配）、`models.py`（LR 与 FM，NumPy）、`pipeline.py`（四阶段链路 + 故障注入）、`bandit.py`（ε-greedy + Thompson sampling）、`main.py`、`practice.py`、`tests/`、README/RUNS/REPORT/CHECKLIST/review record
- [x] 第 1 轮：`pipeline.py` `_ranking` 改为 Recall@K/NDCG@K 分母含全部 val 点击项（未进 final 前 K 条的相关项补在 K 名之后，列表不足 K 条补 0 占位）；`MRR` 只看 final 返回列表；新增 `final_hit_users`；`stages` 新增 `fine_scored_total` 与 `coarse_compression_ratio`；`metrics.py` 新增 `compression_ratio`
- [x] 第 1 轮：`main.py check` 新增 `ranking_not_trivial`（Recall@K 在 (0,1) 且 final 有命中用户 < 被评估用户）与 `fault_recall_not_inflated`（`popularity_only` 下 Recall@K < 1）；`tests/test_b03.py` 新增 `test_ranking_counts_missed_relevant_items_in_denominator` 并加强链路/故障/CLI 断言（11 条）
- [x] 第 3 轮：`book/track-b/03-recommender-system.qmd` §7 `tbl-b3-4-triage` 表头行与分隔行拆为两行（第 2 轮误判已恢复，实际未拆分，本轮修正）；必做 1 改为“每段至少一个离线指标；给出整体线上指标（如最终曝光项 CTR），并说明召回/粗排为什么只能离线回看或借助专项实验”；图 `fig-b3-1-recommend-chain` 两版 `<desc>` 去掉图内不存在的 `NDCG@K`，与本 `CHECKLIST` 同步
- [x] 第 4 轮：`book/track-b/03-recommender-system.qmd` §7 在排查段（`症状与动作见 @tbl-b3-4-triage。`）与表头行之间补回空行（第 3 轮拆行时空行被吃掉），现 4 张表表头前均有空行、表头与分隔行均分行；§8 改为“生成式推荐/LLM 推荐的 L3 地图不含外部链接（上面的 NumPy/scikit-learn 是主线工具入口）；地图按本节四类位置在后续章节与项目里展开”；`review-record.md` 撤回第 3 轮“已由调度方实跑确认表 4 解析”的失实表述，改为待调度方实跑；`RUNS.md` / `CHECKLIST.md` 改为“第 1–4 轮修改后待实跑”
- [x] 第 3 轮：本 `CHECKLIST` 的图指标描述去掉 `NDCG@K`；`RUNS.md` 改为“第 1–4 轮修改后待实跑”，补记 2026-12-24 调度方复核读数（默认 `recall_at_k=0.1364`/`ndcg_at_k=0.1218`/`mrr≈0.1732`，`popularity_only` `stage_hit_rate.recall=0.474`/候选 `960`/`coverage=0.083`，`kill_new_items` `coverage=0.400`/`new_item_exposure=0`）与字数约 8,265；`review-record.md` 补第 3–4 轮修改记录并更正“表 4 已恢复解析”的失实表述为“待 `quarto render` 确认”
- [x] 第 2 轮：正文 §7 排查段与 `tbl-b3-4-triage` 之间补空行；必做 1 与必做 2 拆成独立列表项；`tbl-b3-4-triage`/@tbl 与 @fig 全部去掉 `@` 前的“图/表”前缀（与 YAML prefix 不叠加）；覆盖率定义限定“最终列表里”；精排行补 MRR；位置偏差改“历史日志里的点击”；DCN 写“Deep & Cross Network（深度交叉网络）”；DeepFM 记忆/泛化列改“泛化（低阶+高阶）”；Wide & Deep 列写“记忆（Wide）+泛化（Deep）”；`evaluate_ctr` 描述改为“训练并评估单个模型，`main.py models` 对 LR 与 FM 各调一次”；命令块补 `python main.py bandit` 与 `python -m ruff format --check .`；Thompson 句改为按 README 复跑对比；L3 点名 UCB/上下文 bandit/多目标排序；章首/用时不写依赖与内存说明（4–8 GB；无 GPU/Docker/联网；只读 L1 可不装依赖）；粗排/召回线上指标改为“线上只能观察最终曝光项的 CTR”；“上一章《评测体系》与《数据管道与标注》”改“前两章《数据管道与标注》《评测体系》”；交叉编码器补半句解释；`coverage`/`diversity` 改“前文‘从全量商品到一屏结果’一节”
- [x] 第 2 轮：`pipeline.py` MRR 改为未命中（或无 final 行）记 0、按全部 `evaluated_users` 平均；`_ranking` docstring 同步；`main.py check` 故障检查改为 `fault_popularity_lowers_stage_hit`（`popularity_only` 的 `stage_hit_rate.recall <` 默认值、两档故障 `new_item_exposure=0`、`kill_new_items` 阶段命中率不变）；测试 `test_ranking_counts_missed_relevant_items_in_denominator` 期望改为 MRR 0.25、全未命中 0.0；链路测试改为断言 `popularity_only` 阶段命中率/覆盖率下降、两档 `new_item_share=0.0`、`kill_new_items` 阶段命中率不变；正文 §5、必做 3、README、REPORT 判据统一为阶段命中率/候选总数/覆盖率/`new_item_exposure`，写明 `new_item_share` 归零不能区分两类故障、Recall@K/NDCG@K 只作辅助会波动
- [x] 第 2 轮：`fig-b3-1-recommend-chain` 两版指标行字号由 8.5 提到 10px 并缩短为关键词（命中率/覆盖率、命中率/压缩比、AUC/LogLoss、覆盖/多样/新曝光）；`REPORT.md` 写明 `is_new` 用于粗排规则打分与故障注入
- [x] `models.py` 必做只实现 LR 与 FM，未实现 Wide & Deep/DeepFM/DCN；未引入 PyTorch；正文 L1 讲三者结构与取舍，不进 L2 验收
- [x] 通用 Recall@K/NDCG@K/MRR/ROC-AUC 只读复用 `code/shiguang/common/evaluation/`，未复制或改写公共包
- [x] 合成数据与文档统一标“合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；不用已登记教学集 ID 前缀（`BU/BI/LE/KB/RQ` 等）；不沿用 §6.34 字段组合与 seed；不新增数据登记条目
- [x] 第 1 轮：README §5 / CHECKLIST / review-record 与 RUNS 口径对齐：RUNS 记调度方实跑，本次修改后需再次实跑，不再写“作者环境无法执行、待调度方复跑”与“已通过”互相矛盾的话
- [x] 未展开下一章特征平台/实时特征、后续推荐模型进阶/向量召回/负样本采样、搜索/LTR、广告与校准/竞价、风控、A/B 实验设计；练习不要求实现这些
- [x] 未改主 `book/_quarto.yml`、未发布、未写 `published.txt`；未改其他章、其他册、`book/common/`、`docs/`、`pipeline/`

## 待调度方实跑（第 1–4 轮修改后）

- [ ] `python main.py check` / `chain --model lr` / `chain --model fm` / `chain --model lr --fault popularity_only` / `chain --model lr --fault kill_new_items` / `models` / `bandit`
- [ ] `python -m pytest -q`（预期 11 passed、5 skipped）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/03-recommender-system.qmd`（第 2 轮后实测约 8,265，≤ 8,300；第 3–4 轮后需复测）
- [ ] `quarto render book/track-b`（本章加入 `_quarto.yml` 后本地预览）与深浅图/Mermaid 目检；确认正文 4 张表、`tbl-b3-4-triage` 8 行表与 `@tbl-b3-4-triage` 正常解析、必做 1–6 编号完整、图内 10px 指标行不溢出
