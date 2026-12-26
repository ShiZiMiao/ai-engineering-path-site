# A1 数据卡

## 基本信息

| 项 | 内容 |
|---|---|
| 名称 | A1 RAG 教学文档集（拾光集市客服知识库） |
| 来源 | `code/shiguang/track-a/a01/data.py` 运行时生成；`gen_seed=3001`；`source=synthetic` |
| 规模/字段 | 60 篇 `KB0001–KB0060`：`doc_id,title,body,doc_type,source_ref,version,license,split`；`doc_type` = `product`/`policy`/`faq`；`source_ref` 取“商品 SP001–SP008”或“退换货规则” |
| 切分 | 文档按 60/20/20 = 36/12/12；`split_seed=3002`；同一文档不跨 split |
| gold | 30 条查询 `RQ0001–RQ0030`：`query_id,query,gold_doc_ids,answer_span,split`；dev 20 / test 10；test 只评一次 |
| 用途 | A1 文档→切分→嵌入→检索→拼上下文→回答；Recall@3/MRR；4 个 badcase 链路 |
| 不适用 | 不是平台真实知识库/政策；不是生产 RAG；不是 P4 最终 eval；不是模型能力榜单 |
| 许可/隐私 | 合成数据；`license=教学示例`；无第三方许可；无真实个人信息 |
| 维护 | `python main.py data` 复跑；计数以 `summary.json` 为准 |

## 索引与评测 split（与 README 一致）

- **全部 60 篇 KB 入检索索引**；`KB.split` 只作元数据/统计，**不作索引过滤**。
- **评测切分只按 `RQ.split`**：dev 20 / test 10；dev 调参，test 只评一次。
- 读数为“本机合成数据读数（合成数据，非平台真实）”；未跑不预填。
- 解析只把正文作为可切分文本；`title` 单独保存，本章不进入切分与索引（测试覆盖）。

## 字段来源与边界

- 商品字段与商品事实沿用课程案例的 8 件商品（SP001–SP008）；不新增字段。
- 政策文档只写 4 条退换货规则：7 天无理由退货；质量问题 15 天内可退换，需检测；
  计时起点以物流签收时间为准；无签收记录时按平台规则兜底。不新增支付/物流/佣金/客服时限规则；正文不出现读者查不到的内部编号。
- 不使用第 60 章客服评测集（40 条合成咨询）当本章查询；`KB`/`RQ` 为 A1 新 ID，新生成、新切分。
- `source_ref` 的取值是读者可读的“商品 SP001–SP008”或“退换货规则”；政策文档正文写规则本身与“来源：退换货规则。”，不含内部编号。
- `answer_span` 只作登记/展示与 gold 校验，A1 评测只用 `gold_doc_ids`，不用 `answer_span` 打分。
- `gen_seed=3001` 为登记值；文档由固定模板确定性生成，随机切分由 `split_seed=3002` 控制。

## 四个 badcase 的构造口径

- badcase 由 `badcases.py` 在运行期构造，**不篡改 `data.py` 的源数据**。
- `BC1` 缺陷在解析；`BC2` 缺陷在切分；`BC3` 缺陷在检索（口语 query 与文档字面不重合）；
  `BC4` 缺陷在回答（检索命中 gold，但缺陷回答把 `问：` 行当答句）。
- 证据以实际命中的 top 块为准（`badcases/report.json`），不拿未命中的文档当证据。
- 回答质量评测留 A2/A12。
