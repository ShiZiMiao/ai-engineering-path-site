# A1 RAG 基础与最小闭环

本目录是 A1 的教学代码：用合成教学知识库（60 篇 KB、30 条 RQ）手写一个 CPU-only、
可复现的最小 RAG 闭环——文档→最小解析→切分→嵌入→检索→拼上下文→回答+引用，
并做 4 个构造 badcase 的链路归因。

> **它不是语义模型，也不是 LLM。** 嵌入是字符 n-gram 哈希向量，回答是抽取式教学桩
> （默认只取 1 句答句，跳过 `问：` 行）；两者都只看字面。真实句向量模型/LLM 只放 L3
> 选做并标“未验证”，不用于 L1/L2 验收。
> 运行时代码只用 Python 3.12 标准库，不联网、不需要 API key、无 GPU。

## 文件

```text
a01/
├── data.py          # 生成 60 篇 KB 与 30 条 RQ；gen_seed=3001、split_seed=3002
├── parse.py         # 最小解析步：正文纯文本 + 行偏移（标题存字段，不入切分）
├── chunk.py         # 最小切分：段落/句子边界 + 字符上限，带 doc_id/chunk_id/偏移
├── embed.py         # 离线最小嵌入：字符 n-gram 哈希向量 + L2 归一化
├── retrieve.py      # 精确余弦 top-k；dev 上的 Recall@3、MRR
├── answer.py        # 抽取式回答教学桩：只从命中片段取答句，附 doc_id 引用
├── pipeline.py      # 串联六步；加载 config.json
├── badcases.py      # 4 个构造 badcase 与逐段报告（BC1 解析 / BC2 切分 / BC3 检索 / BC4 回答）
├── main.py          # data / ask / eval / badcases
├── config.json      # 嵌入维度、n-gram 范围、归一化、top_k、切分上限、上下文预算
├── tests/           # pytest 契约测试
├── data/            # 运行时生成：kb.jsonl、rq.jsonl、summary.json
├── results/         # 运行时生成：test_eval.json
├── badcases/        # 运行时生成：report.json
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt / pyproject.toml
```

## 安装与运行（Windows PowerShell，从本目录开始）

运行时代码只用标准库；建 venv 只为了跑 pytest/ruff。

```powershell
cd code/shiguang/track-a/a01
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py data
```

`python main.py data` 的预期输出（字段固定；计数值以 `summary.json` 为准）：

```json
{
  "gen_seed": 3001,
  "split_seed": 3002,
  "docs": 60,
  "queries": 30,
  "doc_split": {"train": 36, "dev": 12, "test": 12},
  "query_split": {"dev": 20, "test": 10},
  "doc_type": {"product": 16, "policy": 4, "faq": 40},
  "index_scope": "all 60 KB docs; KB.split is metadata only",
  "eval_split_source": "RQ.split (dev 20 / test 10)",
  "license": "教学示例",
  "source": "synthetic"
}
```

从 `data/rq.jsonl` 里挑一条 `split=dev` 的查询，例如 `RQ0004`（不要用 `RQ0001`，那是 test 查询）：

```powershell
python main.py ask "SP004 的成色怎么样？"
```

预期输出结构（分数、命中文档与引用以本机实跑为准）：

```text
query: SP004 的成色怎么样？
top-3:
  1. <doc_id>#cXX score=<0..1> gold=<True/False>
  2. <doc_id>#cXX score=<0..1> gold=<True/False>
  3. <doc_id>#cXX score=<0..1> gold=<True/False>
context:
  [<doc_id>#cXX] <chunk text>
  ...
answer: <1 句答句> [<doc_id>#cXX]
citations: ['[<doc_id>#cXX]']
```

`answer` 默认只取 1 句答句（`max_sentences=1`，跳过 `问：` 行），带 1 个引用；
没有字面重合时输出“上下文里没有与问题字面重合的答句，未作答。”，不拿最相近片段充数。

跑 dev 读数：

```powershell
python main.py eval --split dev
```

预期输出（本机合成数据读数，参考 `RUNS.md`）：

```text
split=dev queries=20 top_k=3 recall@3=0.7 mrr=0.6667
  RQxxxx recall@3=<0/1> rr=<0..1> top=['KBxxxx', ...] gold=['KBxxxx', ...] q=...
  ...
```

`Recall@3` 在本书是“top-3 是否至少命中一个 gold 文档”（文档级任一命中），
不是标准 IR recall，也不同于基础册第 53 章的族命中口径；A2 再讲标准 Recall@K。

test 只评一次（不据 test 结果回流调切分/k）：

```powershell
python main.py eval --split test
```

结果（查询级读数）写入 `results/test_eval.json`；命令、时间与代码版本记入 `RUNS.md`
的“test 只评一次记录”。参考读数：`recall@3=1.0`、`MRR=0.8667`。

跑 4 个构造 badcase：

```powershell
python main.py badcases
```

预期输出结构（具体证据与命中由本机实跑写入 `badcases/report.json`）：

```text
[BC1] 解析错：条件与“需检测”在解析阶段就丢了
  earliest_break: 解析
  ...
[BC2] 切分错：规则被切成缺条件/缺动作的块
  earliest_break: 切分
  ...
[BC3] 检索错：口语 query 与文档字面不重合
  earliest_break: 检索
  ...
[BC4] 回答错：检索命中 gold，但回答取到问句/错句
  earliest_break: 回答
  ...
```

## 数据与 split 口径（与 DATA_CARD 一致）

- 合成教学数据：60 篇 `KB0001–KB0060`、30 条 `RQ0001–RQ0030`；`gen_seed=3001`、
  `split_seed=3002`；`license=教学示例`、无 PII。
- 商品字段与商品事实沿用课程案例的 8 件商品（SP001–SP008）；政策文档只写 4 条退换货规则（正文来源行写“退换货规则”）；不新增平台政策；不使用第 60 章客服评测集。
- **全部 60 篇 KB 入检索索引；`KB.split` 只作元数据/统计，不作索引过滤。**
- **评测切分只按 `RQ.split`（dev 20 / test 10）；dev 调参，test 只评一次。**
- 摘要以 `data/summary.json` 为准。

## 嵌入与回答配置

`config.json`：`embed_dim=256`、`ngram_min=1`、`ngram_max=3`、`normalize=true`、
`top_k=3`、`chunk_max_chars=120`、`context_max_chars=600`。ASCII 字母数字按词切、
中文按单字切；1–3 元字符 n-gram 哈希到 256 维并做 L2 归一化。这是词面基线，
不是语义模型：同义改写可能不命中，口语 query 可能漏掉。回答桩默认 `max_sentences=1`
（`answer.py` 的默认参数）。

## 工程门

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

## 验证状态

- 第一轮：调度方 2026-12-23 已实跑 `data`/`eval --split dev`/`eval --split test`/`badcases`/
  `pytest`/`ruff`/`format`/`compileall`（见 `RUNS.md`），`badcases/report.json` 已是 4 例。
- 第 3 轮：政策 `body` 文本改动后已重跑 `eval --split test`（新一轮，见 `RUNS.md`），`results/test_eval.json` 已更新；
  其余修改待调度方重跑并回填 `RUNS.md`。
- 未验证：`quarto render`（`book/track-a/` 项目内）与浏览器目检、macOS/Linux、远端 CI。
- L3 选做：真实句向量模型/LLM 对照（需要联网/下载/API key，标“未验证”）。
