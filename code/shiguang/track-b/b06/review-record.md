# B6 review record

> 状态：第 5 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-b`（见 `RUNS.md`）。

- 日期：2026-12-24
- 范围：`book/track-b/06-search-algorithm.qmd`；`book/track-b/assets/images/b06/fig-b6-1-search-pipeline-{light,dark}.svg`、`fig-b6-2-ltr-click-log-{light,dark}.svg`；`book/track-b/_quarto.yml`（仅本地预览加入本章）；`code/shiguang/track-b/b06/`（`data.py`、`query.py`、`inverted_index.py`、`bm25.py`、`ltr.py`、`metrics.py`、`main.py`、`practice.py`、`tests/`、`README.md`、`REPORT.md`、`RUNS.md`、`CHECKLIST.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`）；`GLOSSARY.md`（补 B6 术语与边界说明）
- 依赖：Python 3.12；NumPy（`numpy==2.5.5`，与 b01/b03–b05 对齐）；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only；无 GPU、无 API key、无 Docker；不引入 PyTorch、Elasticsearch/OpenSearch、ANN 引擎/向量库或外部服务
- 数据边界：`data.py` 运行时生成合成查询-文档-点击日志夹具，不是数据集；不用于正文读数、不进入案例圣经；不新增数据事实/字段/ID/schema/seed/gold；不改任何已登记教学数据
- AI 生成说明：正文、图与代码由 AI 代理起草；未验证项如实列在下方

## 意图

交付方向 B 第 6 章 B6《搜索算法》的最小可运行教学章：搜索两阶段链路与查询理解、倒排索引与 BM25、Learning to Rank 三类范式与 LambdaMART、点击日志与标签构造、NDCG@K/MRR 评估，以及构造示例与测试。

## 辅助编辑裁决落实（八条）

1. B7 定为《广告算法》：任务书、章末“下一章问题”、跨章引用全部指向《广告算法》（pCTR/pCVR 校准、eCPM、竞价与预算/流量分配）；正文不出现 CV/NLP，不改章节数量与顺序。
2. 内容边界以定稿 §3.4 第 6 条为骨架：倒排索引、BM25、Learning to Rank（Pointwise/Pairwise/Listwise）、LambdaMART 列入主线与验收；训练-服务一致回链《特征平台与实时特征》、冷启动回链推荐章节、通用评测回链基础册第 29 章，只作接口点名、不进验收；点击日志/标签构造与 NDCG/MRR 留在 LTR 节。
3. 混合检索只回链：BM25 公式、RRF、ANN/IVF 账本与重排器实现标“基础册第 54 章已建立”，§3 只讲位置与取舍；代码只做倒排索引 + BM25 + LTR 最小对照。
4. 3 个概念簇固定为查询理解、倒排索引与 BM25、Learning to Rank 与 LambdaMART；不另立第 4 簇。
5. 硬前置写 B1–B5 与基础册第 29/31/54 章；第 32/53 章列为建议回读/回链。
6. Elasticsearch/OpenSearch 只作工具层与 L3 地图：类别名、官方链接、写作时主流做法；不写版本、价格、榜单、产品结论或操作教程；L1/L2 纯 Python/NumPy、离线。
7. LTR 用固定 seed 的合成查询-文档-点击日志夹具，统一标“合成夹具，不是数据集；不用于业务读数/不进入案例圣经”；§1 只沿用拾光集市既有设定。
8. 图片按 track-b 口径放 `book/track-b/assets/images/b06/`，正文写 `assets/images/b06/...`，深浅成对用 `{.only-light}`/`{.only-dark}` 各引一次；不加第 3 对，不做动画。

## 改动摘要

- 新增 B6 正文：H1 `# 搜索算法`、轻量章首与折叠读法、§1 真实一天、§2–§7 覆盖搜索链路与查询理解、倒排索引与 BM25、Learning to Rank 与 LambdaMART、最小合成对照、排查、L3 地图；章末练习/验收/自检/用时/下一章问题；
- 新增 2 对深浅 SVG：`fig-b6-1-search-pipeline`、`fig-b6-2-ltr-click-log`；LambdaMART 迭代流程用 Mermaid 放 §4；
- 新增 `b06` 代码：合成查询-文档-点击夹具、规则版查询理解、倒排索引与 BM25、LTR 特征/点击标签/Pointwise/Pairwise/Listwise/LambdaMART、指标薄封装、CLI、练习 TODO、测试与文档；
- 公共指标沿用 b03–b05 的只读别名加载（`common_eval_metrics`）复用 `ranking_metrics`；不改 `code/shiguang/common/evaluation/`。

## 第 1 轮修改（2026-12-24）

- 正文：把“上一章《特征平台与实时特征》/回链上一章”统一改为《特征平台与实时特征》；NDCG 改写为分级增益 `2^rel - 1` 口径并说明与第 54 章二值公式不同；MRR 改为只受第一个相关结果名次影响；点击标签明确只取 `clicked`、未做位置去偏；合成曝光/点击不读取相关性标签；查询划分写明 `query_id` 不交但同主题/近重复、不能当泛化结论；查询理解五类中写明意图识别不实现、不进验收；倒排小例数字标为示意。
- 代码：`data.py` 的曝光/点击改由 `_weak_match`（查询字面二元组重合）+ `quality` + 噪声生成，不再读取 `relevance`；`tests/test_b06.py` 增 `test_click_log_generation_does_not_read_relevance` 与 `test_bm25_idf_consistent_with_practice_todo`；`tests/test_practice.py` 的 `test_bm25_idf` 断言改为 `log(22)`。
- 文档：README/REPORT/CHECKLIST/review-record 同步口径（查询划分、点击标签、NDCG 增益、意图边界）。

