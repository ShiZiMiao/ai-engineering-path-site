# A2 RAG 工程化

本目录是 A2 的教学代码：把 A1 的最小闭环升级为**工程化 RAG**——解析清洗、切分策略、
SQLite 存储、BM25 + 向量混合检索、RRF 候选池、规则重排、RAG 评测指标、引用治理与
延迟/成本口径。

> **数据不新增。** 复用 A1 的合成教学数据：60 篇 `KB0001–KB0060`、30 条 `RQ0001–RQ0030`
> （`gen_seed=3001`、`split_seed=3002`）；全部 60 篇入索引，`KB.split` 只作元数据；
> 评测只按 `RQ.split`（dev 20 / test 10），**test 只评一次**。
> 结构夹具由 `parse.py` 在运行期从 KB 正文派生，是**测试夹具（不是新增 KB 数据）**：
> 不写入 `kb.jsonl`、不计数、不当 gold。
> 运行时代码只用 Python 3.12 标准库（含 `sqlite3`）；CPU-only、离线、无 API key、无 GPU。
> 嵌入是字符 n-gram 哈希向量（教学占位，不是语义模型），回答是抽取式教学桩（不是 LLM）。

## 文件

```text
a02/
├── data.py          # 只读复用 A1 数据口径：60 KB / 30 RQ；不新增数据
├── parse.py         # 解析清洗 + 运行期派生结构夹具（测试夹具，不是新增 KB 数据）
├── chunk.py         # 切分策略：fixed / sentence / structure
├── embed.py         # 字符 n-gram 哈希向量 + L2 归一化（与 A1 同一占位）
├── store.py         # 标准库 sqlite3 存储（FTS5 可用则用，否则同口径回退）；L3 适配层
├── retrieve.py      # BM25 + 暴力余弦 + RRF 融合 + 候选池
├── rerank.py        # 可解释特征重排器（不是 cross-encoder）
├── metrics.py       # 标准检索四指标 + A1 并列基线 + 回答/引用规则占位
├── answer.py        # 抽取式回答桩 + 引用绑定 + 支持校验 + 不可答拒答 + 版本冲突
├── demo.py          # 回答/引用指标与治理的构造示例（规则占位，不进 test 结果表）
├── pipeline.py      # parse→chunk→index→retrieve→rerank→answer；dev 评测与切片
├── bench.py         # 本机 P50/P95、吞吐、成本公式算例
├── main.py          # data / parse / chunk / index / ask / eval / compare / bench / cases
├── config.json      # 切分、检索、重排参数与成本单价占位
├── tests/           # pytest 契约测试
├── data/            # 运行时生成：kb.jsonl、rq.jsonl、summary.json、rag.sqlite3
├── results/         # 运行时生成：test_eval.json
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt / pyproject.toml
```

## 安装与运行（Windows PowerShell，从本目录开始）

运行时代码只用标准库；建 venv 只为了跑 pytest/ruff。

```powershell
cd code/shiguang/track-a/a02
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py data
```

`python main.py data` 的计数与 A1 一致（字段固定，计数值以 `data/summary.json` 为准）：
`docs=60`、`queries=30`、`doc_split={"train":36,"dev":12,"test":12}`、
`query_split={"dev":20,"test":10}`、`doc_type={"product":16,"policy":4,"faq":40}`、
`gen_seed=3001`、`split_seed=3002`。

### 解析清洗（结构夹具）

```powershell
python main.py parse
```

输出结构：

```text
fixtures=4（测试夹具，由 KB 正文派生，不是新增 KB 数据）
[FX-HDR-01] kind=header_footer doc=KB0018
  removed_lines=[...]
  deduped_lines=[]
  merged_rows=[]
  column_resolved=False
  conditions_kept=True missing=[]
... （FX-DUP-01 / FX-TBL-01 / FX-COL-01）
```

每条夹具打印 `removed_lines`/`deduped_lines`/`merged_rows`/`column_resolved` 与
`conditions_kept`（条件子句是否全部保留）。夹具只在运行期存在，不落盘到 `kb.jsonl`。

