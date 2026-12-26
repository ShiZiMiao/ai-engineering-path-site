# 第 54 章 向量检索与 Rerank：实验代码

本目录用 NumPy + 第 53 章的小双塔，演示“精确检索 → ANN/IVF → BM25/稠密/RRF → 成对特征重排”的最小闭环。代码是教学实现，不是生产检索引擎。

- 商品语料复用案例圣经 `docs/case-shiguang.md` §6.21（第 53 章教学数据）的 400 条合成商品 / 100 族；不新增商品事实。
- ANN 实验用 50,000×128 的**无商品语义**合成向量，只测重合率/延迟/内存。
- 混合检索：BM25（字符二元组 + 字母数字 token）+ 第 53 章 64 维句向量 + RRF。
- 重排：7 个成对特征 + 逻辑回归；正文称“成对特征重排器 / LTR 小模型”，不叫 cross-encoder。
- 不实现 RAG、文档解析/切分、拼上下文、LLM 回答；这些在方向 A。

## 文件

```text
ch18/
├── data.py          # 读取第 53 章 CSV；族级 60/20/20 切分；50k×128 合成向量
├── embed.py         # 读取第 53 章 model.pt；hash 降级仅 --smoke
├── ann.py           # 精确 top-k；IVF 构建/查询；ANN 重合率；延迟
├── bm25.py          # 字符二元组 + 字母数字 token；倒排索引；BM25
├── hybrid.py        # BM25/稠密/RRF；过滤前后对照
├── rerank.py        # 成对特征重排器（7 特征 + 逻辑回归）
├── metrics.py       # Recall@k、MRR、二值 nDCG@k、ANN 重合率、百分位数
├── main.py          # prepare/ann/hybrid/rerank/all --smoke
├── configs/retrieval.json
├── tests/
├── results/         # 运行时生成；results/smoke/ 为 smoke 输出
├── DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
└── requirements.txt / pyproject.toml
```

## 安装（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/foundation/ch54
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 先准备第 53 章产物

主路径只读第 53 章的 `data/listings.csv` 与 `results/model.pt`，**不 import 第 53 章代码**。如果缺文件，先跑：

```powershell
cd ../ch53
python main.py data
python main.py train
cd ../ch18
python main.py prepare
```

`prepare` 默认 `../ch53`，可用 `--ch17-dir` 覆盖。它会校验 400 条数据行、100 族、60/20/20 切分、`embed_dim=64`、checkpoint 三键；缺失或 shape 不符时非零退出，并打印上面的命令。不要用 `train --smoke` 的 checkpoint 冒充主路径。

## 运行

```powershell
python main.py prepare        # 读第 53 章产物，编码 400 条，写 results/embeddings.npy
python main.py ann            # 精确 vs IVF；写 results/ann.csv
python main.py hybrid         # BM25/稠密/RRF；写 results/hybrid.csv、hybrid_per_query.csv、filter.csv
python main.py rerank         # 训练/评估成对特征重排器；写 results/rerank.csv 等
python main.py all --smoke    # hash 降级；只写 results/smoke/，打印 SMOKE 横幅
python -m pytest
```

`all --smoke` 不需要 `model.pt`，但仍需要第 53 章 `data/listings.csv`（400 条数据行）。hash 降级只用于 CI/快速自检，**不得进正文/图表/验收**。

## 预期输出（结构固定；数值以本机复跑为准）

`prepare`：

```text
listings=400 families=100 encoder=ch17-mean-pool
splits=train:240 val:80 test:80 shape=(400, 64)
```

`ann`：

```text
n=50000 dim=128 clusters=64 queries=200 nlist=100 k=10
build_seconds=<本机复跑> total_mb=<本机复跑> overhead_kb=<本机复跑> exact_median_ms=<本机复跑>
nprobe,scanned,ann_recall@10,median_ms,p95_ms,speedup
1,<...>,<...>,<...>,<...>,<...>
...
```

`hybrid`：

```text
rrf_k=<本机复跑> val_mrr_by_k=10:<...> 60:<...> 100:<...>
method,queries,recall@1,recall@5,recall@10,mrr,ndcg@10
bm25,80,<...>,<...>,<...>,<...>,<...>
dense,80,<...>,<...>,<...>,<...>,<...>
hybrid,80,<...>,<...>,<...>,<...>,<...>
```

`rerank`：

```text
rrf_k=<...> best_l2=<...> val_mrr=<...> epochs=300
method,queries,recall@1,recall@5,recall@10,mrr,ndcg@10
hybrid_no_rerank,80,<...>,<...>,<...>,<...>,<...>
pairwise_feature_rerank,80,<...>,<...>,<...>,<...>,<...>
oracle_recall@50=<...> rerank_median_ms=<...> rerank_p95_ms=<...>
```

## 数据边界

- 400 条商品是第 53 章合成教学数据；50,000 条 ANN 向量无商品语义。
- 400 条语料 / 80 条 test 查询 / 399 条候选（排除自身）；与第 53 章的 79 候选池不同，Recall@k 不直接比较。
- `results/*.csv` 的 `candidate_pool` 记 399（排除自身）；第 53 章 `eval.json` 的 80 是含自身的池大小，差 1 是口径。
- 64 维 = 句向量/重排特征；128 维 = ANN 合成向量；768 维只出现在第 53 章百万级算术示例。
- 64 个生成高斯簇不等于 IVF 的 `nlist=100`。
- 不做百万级实测；不写平台价格/规模/真实商品。

## 未验证项

- 数据实验已于 2026-12-15 本机实跑，读数见 `RUNS.md`；工程门（ruff/format/compileall/pytest/CI）待调度方实跑。
- macOS/Linux 命令、真实 ANN 库对照（L3）未验证。
- CI workflow 需在交付时确认真实存在并通过。
