# A2 Review Record

> 状态：第 4 轮主编与读者双审通过，`stage=done`；工程门与 render 已由调度方实跑（见 `RUNS.md`）。
> 第 1 轮调度方 2026-12-23 已实跑修改前代码的 `data`/`parse`/`chunk`/`index`/`ask`/`eval --split dev`/
> `eval --split test`/`compare`/`bench`/`pytest`/`ruff`/`format`/`compileall`（见 `RUNS.md`）；
> 第 1、2 轮修改后的重跑与 `quarto render` **待调度方实跑**。

## 意图

- 在方向 A 第 2 章（A2）把 A1 的最小闭环升级为工程化 RAG：解析清洗、切分策略、SQLite（标准库
  `sqlite3`）存储、BM25+向量双路召回、RRF 候选池、规则重排、标准检索四指标与 A1 并列口径、
  回答/引用指标的规则占位、引用治理与延迟/成本口径。
- 数据只读复用 A1：60 篇 `KB0001–KB0060`、30 条 `RQ0001–RQ0030`（`gen_seed=3001`、
  `split_seed=3002`）；全部 60 篇入索引，评测只按 `RQ.split`（dev 20 / test 10），test 只评一次。
- 本章三簇：C-A2-1 解析清洗与切分、C-A2-2 混合检索与重排、C-A2-3 RAG 评测与治理。

## 改动

- 初次起草新增：`book/track-a/02-rag-engineering.qmd`、`code/shiguang/track-a/a02/`、
  `book/track-a/assets/images/a02/`（2 张浅/深成对 SVG）；`book/track-a/_quarto.yml` 加
  `02-rag-engineering.qmd`；`GLOSSARY.md` 补 `Recall@K（文档级标准口径）` 与 A2 术语。
- 第 1 轮审核修改（本轮）：
  - `book/track-a/_quarto-publish.yml`：`chapters` 补 `02-rag-engineering.qmd`（A2 入册、可渲染/发布）。
  - `book/track-a/02-rag-engineering.qmd`：
    - 前置：第 20 章改为“数据清洗/去重”，新增第 28 章“数据质量与数据卡”；建议回读补第 51 章（P50/P95）。
    - §1：运营例句改为 A1 BC3 的真实口语 query“冷静期有多长？”，并补“候选池”“P95”首次定义。
    - §2/§3/§4/§5/§6：工具层补官方链接（PyMuPDF/pdfplumber/Unstructured/Tesseract/RapidOCR、
      sqlite-vec/Chroma/SQLAlchemy/PostgreSQL/pgvector、SQLite FTS5）；补首次出现的术语定义
      （阅读顺序、页眉页脚、unigram/bigram 覆盖）。
    - §3：修正 BC2 事实（`KB0018` 不在 top-3，命中碎片是 `KB0049#c02`/`KB0049#c03` 等）；
      如实说明三策略在本数据同读数、重排开关有变化（不再承诺“反面基线能看到差异”）。
    - §4：重排特征改为四项互不相同：unigram 覆盖率、bigram 覆盖率、池内 BM25、块长度惩罚。
    - §5：切片组名改为 `faq` / `faq+policy` / `product`，`a1=<0.0/1.0>`；补评测表模板与
      `python main.py cases` 示例；说明 A1 专用口径与 A1 已记读数的差异原因。
    - §6：冲突处理补说明（本数据全 `v1`，正常 `ask` 不触发，`cases` 构造示例演示）。
    - 必做 5/6：改为如实记录三策略同读数、用 `python main.py cases` 输出四组构造示例。
  - 代码与文档：
    - `rerank.py`：`coverage` 从“与 `lexical` 相同的 unigram 覆盖”改为 **bigram 覆盖**，成为独立特征。
    - 新增 `demo.py` + `main.py cases`：四组构造示例（有引用回答/不可答拒答/版本冲突/回答引用指标规则占位）；
      正常 `ask` 的 `versions` 行为不变（本数据全 `v1`，冲突分支只由 `cases` 构造触发）。
    - `README.md`/`DATA_CARD.md`/`CHECKLIST.md`/`data.py`/`parse.py`：读者侧去掉内部出处
      （`§6.31`/`§6.1`/`§3.1`/`§6.28`/`docs/case-shiguang.md`/`任务书`/`裁决`/`INQ` 等）；
      README 同步重排四项特征、`cases` 命令、切片组名、`a1=0.0/1.0`。
    - `RUNS.md`：补切分策略同读数的说明、与 A1 读数的差异原因、`test 只评一次记录`（含新一轮说明）、
      本轮修改后“待调度方实跑回填”标记。
    - `tests/test_a02.py`：新增 `rerank` 四特征独立（bigram）、切片组名、`cases` 覆盖等测试（原 11 个 + 新增 4 个）。
  - `.github/workflows/track-a.yml`：安装 `a02/requirements.txt` 并新增“Lint, compile, test A2”步骤。
  - `GLOSSARY.md`：补 A2 术语（文档解析与清洗、页眉页脚、阅读顺序、两阶段检索、候选池、
    Faithfulness、Answer Relevance、Context Precision、Context Recall、吞吐、稀疏/稠密检索）。
