# A2 运行记录

> 2026-12-23 最终复核（第 4 轮双审通过后）：`quarto render book/track-a` 通过；`pytest` 16 passed；`ruff check`、`ruff format --check`（19 files）、`compileall` 通过；`main.py cases` 实跑输出 CASE-1..CASE-4（`refused=False conflict=True` 与规则占位指标）；dev 0.775/0.4/0.9/0.7993，test 本轮只评一次 0.85/0.4667/1.0/0.8839（终稿重跑，读数不变）；正文 8256 字（≤8300）。
>
> 2026-12-23 调度方本机实跑（Windows，`.venv` Python 3.12，CPU-only，离线；`sqlite3 3.49.1`，FTS5 可用）。所有读数均为合成教学数据本机读数，不是平台/真实模型效果；`eval --split test` 只在终稿阶段评一次。

## 已跑命令与结果（在 `code/shiguang/track-a/a02/`）

| 命令 | 结果 |
|---|---|
| `python main.py data` | 与 A1 同口径：`KB=60`、`RQ=30`、doc split 36/12/12、dev20/test10、doc_type 16/4/40、`gen_seed=3001`/`split_seed=3002`、`index_scope=all 60 KB docs; KB.split is metadata only`、`license=教学示例` |
| `python main.py parse` | 四条夹具输出正常；`FX-TBL-01` 合并表行为 `['字段：值','商品编号：SP001','商品标题：机械键盘 87键 箱说齐全','成色：九成新','品类：数码','挂牌价：300元']`；`FX-COL-01` `column_resolved=True`；`conditions_kept=True` |
| `python main.py chunk --strategy sentence` | `strategy=sentence docs=60 chunks=60 avg_len=40.9 min_len=22 max_len=84`；`sqlite_version=3.49.1 fts5_available=True using_fts5=True` |
| `python main.py chunk --strategy structure` | `strategy=structure docs=60 chunks=60 avg_len=40.9 min_len=22 max_len=84`；`sqlite_version=3.49.1 fts5_available=True using_fts5=True` |
| `python main.py index` | `sqlite_version=3.49.1`、`fts5_available=true`、`using_fts5=true`、`chunks=60`；sqlite-vec/chroma 未安装，L3 适配层输出“跳过（需安装、未验证）” |
| `python main.py ask "SP004 的成色怎么样？"` | top-3 上下文 `[KB0030#c01]`、`[KB0036#c01]`、`[KB0027#c01]`；answer `答：高等数学教材（SP004）的成色为八成新。 [KB0030#c01]`；`citations=['[KB0030#c01]']`；`refused=False conflict=False`；`timings_ms={'retrieve': 6.0, 'rerank': 0.34}` |
| `python main.py eval --split dev` | `queries=20 strategy=structure top_k=3 recall@3=0.775 precision@3=0.4 mrr=0.9 ndcg@3=0.7993 a1_recall@3=0.9`；切片 `faq`(7)=1.0/1.0/1.0，`faq+policy`(6)=0.5833/1.0/0.6642，`product`(7)=0.7143/0.7143/0.7143 |
| `python main.py eval --split test` | 只评一次（当前基线版本）：`queries=10 strategy=structure top_k=3 recall@3=0.85 precision@3=0.4667 mrr=1.0 ndcg@3=0.8839 a1_recall@3=1.0`；切片 `faq`(3)=1.0/1.0/1.0，`faq+policy`(4)=0.625/1.0/0.7098，`product`(3)=1.0/1.0/1.0 |
| `python main.py compare --split dev` | only dev: fixed/sentence/structure × rerank=False 为 recall@3=0.675 precision@3=0.3166 mrr=0.825 ndcg@3=0.6799 a1=0.95；rerank=True 为 0.775/0.4/0.9/0.7993/a1=0.9；**三种切分策略在本数据上同读数**（60 块/平均 40.9 字）；**重排开/关有变化** |
| `python main.py bench` | `repeats=3`；`total_p50=3.8ms`、`total_p95=6.71ms`（retrieve 3.39/6.0，rerank 0.22/0.44，answer 0.11/0.23）；`throughput_qps=223.46`；成本公式给出，LLM 单价占位为空，不实测调用成本 |
| `pytest -q` | `16 passed`（修复 `parse_citations()` 丢失 `c` 前缀的 `KB0018#01` → `KB0018#c01` 后；第 2 轮改稿后新增用例通过） |
| `ruff check .` | `All checks passed!`（自动修复 import 排序；`store.py` 的 L3 探测 import 加 `# noqa: F401`） |
| `ruff format --check .` | `18 files already formatted` |
| `python -m compileall -q .` | 退出码 0 |

