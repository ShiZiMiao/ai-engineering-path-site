# B6 构造示例评估与风险说明

> 本文件是构造示例评估与风险说明（REPORT），对应 `book/track-b/06-search-algorithm.qmd` 的 `b06` 合成夹具。
> **合成夹具，不是数据集；不用于业务读数、不进入案例圣经。**
> 调度方实测当前代码（第 2 轮修改后）：`main.py check` 通过，`pytest` 16 passed / 5 skipped，`ruff`/`format`/`compileall` 通过；`ltr` 读数 BM25=0.9971、Pointwise=0.0504、Pairwise=0.0651、Listwise=0.0834、LambdaMART=0.1580；`rank` 0.9983→0.9971。第 3 轮仅改正文练习/编号与文档措辞，算法未变；复跑项见 `RUNS.md`。

## 1. 数据生成口径

- 生成器：`data.py` 的 `generate(seed=6101)`；运行时生成、不落盘；同一 seed 两次生成完全一致。
- 规模（区间）：40 篇文档（10 个主题 × 4 篇）、30 条查询（20 train / 10 eval）、分级相关性标签（0/1/2）、每条查询前 10 个位置的曝光-点击日志（约 300 条）；数量以代码为准。
- 查询划分：`MQ001`–`MQ020` 为 `train`，`MQ021`–`MQ030` 为 `eval`；按 `query_id` 不交，但 train/eval 共用同一批主题且存在近重复查询（如 `MQ007` 与 `MQ028`），不能当作查询泛化评估。
- 相关性标签：2 = 同主题且成色匹配；1 = 同主题但成色不匹配；0 = 其他主题；只用于评估，不进入特征与训练标签。
- 点击日志：曝光与点击只由查询字面弱匹配（字符二元组重合）、文档 `quality` 与随机噪声生成，**生成时不读取相关性标签，但点击与相关性口径不同、仍可能相关**；位置越靠前越容易被看到（`EXAMINE_DECAY=0.85`），点击概率含 `CLICK_BASE=0.03`、质量与弱匹配加分，存在曝光未点击与位置偏差；当前代码 seed=6101 时 train 20 条查询的 200 条曝光中只有 6 个 `clicked=1`。
- 训练标签：LTR 训练标签只取点击日志的 `clicked`（0/1）；`position`/`examined` 只保留在日志里供观察与选做，未做位置加权去偏。
- ID：`MD001…`、`MQ001…`、`ME000001…` 泛化顺序编号，不使用已登记教学集 ID 前缀。
- 不新增数据事实/字段/ID/schema/seed/gold；不改本目录外任何已登记教学数据或 `docs/case-shiguang.md`。

## 2. 查询理解与召回口径

- 查询理解（`query.py`）：归一化（NFKC、小写、压空白）、分词/切词（英文数字串 + 中文二元组）、拼写纠错（`TYPO_REPLACEMENTS`：机戒→机械、苹国→苹果、冲电器→充电器）、同义词/别名扩展（`SYNONYM_EXPANSIONS`：iphone/ipad→苹果、青轴/打字→机械键盘/键盘）；扩展只追加新 token，不删除原 token；**不含意图识别与改写**（只在正文点名）。
- 指标口径：NDCG@K 经公共包 `ranking_metrics` 计算，分级相关性（0/1/2）用增益 `2^rel - 1`、按 `log2(i+1)` 折损并除以 IDCG@K；基础册第 54 章二值口径用 `rel_i/log2(i+1)`，两套口径不可混用。
- 倒排索引（`inverted_index.py`）：词项→postings（文档下标→词频，可映射 `doc_id`），与 `query.tokenize` 共用同一 tokenizer；不含位置列。
- BM25（`bm25.py`）：`k1=1.5`、`b=0.75`；IDF 用 `log((N - df + 0.5)/(df + 0.5) + 1)`；公式与参数口径回链基础册第 54 章，不在正文重推。
- 特征口径（`ltr.py`）：`title_hits`/`desc_hits` 与 `term_matches`/`bm25` 统一使用 `understand(raw)["expanded_tokens"]`（纠错+扩展后 token 集），不再使用原始 `tokenize(raw)`。
- 组件位置：稠密/语义召回、混合检索（RRF）、两阶段重排回链基础册第 54 章，本章不实现、不重跑。

