# A2 数据卡

## 基本信息

| 项 | 内容 |
|---|---|
| 名称 | A2 RAG 工程化（复用 A1 RAG 教学文档集，拾光集市客服知识库） |
| 来源 | 复用 A1 RAG 教学文档集的同一口径；`code/shiguang/track-a/a02/data.py` 按同一生成逻辑自包含重建；`gen_seed=3001`、`split_seed=3002`、`source=synthetic` |
| 规模/字段 | 60 篇 `KB0001–KB0060`：`doc_id,title,body,doc_type,source_ref,version,license,split`；`doc_type` = `product`/`policy`/`faq`；`source_ref` 取“商品 SP001–SP008”或“退换货规则” |
| 切分 | 文档 `KB.split` 按 60/20/20 = 36/12/12（仅元数据/统计，不作索引过滤）；**全部 60 篇 KB 入检索索引**；评测切分只按 `RQ.split`（dev 20 / test 10），test 只评一次 |
| gold | 30 条查询 `RQ0001–RQ0030`：`query_id,query,gold_doc_ids,answer_span,split`；dev 20 / test 10；不新增 gold |
| 用途 | A2 解析清洗、切分策略、SQLite 存储、BM25+向量混合检索、RRF、规则重排、标准检索指标与 A1 并列基线、引用治理、延迟/成本 |
| 不适用 | 不是平台真实知识库/政策；不是生产 RAG；不是 P4 最终 eval；不是模型能力榜单 |
| 许可/隐私 | 合成数据；`license=教学示例`；无第三方许可；无真实个人信息 |
| 维护 | `python main.py data` 复跑；计数以 `data/summary.json` 为准 |

## 不新增数据事实

- A2 **不新增** KB 文档、查询、字段、ID、seed 或 gold；`data.py` 与 A1 数据同口径。
- 不新增平台政策：政策文档只含 4 条退换货规则（7 天无理由退货；质量问题 15 天内可退换，需检测；计时起点以物流签收时间为准；无签收记录时按平台规则兜底）；商品只用 8 件教学商品（SP001–SP008）；不使用基础册第 60 章客服咨询评测集当 RQ。
- 所有读数标“本机合成数据读数（合成数据，非平台真实）”；未跑不预填。

## 结构夹具（测试夹具，不是新增 KB 数据）

- `parse.py` 的 `build_fixtures(docs)` 在**运行期**从现有 KB 正文确定性派生 4 条脏文档夹具：
  `FX-HDR-01`（页眉页脚/页码，基于 KB0018）、`FX-DUP-01`（重复段，KB0018）、
  `FX-TBL-01`（表格行，KB0001）、`FX-COL-01`（双栏 `[L]`/`[R]`，KB0018）。
- 夹具**不写入 `data/kb.jsonl`**、不计数、不当 gold、不进入 RQ；测试断言 KB 仍为 60 篇、
  字段集合不变、索引只覆盖 60 篇、评测 gold 不含夹具。
- 夹具只作测试构造，不是案例事实；真实 PDF/扫描件/OCR 只在正文方法与工具地图讲，实操在 L3。

## 评测口径

- 标准检索指标（文档级，gold = `gold_doc_ids`）：Recall@K、Precision@K、MRR、NDCG@K（二值）。
- A1 专用口径（`a1_recall@k`）：top-K 是否至少命中一个 gold，任一命中记 1；
  **不是标准 IR recall**。A2 并列展示，不改 A1 正文与读数；复算差异标原因，不覆盖 A1 的 `RUNS.md`。
- 回答/引用指标：Faithfulness、Answer Relevance、Context Precision/Recall 仅作
  **规则/字面占位**（定义 + 占位 + 边界），样例为构造示例（`python main.py cases`），不是 LLM-as-judge；
  文档级近似、非 claim 级；不进 test 结果表，不合成单一总分；claim 级留 A12/L3。