- 第 2 轮试读修改（本轮）：
  - `chunk.py`：`_structure_spans` 不再对超长结构单元调用 `_hard_split`，`chunk_max_chars` 对
    “问+答”“规则+来源”成为软上限（小上限时也不会出现以 `问：` 开头却没有 `答：` 的块）。
  - `main.py`：`chunk`/`index`/`ask`/`eval`/`bench` 统一接受 `--strategy`；不传时 `_resolve_strategy`
    返回 None、由 `build_index` 读取 `config.json` 的 `chunk_strategy`；`chunk` 的 `--strategy` 默认从
    固定 `structure` 改为 `None`；`index` 打印当前 `strategy`。
  - `tests/test_a02.py`：新增 `structure` 小上限不硬切 FAQ/规则单元、CLI 策略优先级测试，并断言
    CASE-1 引用为 `[KB0049#c01]`。
  - `02-rag-engineering.qmd`：
    - §1：开场“冷静期有多长？”注明是纯语义改写、A2 字面向量+BM25 仍命中不了的 BC3 遗留。
    - §3：写清 `--strategy` 优先、未传读 config；`chunk_max_chars` 对结构单元是软上限；数据描述改为
      “平均 40.9 字（最短 22、最长 84，均小于 120）”；选做 2 补“派生较长多段夹具用于切分对照”。
    - §5：切片组名改为 `faq`（本数据中为商品 FAQ，如 RQ0003/0004/0005）、`faq+policy`（政策规则+政策 FAQ）；
      NDCG@K 补 `DCG = Σ rel_i / log2(i+1)` 与手算小例；`claim 级` 补一句定义。
    - 产出物加 `demo.py`；CASE-1 示例引用改为实际 `[KB0049#c01]`。
  - `README.md`：写清 `--strategy` 优先级与 `index --strategy`；`structure` 软上限；数据尺寸改为
    “平均 40.9 字（最短 22、最长 84）”；验证状态改为面向读者的“读数来自当前代码之前的版本，待回填”。
  - `RUNS.md`：补第 2 轮修改后“待调度方实跑回填”说明；数据尺寸措辞同步。

## 我跑了什么

- 第 2 轮编辑环境未能执行 `python`/`pytest`/`ruff`/`quarto`，下列均为**待调度方实跑**：
  `python main.py data/parse/chunk/index/ask/eval --split dev/eval --split test/compare/bench/cases`、
  `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、
  `quarto render book/track-a`、CI `track-a.yml`。
- 第 1 轮（修改前代码）调度方实跑记录见 `RUNS.md`：dev 标准四指标 `0.775/0.4/0.9/0.7993`、
  `a1_recall@3=0.9`；test 只评一次 `0.85/0.4667/1.0/0.8839`、`a1_recall@3=1.0`；
  `pytest 11 passed`；ruff/format/compileall 通过。

## 我查了什么（作者记录）

- 对照 A1 第 230/241 行：BC2 中 `KB0018 在 top-3=False`，实际命中碎片是 `KB0049#c02`、`KB0049#c03`；
  本轮正文已同步。