## 第 2 轮修改（2026-12-24）

- 正文与 SVG：`fig-b6-1`/`fig-b6-2` 深浅版脚注改为回链《特征平台与实时特征》、“query_id 不交；同主题/近重复”“口径：回链基础册第 54 章与《评测体系》”；§4 MRR 限定“第 2–3 名无其他相关结果”；`@fig-b6-2` 提前到 `@fig-b6-3` 之前并给 Mermaid 补 `fig-alt`；§3 表“LTR 见 §4”、postings 用文档下标；§4/§5/必做 5/README/REPORT 写明合成点击正样本极少、点击与相关性口径不同（生成时不读取相关性标签但仍可能相关），LTR 低于 BM25 属预期；只读路径与 L1 验收口径；参考思路“基础册第 54 章”；相关性口径改为同主题成色（去掉跨主题相关配件）。
- 代码：`data.py` 去掉 `RELEVANT_TOPIC`（跨主题 1 分），相关性只按同主题 1/2、其他 0；`ltr.py` `title_hits`/`desc_hits` 统一用 `expanded_tokens`；`main.py` `click_log_examines_decay` 增加前 3 位/后 3 位 `examined` 比例比较；`tests/test_b06.py` 测试改名 `test_bm25_idf_formula`。
- 文档：`RUNS.md` 回填当前代码实测结果；README/REPORT/CHECKLIST/review-record 同步运行状态与 LTR 预期现象说明；CI/发布/索引条目待上线阶段接线（P2 未接线）。

## 第 3 轮修改（2026-12-24）

- 正文：恢复选做 3（practice TODO，标自选/不计入 L3 验收）与选做 4（L3 地图）、挑战 2–3；§练习开头“见选做 3”指向存在的选做；L3 验收引用选做 4 与挑战 1–3，并注明选做 1–2 标 L2、选做 3 为自选均不计入；§4/§5/必做 5/参考思路/图 2 fig-alt 把“点击与评估标签独立”改为“生成时不读取相关性标签，但点击与相关性口径不同、仍可能相关，不能当作干净相关性标签或独立标签”。
- 代码：`data.py` 的 `_weak_match` docstring 同步口径；`tests/test_b06.py` 测试改名 `test_click_log_generation_does_not_read_relevance`（不再声称统计独立）。
- 文档：`README.md` 补 5 个 TODO 函数名与 `tests/test_practice.py` 对应测试表，并回填当前代码实测读数；`RUNS.md`/`REPORT.md`/`CHECKLIST.md`/`review-record.md` 回填当前代码读数（BM25 0.9971、Pointwise 0.0504、Pairwise 0.0651、Listwise 0.0834、LambdaMART 0.1580，rank 0.9983→0.9971），删除旧的“待复跑”占位，旧第 1 轮读数标注为已替代；`CHECKLIST.md` 同步 L3 验收引用。
- 接线：`.github/workflows/track-b.yml` 加 b06 lint/compile/test 行；`book/track-b/_quarto-publish.yml` 与 `book/track-b/index.qmd` 加 b06（与本地 `book/track-b/_quarto.yml` 一致）；渲染验证待调度方实跑。

## 已验证 / 未验证

已验证：

- 当前代码（第 2 轮修改后）调度方实测：`main.py check` 通过、`pytest` 16 passed / 5 skipped、`ruff`/`format`/`compileall` 通过；`ltr` 读数 BM25=0.9971、Pointwise=0.0504、Pairwise=0.0651、Listwise=0.0834、LambdaMART=0.1580；`rank` 0.9983→0.9971（见 `RUNS.md`）。
- 静态检查：正文结构、图表引用与图片路径符合 track-b 体例；无裸方向名/章号、内部案例编号、禁用术语；`b06` 文件结构、依赖清单与 b01–b05 口径一致。

未验证（第 3 轮修改后待调度方复跑/实跑）：

- `python main.py check / understanding / index / rank / ltr`（算法未变，预期读数一致）
- `python -m pytest -q`、`python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- `scripts/count_cjk.py book/track-b/06-search-algorithm.qmd` 精确字数
- `quarto render book/track-b` 与浏览器深浅图/Mermaid 目检
- macOS/Linux 与远端 CI（`track-b.yml` 已加 b06 行、`_quarto-publish.yml` 与 `index.qmd` 已加 b06，未实跑渲染前标“未验证”）
- 上述均已在 `RUNS.md`/`CHECKLIST.md` 标“待实跑/未验证”。

## 残余风险

- LambdaMART 为简化教学实现，梯度与树拟合只用于演示排序流程，不代表生产 LTR 库的效果与性能；
- 合成夹具是小规模模板数据，读数只作本机演示，不构成搜索效果或平台结论。
