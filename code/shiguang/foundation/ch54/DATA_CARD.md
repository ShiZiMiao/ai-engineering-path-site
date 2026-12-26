# 数据卡：第 18 章向量检索与 Rerank 教学数据

## 名称

第 54 章向量检索与 Rerank 教学数据说明。

## 来源

- 商品语料复用案例圣经 `docs/case-shiguang.md` §6.21（第 53 章教学数据）：`code/shiguang/foundation/ch53/data/listings.csv`（401 行含表头 = 400 条数据行），以及 `code/shiguang/foundation/ch53/results/model.pt`（`state_dict`/`vocab`/`config` 三键，`embed_dim=64`）。
- ANN 向量由 `code/shiguang/foundation/ch54/data.py` 运行时生成；`source=synthetic`；不真实抓取、不调用外部模型。
- 不新增商品事实；不设价格；无真实个人信息、真实品牌/型号。

## 规模

| 项 | 数值 |
|---|---|
| 商品 | 400 条，100 族，每族 4 条；4 品类各 25 族；80 主商品族 + 20 配件族 |
| 切分 | 按族 60/20/20 = 240/80/80 条；沿用 `split_seed=1702` |
| 检索 | 语料 400 条；test 80 条查询；候选池 399 条（排除自身）；top-50 |
| ANN | 50,000 × 128 float32（约 25.6 MB）；64 个高斯簇；200 条查询；`k=10`；`nlist=100`；`nprobe ∈ {1,5,10,20,50,100}` |

## 字段

- 商品：`listing_id` / `family_id` / `title` / `desc` / `category` / `condition` / `is_accessory` / `confusable_with`。
- ANN：`vector_id` / `vector` / `cluster_id`（代码内数组，不落 CSV）；无商品语义。

## 对应关系

- 一族 4 条挂牌；test 每条查询在 400 条语料中排除自身，候选 399 条，同族正样本 3 条。
- **399 池与案例圣经 §6.21 的 79 池不同**；两章 Recall@k 不直接比较。
- **64 个生成簇与 IVF 的 `nlist=100` 不是一回事**：前者是数据分布，后者是索引参数。
- 50k 只测 ANN 重合率/延迟/内存，**不测语义相关性**。

## 标签

- `family_id` 只作监督/切分标签；`category`/`condition` 只作元数据与分析；`is_accessory`/`confusable_with` 只作分析。
- 重排特征不得使用 `family_id`、`is_accessory`、`confusable_with`；推理只用文本 + 可用元数据。

## seed

- `split_seed=1702`（复用第 53 章）
- `ann_seed=1801`（ANN 向量生成）
- `query_seed=1802`（ANN 查询）
- `rerank_seed=1803`（重排负例采样/训练）

四个 seed 在本卡、`docs/case-shiguang.md` §6.22 与 `configs/retrieval.json` 三处一致；本卡与 §6.22 的 400/100/60-20-20、399 候选、50k×128/64 簇/200 查询、`nlist=100`、seed 1801/1802/1803 已核对。

## 用途

ANN 重合率/延迟/内存；BM25/稠密/RRF；成对特征重排器；nDCG/MRR（nDCG 只作 L2 二值算例）；过滤与索引生命周期。

## 不适用

平台真实商品/规模；生产检索/选型/跑分/榜单；P1/P3/P4/客服；RAG 回答质量；百万级实测；ANN 向量的语义相关性。

## 许可/隐私

合成数据；`license=教学示例`；无第三方数据许可；无真实个人信息、真实品牌/型号；ANN 向量无语义。

## 维护

`python main.py prepare` 复跑；计数以 `results/summary.json` 为准；换参数/实现要重跑并同步 §6.22、本卡与正文表；本机读数回填 `RUNS.md`，未跑标“未验证”。
