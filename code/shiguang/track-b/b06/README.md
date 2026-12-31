# B6 搜索算法：合成查询-文档-点击夹具上的查询理解、倒排索引/BM25 与 LTR 对照

> **数据声明**：本目录 `data.py` 运行时生成合成查询-文档-点击日志夹具，是**合成夹具，不是数据集；不用于业务读数、不进入案例圣经**。固定内部 seed（`GEN_SEED=6101`），文档与查询各几十、曝光事件数百级为区间；ID 用泛化顺序编号（`MD…`/`MQ…`/`ME…`），不使用已登记教学集的 ID 前缀。所有读数只作本机复跑演示，不是搜索效果结论，也不作为验收标准答案。本目录不调用真实搜索引擎/ANN 引擎/LTR 工具/外部 API、不联网、不写业务读数；不新增数据登记条目。

本目录是方向 B 第 6 章（B6）的专属代码：合成查询-文档-点击夹具、规则版查询理解（归一化/拼写纠错/切词/同义词扩展）、从零实现的倒排索引与 BM25 打分/召回、查询-文档特征与点击标签构造、最小 Pointwise/Pairwise/Listwise 与 LambdaMART 小算例、只读复用公共评测包的 NDCG@K/MRR 评估，以及测试与文档。Python 3.12；纯 Python/NumPy、CPU-only、离线；无 GPU、无 API key、无 Docker；不引入 PyTorch、Elasticsearch/OpenSearch、ANN 引擎/向量库或外部服务。

## 1. 目录

```text
code/shiguang/track-b/b06/
├── README.md            # 本文件
├── requirements.txt     # numpy、pytest、ruff
├── pyproject.toml       # ruff / pytest 配置
├── .gitignore           # 忽略 out/、缓存与临时产物
├── data.py              # 运行时合成查询-文档-点击夹具（固定 seed=6101；不是数据集）
├── query.py             # 规则版查询理解：归一化、拼写纠错、切词、同义词/别名扩展
├── inverted_index.py    # 倒排索引：词项→postings（文档下标+词频）
├── bm25.py              # BM25 打分与 top-K 召回（口径回链基础册第 54 章）
├── ltr.py               # 查询-文档特征、点击标签、Pointwise/Pairwise/Listwise/LambdaMART
├── metrics.py           # 公共评测包只读别名加载（ranking_metrics）+ 薄封装
├── main.py              # CLI：understanding / index / rank / ltr / check
├── practice.py          # 5 个自选 TODO；不做时 pytest.skip（5 skipped 是预期）
├── tests/               # pytest：数据、查询理解、倒排、BM25、LTR、指标、CLI
├── REPORT.md            # 构造示例评估与风险说明（含评估口径与复跑后回填读数）
├── RUNS.md              # 实际跑过的命令与结果
├── CHECKLIST.md
└── review-record.md
```

## 2. 数据与边界