> **当前读数（第 4 轮终稿，已实跑回填）**：终稿正文 8256 字（≤8300），`pytest` 16 passed，`ruff check` / `ruff format --check`（19 files）/ `compileall` 通过；`main.py cases` 输出 CASE-1..CASE-4；dev 0.775/0.4/0.9/0.7993，test 本轮只评一次 0.85/0.4667/1.0/0.8839；`quarto render book/track-a` 通过。下表第 1 轮读数为历史记录，终稿读数与本行一致。修改记录见 `review-record.md`。

## 切分策略对照的事实说明

- 本教学数据 60 篇 KB 平均 40.9 字（最短 22、最长 84，均小于 `chunk_max_chars=120`），`fixed`/`sentence`/`structure` 三种策略在本数据上都是 60 块、平均 40.9 字、dev 读数相同（见上表 `compare`）。所以正文不承诺“三策略有差异”，只承诺“代码路径都跑到、契约一致、重排开关有变化”；切分策略的差异要在长文档/多段落语料上显出来。

## 与 A1 读数的差异说明（口径与链路不同，不是 A1 读数被修改）

- A1 记录（见 `code/shiguang/track-a/a01/RUNS.md`）：dev `recall@3=0.7`、`mrr=0.6667`；test `recall@3=1.0`、`mrr=0.8667`。
- A2 记录（上表，修改前代码）：dev `a1_recall@3=0.9`、`mrr=0.9`；test `a1_recall@3=1.0`、`mrr=1.0`。
- 差异原因：A1 是“仅正文、最小解析、句子切分、单路向量精确余弦”；A2 是“清洗 + 切分策略 + BM25+向量双路召回 + RRF 候选池 + 规则重排”。两者检索链路不同；`a1_recall@3` 是 A2 在同一 dev/test 集上用 A1 专用口径（任一命中记 1）复算的并列基线，**A1 正文与 `a1/RUNS.md` 的任何读数都没有被修改**。A2 主线指标用标准四指标（dev `recall@3=0.775` 等），A1 专用口径只作对照锚点。

## test 只评一次记录

- **当前基线版本（修改前代码）**：命令 `python main.py eval --split test`；时间 2026-12-23；代码版本：工作区 `code/shiguang/track-a/a02/`（未提交，无 commit hash）；输出 `queries=10`、`recall@3=0.85`、`precision@3=0.4667`、`mrr=1.0`、`ndcg@3=0.8839`、`a1_recall@3=1.0`；结果写入 `results/test_eval.json`。此后不据 test 调参或改切分。
- **新版本（待重跑回填）**：`rerank.py` 的 `coverage` 改为 bigram 覆盖、`chunk.py` 结构单元软上限、`main.py --strategy` 一致化后，重跑 `eval --split test` 按“新一轮”记录（时间、命令、代码版本、四指标 + `a1_recall@3`），说明原因，不覆盖当前基线记录。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/02-rag-engineering.qmd`：终稿正文 8256 字（≤8300）。
- 未验证：`quarto render book/track-a`、浏览器深浅图/Mermaid 目检；`sqlite-vec`/`chroma` 真实安装；真实嵌入/cross-encoder/LLM judge；真实 PDF/扫描件/OCR；macOS/Linux 与远端 CI；干净环境重装依赖。
- 测试口径：test 仅在终稿评一次，结果保留；后续不据 test 调参或改切分。