### 切分与 SQLite 索引

```powershell
python main.py chunk --strategy structure
python main.py index --strategy structure
```

**策略优先级**：命令行 `--strategy <名字>` 优先；不传时读 `config.json` 的
`chunk_strategy`（默认 `structure`）。`chunk`/`index`/`ask`/`eval`/`bench` 都接受同一个
`--strategy`，传同一个值即可保证前后用同一策略；不传时都按 `config.json` 重建。

`chunk` 输出结构（数值以本机实跑为准）：

```text
strategy=<strategy> docs=60 chunks=<N> avg_len=<..> min_len=<..> max_len=<..>
sqlite_version=<x.y.z> fts5_available=<True/False> using_fts5=<True/False>
```

`structure` 策略下 `chunk_max_chars` 是软上限：单个“问：…/答：…”或“规则：…/来源：…”
超过它是保持整块，不硬切。

`index` 输出存储状态 JSON：`sqlite_version`、`fts5_available`、`using_fts5`、
`chunks`、`adapters`（未安装的 L3 适配层会写“未安装：跳过”），并打印当前 `strategy`。

### 查询（每路命中 + RRF + 重排 + 回答）

```powershell
python main.py ask "SP004 的成色怎么样？"
```

预期输出结构（分数与命中由本机实跑为准）：

```text
query: SP004 的成色怎么样？
bm25_rank:
  1. <doc_id#cXX> bm25=<score>
  ...
vector_rank:
  1. <doc_id#cXX> cosine=<score>
  ...
top-3（重排后）:
  1. <doc_id#cXX> score=<score> gold=<True/False> rrf=(<bm25名次>,<vec名次>) <bm25,vec>
  ...
context:
  [<doc_id#cXX>] <chunk text>
  ...
answer: <1 句答句> [<doc_id#cXX>]
citations: ['[<doc_id#cXX>]']
refused=<True/False> conflict=<True/False>
timings_ms={'retrieve': <..>, 'rerank': <..>}
adapters: sqlite-vec 未安装：跳过（需安装、未验证）。...; chroma 未安装：跳过（需安装、未验证）。...
```

### 评测（dev 调参；test 只评一次）

```powershell
python main.py eval --split dev
```

预期输出结构（读数为本机合成数据读数，参考 `RUNS.md`，不预填）：

```text
split=dev queries=20 strategy=<strategy> top_k=3 recall@3=<..> precision@3=<..> mrr=<..> ndcg@3=<..> a1_recall@3=<..>
  slice=faq queries=<n> recall@3=<..> mrr=<..> ndcg@3=<..>
  slice=faq+policy queries=<n> recall@3=<..> mrr=<..> ndcg@3=<..>
  slice=product queries=<n> recall@3=<..> mrr=<..> ndcg@3=<..>
  RQxxxx recall@3=<..> mrr=<..> ndcg@3=<..> a1=<0.0/1.0> top=['KBxxxx', ...] gold=['KBxxxx', ...] q=...
  ...
```

- `recall@3`/`precision@3`/`mrr`/`ndcg@3` 是**标准文档级口径**（gold = `gold_doc_ids`）。
- `a1_recall@3` 是 **A1 专用口径**：“top-3 是否至少命中一个 gold（任一命中记 1）”，
  不是标准 IR recall；A2 只做并列展示，不改 A1 正文与读数。
- 切片按 gold 文档的 `doc_type` 组合分组：`faq`（gold 全是 FAQ）、`faq+policy`、
  `product`（gold 是商品文档）；没有单独的 `policy` 组。`a1` 列按实际打印为 `0.0`/`1.0`。
- test 只在所有 dev 调参完成后评一次，结果写 `results/test_eval.json` 并在 `RUNS.md`
  记新一轮，不覆盖 A1 的记录。

### 对照与延迟/成本

```powershell
python main.py compare --split dev
python main.py bench
```