| 项 | 设定 |
|---|---|
| 数据来源 | `data.py` 运行时生成；**合成夹具，不是数据集**；固定内部 `seed=6101`，不落盘 |
| 规模（区间，不作验收线） | 40 篇文档（10 个主题 × 4 篇）、30 条查询（20 train / 10 eval）、分级相关性标签（0/1/2）、每条查询前 10 个位置的曝光-点击日志（约几百条）；数量以代码为准 |
| 查询划分 | `MQ001`–`MQ020` 为 `train`，`MQ021`–`MQ030` 为 `eval`；按 `query_id` 不交，但 train/eval 共用同一批主题且存在近重复查询（如 `MQ007`/`MQ028`），**不能当作查询泛化评估** |
| 相关性标签 | 2 = 同主题且成色匹配；1 = 同主题但成色不匹配；0 = 其他主题；标签只用于评估，**不进入特征、不进入训练标签** |
| 点击日志字段 | `exposure_id`、`query_id`、`doc_id`、`position`、`examined`、`clicked`；曝光与点击只由查询字面弱匹配、文档 `quality` 与随机噪声生成，**生成时不读取相关性标签，但点击与相关性口径不同、仍可能相关**；位置越靠前越容易被看到和点击（位置偏差） |
| 训练标签口径 | LTR 训练标签只取 `clicked`（0/1）；`position`/`examined` 只保留在日志里供观察与选做，**未做位置加权去偏** |
| 文档字段 | `doc_id`、`title`、`description`、`topic`、`condition`、`topic_idx`、`quality`、`popularity`；`quality`/`popularity` 由固定 seed 生成 |
| ID 与登记 | 泛化顺序 ID（`MD001…`/`MQ001…`/`ME000001…`），不使用已登记教学集的 ID 前缀；不进入 `docs/case-shiguang.md` |
| 与公共模块 | `ranking_metrics`（NDCG@K、MRR、Recall@K）只读复用 `code/shiguang/common/evaluation/metrics.py`（按路径别名 `common_eval_metrics` 加载，不复制、不改写）；公共包未提供每查询汇总的薄封装在 `metrics.ranking_summary` 补充，公式不在本地重写 |
| 模型范围 | 纯 NumPy 最小教学实现：规则版查询理解（归一化、切词、纠错、同义词扩展；不含意图识别与改写）、倒排索引、BM25、逻辑回归/成对逻辑/列表 softmax、回归树 GBDT LambdaMART；不实现生产检索引擎、ANN 索引、LTR 库或在线打分服务 |
| 指标口径 | 经公共包 `ranking_metrics` 计算 NDCG@K：分级相关性（0/1/2）用增益 `2^rel - 1`、按 `log2(i+1)` 折损并除以 IDCG@K；基础册第 54 章二值口径用 `rel_i/log2(i+1)`，两套口径不可混用 |
| 术语 | 统一用“模型能力回归评测”/“退化评测”，不写“模型回归评测”；不混用“测试集/评测集” |
| 边界 | 不实现真实搜索引擎/向量检索引擎/LTR 工具；不调用真实服务/API/GPU/联网；不写版本号、价格、榜单、产品结论；L3 仅正文地图 |

## 3. 安装（Windows PowerShell 与 bash）

Windows PowerShell（在仓库根执行）：

```powershell
cd code/shiguang/track-b/b06
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/track-b/b06
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

只读阅读路径可不装依赖；L1 验收需按 README 跑通并装 NumPy（pytest/ruff 为开发依赖，首次安装联网，之后运行离线）。规模按 CPU 秒级到几十秒设计。

## 4. 命令与预期输出

```powershell
cd code/shiguang/track-b/b06
python main.py check
python main.py understanding
python main.py index
python main.py rank
python main.py ltr
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

预期（复跑后以实际输出为准；正文不预填读数，见 `RUNS.md`）：

- 所有子命令都会把 JSON 打印到终端；`understanding`/`index`/`rank`/`ltr` 默认同时写入 `out/<子命令>.json`（`--out` 可改路径），`check` 默认只打印、`--out` 才写文件。
- `check`：退出码 0，JSON `status="pass"`；`checks` 含 `reproducible`、`has_docs_queries_clicks`、`id_prefix_ok`、`query_split_disjoint`、`understanding_runs`、`inverted_index_consistent`、`bm25_deterministic`、`bm25_has_positive_hits`、`features_shape_ok`、`click_log_examines_decay`（前 3 位 `examined` 比例高于后 3 位）、`ltr_methods_present`、`ltr_metrics_present` 全为 `true`；输出含“不是数据集”声明。
- `understanding`：写 `out/understanding.json`；`n_queries` + `examples`（`query_id`、`raw`、`normalized`、`corrected`、`tokens`、`expanded_tokens`、`corrections`、`expansions`）；示例查询含错别字与英文别名。
- `index`：写 `out/index.json`；含 `n_docs`、`n_terms`、`avgdl`、`k1`、`b`、`sample_query`、`sample_postings_count`、`candidate_count`、`top_k`（`doc_id`、`bm25`）。
- `rank`：写 `out/rank.json`；`before_understanding` 与 `after_understanding` 各含 `k`、`queries`、`ndcg_at_k`、`mrr`、`recall_at_k`、`unavailable`。
- `ltr`：写 `out/ltr.json`；`results` 五行：`bm25_only`、`pointwise`、`pairwise`、`listwise`、`lambdamart`，各含 `ndcg_at_k`、`mrr`、`recall_at_k`、`train_seconds`；训练样本只来自 train 查询的点击日志，评估在 eval 查询上进行。合成夹具点击正样本极少（20 条 train 查询共 200 条曝光中只有个位数点击），点击生成时不读取相关性标签但口径不同、仍可能相关，**四种 LTR 可能都明显低于 BM25 仅排序**（BM25 用 `k1/b` 与扩展词直接对相关性排序），这是夹具预期，只用于跑通流程，不构成模型优劣结论。当前代码实跑读数（seed=6101，K=10）：BM25 0.9971、Pointwise 0.0504、Pairwise 0.0651、Listwise 0.0834、LambdaMART 0.1580；见 `RUNS.md`。
- `pytest`：`tests/test_b06.py` 主测试通过；`tests/test_practice.py` 5 条自选 TODO 不做时默认 skipped（5 skipped 是预期结果）。5 个 TODO（函数名 → 测试）：`normalize_query` → `test_normalize_query`、`expand_synonyms` → `test_expand_synonyms`、`bm25_idf` → `test_bm25_idf`、`position_weight` → `test_position_weight`、`discounted_gain` → `test_discounted_gain`；填写 `practice.py` 对应函数后逐个删掉 `tests/test_practice.py` 的 `pytest.skip`。具体条数以本机复跑为准。
- 退出码：`check` 0 通过 / 1 失败；参数或输入错误 2；其余子命令 0 成功。
- 运行时间：CPU-only，各子命令按秒到十几秒量级（小语料 40 篇 × 30 查询，LambdaMART 固定 8 轮、树深 2）；实际耗时记在 `RUNS.md`。