## 3. 构造示例检查项与限制

| 检查项 | 命令 | 预期/待复跑回填 | 说明 |
|---|---|---|---|
| 合成夹具可复现与 ID 前缀 | `python main.py check` | `reproducible=true`、`id_prefix_ok=true` | 同一 seed 两次生成一致；`MD/MQ/ME` 前缀 |
| 查询划分 `query_id` 不交 | `python main.py check` | `query_split_disjoint=true` | train 20 / eval 10 编号不交；但同主题、存在近重复查询，不能当泛化评估 |
| 曝光/点击生成不读取相关性标签 | `pytest` | `test_click_log_generation_does_not_read_relevance` 通过 | 曝光与点击只由查询字面弱匹配、quality 与噪声生成；点击与相关性口径不同、仍可能相关 |
| 规则版查询理解（不含意图） | `python main.py understanding` | 示例查询含归一化、纠错、扩展记录 | 规则只来自声明的小词典；意图识别只在正文点名 |
| 倒排索引与 BM25 | `python main.py index` | postings 一致、top-K 非空 | 小语料教学实现，不是生产检索引擎 |
| 查询理解前后 BM25 排序 | `python main.py rank` | 当前代码实测（seed=6101，K=10）：NDCG@10 0.9983 → 0.9971 | 只作本机演示，不构成搜索效果结论 |
| LTR 对照 | `python main.py ltr` | 当前代码实测（seed=6101，K=10）：BM25=0.9971、Pointwise=0.0504、Pairwise=0.0651、Listwise=0.0834、LambdaMART=0.1580 | 训练用 train 查询点击日志；评估用 eval 查询分级相关性；正样本极少时四种 LTR 低于 BM25 属预期，只用于跑通流程 |
| 特征无标签泄漏 | `pytest` | `test_features_have_no_label_leakage` 通过 | 特征只用文档/查询/BM25 分 |
| 工程门 | `pytest`、`ruff check .`、`ruff format --check .`、`compileall -q .` | 当前代码实测：16 passed / 5 skipped，ruff/format/compileall 通过 | 第 3 轮修改后复跑项见 `RUNS.md` |

## 4. 限制与不适用项

- 合成夹具是小规模、按主题模板构造的测试夹具，不是平台真实查询/商品/点击日志；不用于推断线上效果、延迟、吞吐、成本或选型结论。
- 查询理解为规则版，只覆盖少数错别字与同义词；模型版查询理解只在正文点名，不实现、不调用外部模型。
- 倒排索引与 BM25 为教学最小实现；不实现生产级索引持久化、并发、增量更新、分词器插件或集群。
- LTR 为 NumPy 教学最小实现：Pointwise 为逻辑回归，Pairwise 为成对逻辑损失（RankNet 风格），Listwise 为列表 softmax 交叉熵（ListNet 思路），LambdaMART 为回归树 GBDT + 简化 lambda 梯度；固定树数/树深/学习率，不做调参，不代表生产 LTR 库的效果与性能。
- 点击日志位置偏差只作构造演示；不实现去偏模型；不涉及概率校准、竞价、预算分配与 A/B 实验。
- 合成夹具的曝光与点击生成时不读取相关性标签，但点击与相关性口径不同、仍可能相关，且点击正样本很少（当前代码 train 200 条曝光仅 6 个点击），因此 LTR 低于 BM25 仅排序属预期；对照只演示流程。
- 所有读数只反映本套合成夹具与固定超参；第 3 轮只改正文/文档、算法未变，复跑确认项见 `RUNS.md`。