`compare` 只在 dev 上对照三种切分策略 × 重排开关（块数、平均块长、标准检索四指标与
A1 并列基线）。本教学数据 60 篇 KB 平均 40.9 字（最短 22、最长 84，均小于
`chunk_max_chars=120`），三种切分策略同读数（都是 60 块/平均 40.9 字）；重排开/关有
明显变化。`bench` 输出本机 P50/P95、吞吐与成本公式算例（本机读数，不跨机器比较；
单价在 `config.json` 的 `cost_placeholders` 为 `null` 占位，本机无 LLM/API，不编造价格）。

### 回答/引用指标与治理的构造示例

```powershell
python main.py cases
```

输出四组构造示例：CASE-1 有引用回答（引用可翻回真实块、支持校验通过）、CASE-2 不可答
拒答、CASE-3 版本冲突（`conflict=True`，用构造的 `versions` 触发，不改 KB 版本）、
CASE-4 回答/引用指标（Faithfulness、Answer Relevance、Context Precision/Recall 的规则
占位）。全部标“构造示例/规则占位”，**不是 LLM-as-judge，不进 `results/test_eval.json`，
不合成单一总分**。

## 存储与检索口径

- **默认且唯一在 L1/L2 跑通**：Python 标准库 `sqlite3`，表 `chunks` 存文本与 256 维向量，
  向量检索用暴力余弦；稀疏路用 FTS5 做“命中任一查询词”的候选筛选，**不可用时在 Python
  里按同一条件筛同一候选集**，两条路径共用同一个 BM25 公式与 RRF 融合，排序口径一致。
- `SqliteVecStore` / `ChromaStore` 是**可替换向量索引适配层**（L3 选做）：需安装
  `sqlite-vec` / `chromadb`，标“未验证”；缺依赖时 `available()` 返回 False 并跳过，
  不影响 L1/L2，也不要求读者为 L1/L2 装包。
- 生产路线（SQLAlchemy + PostgreSQL/pgvector）只在 README 与正文地图，不在此实现；
  A13（Docker 章）之后再切换。

## 嵌入、回答与治理

- 嵌入：字符 1–3 元 n-gram 哈希到 256 维 + L2 归一化（与 A1 同一教学占位，非语义模型）。
- 重排：四项互不相同的可解释特征——查询词 unigram 覆盖率、查询词 bigram 覆盖率
  （词序/短语）、池内 BM25、块长度惩罚——归一化后加权；不是 cross-encoder，真实模型
  只放 L3 并标“未验证”。
- 回答：抽取式教学桩，只从命中片段取答句（默认 1 句，跳过 `问：`），附 `[doc_id#cXX]`
  引用；引用必须来自本次上下文并通过规则支持校验，否则去掉引用；无依据时拒答
  `refused=True`，不拿最相近片段充数；同一规则命中多个 `version` 时标 `conflict=True`
  （正常 `ask` 在本数据上不触发，`cases` 用构造示例演示）。
- 回答/引用指标（`metrics.py`）：Faithfulness、Answer Relevance、Context Precision/Recall
  是**规则/字面占位**（构造示例，不是 LLM-as-judge），文档级近似、非 claim 级，
  不进 test 结果表，也不合成单一总分；claim 级引用评测留 A12/L3。

## 工程门

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

## 验证状态

- 以下读数来自当前代码之前的版本，由本机实跑得到：`data`/`parse`/`chunk`/`index`/`ask`/
  `eval --split dev`/`eval --split test`/`compare`/`bench`/`pytest`（11 passed）/`ruff`/
  `format`/`compileall`；读数见 `RUNS.md`。新版本（重排 bigram 覆盖、`cases` 命令、`--strategy`
  一致化、`structure` 不硬切超长结构单元等）后的重跑读数**待回填**，以 `RUNS.md` 为准。
- 未验证：`quarto render book/track-a` 与浏览器双主题目检；`sqlite-vec`/`chroma` 真实安装；
  真实嵌入/cross-encoder/LLM judge；真实 PDF/扫描件/OCR；macOS/Linux 与远端 CI。