`out/` 只放运行 JSON，不入 git；不写业务读数、不落盘数据行。

## 5. 公共源对齐与运行状态

- 公共评测指标只读复用 `code/shiguang/common/evaluation/metrics.py`：按文件路径以别名 `common_eval_metrics` 加载 `ranking_metrics`；本目录 `metrics.ranking_summary` 只做“排序结果 → 公共包行格式”的薄封装并调用公共包计算平均 NDCG@K/MRR/Recall@K，不复制、不改写公共包，也不往公共包新增代码。
- 特征与标签边界：`ltr.build_features` 只用文档字段、查询词项（`understand(raw)["expanded_tokens"]`，纠错+扩展后 token 集，与 `bm25`/`term_matches` 同一口径）与 BM25 分，不读相关性标签与点击日志；相关性标签只用于评估，点击标签只用于训练。
- 运行状态：调度方实测当前代码（第 2 轮修改后，seed=6101，K=10）：`main.py check` 通过、`rank` 0.9983→0.9971、`ltr` BM25=0.9971 / Pointwise=0.0504 / Pairwise=0.0651 / Listwise=0.0834 / LambdaMART=0.1580、`pytest` 16 passed / 5 skipped（5 skipped 为练习 TODO）、`ruff`/`format`/`compileall` 通过；见 `RUNS.md`。`quarto render` 与前端目检待调度方实跑。CI（`.github/workflows/track-b.yml` 已加 b06 行）、发布配置（`_quarto-publish.yml`）与索引（`index.qmd`）已补，未实跑渲染前标“未验证”。
- 本章 §1 保持通用搜索工作日场景（只沿用拾光集市既有设定）；不写行数、seed、读数与 `§6.x`/`§3.x`/`case-shiguang`；不新增 `docs/case-shiguang.md` 条目。

## 6. 边界与不适用项

- 合成查询-文档-点击日志不是数据集，不用于推断线上效果、延迟、成本或选型结论；所有模型读数只反映本套合成夹具与固定超参。
- 倒排索引与 BM25 是教学小实现，不是生产检索引擎；稠密/语义召回、混合检索（RRF）、两阶段重排回链基础册第 54 章，本章不实现、不重推。
- LTR 只做最小 Pointwise/Pairwise/Listwise 与 LambdaMART 小算例；点击日志的位置偏差只作构造演示，不实现去偏模型；不涉及校准、竞价与预算分配。
- 不调用真实搜索引擎/ANN 引擎/LTR 工具/外部服务/GPU；不把 `out/` 当数据集发布；不写版本号、价格、榜单或产品结论。