- 对照 `metrics.slice_by_doc_type`：组名 `faq`、`faq+policy`、`product`（`sorted()` 组合），无 `policy` 单组；
  `main.py` 打印 `a1={row['a1_recall_at_k']}` 为 `0.0`/`1.0`。
- 对照 `rerank.py`：原 `lexical` 与 `coverage` 公式相同（`overlap / len(query_set)`）；改为
  `coverage` = 查询 bigram 覆盖率，四个特征互不相同。
- 对照 A1 `RUNS.md` 与 A2 `RUNS.md`：A1 dev `0.7/0.6667`、test `1.0/0.8667`；A2（修改前）dev
  `a1_recall@3=0.9`、`mrr=0.9`，test `1.0/1.0`；差异来自链路不同（混合检索+重排），已写入 RUNS 与正文。
- 对照 `book/foundation-upper/20-pandas.qmd:545`：第 20 章明说不展开数据卡；数据卡在第 28 章；
  本轮前置已拆成第 20 章（数据清洗/去重）+ 第 28 章（数据质量与数据卡）。

## 发现

- A2 未进 `_quarto-publish.yml` 的 `chapters`，本轮已补；`_quarto.yml` 已在初稿阶段补过。
- 三策略在本教学数据（平均 40.9 字）上完全同读数（60 块/平均 40.9 字）；正文与练习已如实改写，
  不再承诺“三策略有差异”，并把 `compare` 的教学价值放在“代码路径/契约”和“重排开关对照”。
- 回答/引用指标原无命令入口，冲突分支在现有命令和测试中未触发；本轮新增 `demo.py` + `cases` 构造示例并补测试。
- 工具层原缺官方链接，本轮在正文补 9 个官方入口。
- 第 2 轮试读发现：`chunk --strategy` 默认写死 `structure` 且 `index`/`ask`/`eval` 不读它，与正文“改 config
  看指标”矛盾；`_structure_spans` 对超长结构单元仍硬切，与“不拆”冲突；CASE-1 示例引用与实跑
  `[KB0049#c01]` 不一致；开场“冷静期”实跑仍拒答；`faq` 切片实为商品 FAQ；数据尺寸措辞与
  `min_len=22/max_len=84` 不符。以上本轮已逐一修正。

## 结论

- 第 4 轮主编审核与读者试读均通过；正文 8256 字（≤8300），`preflight` 通过，写作会话已冻结收尾（`stage=done`）。
- 调度方最终实跑：`pytest` 16 passed；`ruff check`、`ruff format --check`（19 files）、`compileall` 通过；`main.py data/parse/chunk/index/ask/cases/eval/compare/bench` 正常；`quarto render book/track-a` 通过（`_book/02-rag-engineering.html` 生成）。
- 未验证项保留：sqlite-vec/Chroma 真实安装、真实嵌入/cross-encoder/LLM judge、真实 PDF/OCR、macOS/Linux/CI、浏览器深浅图/Mermaid 目检。详见 `RUNS.md`。

## 残余风险

- `rerank.py` 的 bigram 覆盖改动、`chunk.py` 的软上限改动、`main.py` 的 `--strategy` 一致化都会影响
  `compare`/`eval`/`bench` 读数；若 dev/test 读数变化，需按“新一轮”回填 `RUNS.md`（不覆盖第 1 轮 test
  记录）并重读正文占位句。
- 字数在补充官方链接、术语定义、`cases` 示例、表格模板与 DCG 公式后可能接近/超过 8,300 上限，需调度方用
  `scripts/count_cjk.py` 复核，超限先压重复解释不压练习与验收。
- 本教学数据上切分策略无差异，读者若期待“三策略对比有变化”可能失望；正文已说明。
- 本数据全 `v1`，`conflict=True` 只在 `cases` 构造示例中触发；真实多版本数据行为未验证。
- 小 `chunk_max_chars` 下结构单元会超过上限（软上限行为），正文与 README 已写明，但读者若只看“max_chars”名字可能误解。
