# RUNS：第 18 章实验记录

> 数据实验于 2026-12-15 本机实跑；工程门（`ruff`/`format`/`compileall`/`pytest`/`quarto`/CI）待调度方实跑。表 18.2/18.4/18.5 已按 `results/*.csv` 回填；重排已按统一 BM25 重跑。不要用 smoke 数字替代。

## 环境

- OS：Windows；Python 3.12（第 17 章环境）。
- 依赖：`requirements.txt`（torch 2.15.0+cpu、numpy 2.2.6、pytest、ruff）；实际 NumPy/BLAS 版本以调度方环境为准。
- 第 17 章产物：`data/listings.csv`（401 行含表头 = 400 条数据行）；`results/model.pt`（109,211 B，`state_dict`/`vocab`/`config` 三键，`embed_dim=64`，vocab 398）。
- 第 17 章产物 git commit/hash：待调度方补 `git rev-parse HEAD`；文件大小与 shape 见 `results/summary.json`。

## 命令与状态

| 命令 | 状态 | 备注 |
|---|---|---|
| `python main.py prepare` | 已产出 | `summary.json`：400/100，240/80/80，shape (400, 64)，encoder=ch17-mean-pool |
| `python main.py ann` | 已产出 | `results/ann.csv`；50k×128，nlist=100，k=10 |
| `python main.py hybrid` | 已产出 | `results/hybrid.csv`、`hybrid_per_query.csv`、`filter.csv` |
| `python main.py rerank` | 已跑（本机 2026-12-15，退出码 0） | 统一 BM25 特征尺度后执行；写 `results/rerank.csv`、特征、错例、消融 |
| `python main.py all --smoke` | 待调度方实跑 | hash 降级；只写 `results/smoke/` |
| `python -m pytest` | 待调度方实跑 | 依赖第 17 章数据 |
| `ruff check .` | 待调度方实跑 | — |
| `ruff format --check .` | 待调度方实跑 | — |
| `python -m compileall -q .` | 待调度方实跑 | — |

## 读数

> ANN/混合读数可直接复跑；重排已按 train-fit 的同一套 BM25 IDF/avgdl 重跑，表 18.5、消融与权重见下。

### ANN（`results/ann.csv`）

构建 `build_seconds=0.391`，总内存 `25.9 MB`（含原始向量），索引额外开销 `251.2 KB`，精确检索中位 `1.039 ms`。

| nprobe | scanned_fraction | ann_recall@10 | median_ms | p95_ms | speedup_median |
|---:|---:|---:|---:|---:|---:|
| 1 | 0.0140 | 0.8615 | 0.130 | 0.257 | 7.97 |
| 5 | 0.0532 | 0.9980 | 0.840 | 1.552 | 1.24 |
| 10 | 0.0999 | 1.0000 | 1.485 | 2.323 | 0.70 |
| 20 | 0.1994 | 1.0000 | 2.530 | 3.584 | 0.41 |
| 50 | 0.4908 | 1.0000 | 6.325 | 10.431 | 0.16 |
| 100 | 1.0000 | 1.0000 | 14.576 | 22.339 | 0.07 |

### 混合（`results/hybrid.csv`）

`rrf_k=60`；val MRR 扫描：`10:0.2405 60:0.2472 100:0.2471`。

| method | R@1 | R@5 | R@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|---:|
| bm25 | 0.0750 | 0.4375 | 0.6250 | 0.2441 | 0.1999 |
| dense | 0.1125 | 0.3250 | 0.5000 | 0.2246 | 0.1281 |
| hybrid | 0.1125 | 0.4375 | 0.6250 | 0.2730 | 0.1937 |

过滤（品类=数码，20 条查询）：前过滤 50/50、R@5 0.600；后过滤均值 34.05、最少 21、R@5 0.550。

### 重排（`results/rerank.csv`）

统一 BM25 特征尺度后已于 2026-12-15 本机重跑 `python main.py rerank`（退出码 0），下表与特征权重、消融均为新读数：

| method | R@1 | R@5 | R@10 | MRR | nDCG@10 |
|---|---:|---:|---:|---:|---:|
| hybrid_no_rerank | 0.1125 | 0.4375 | 0.6250 | 0.2730 | 0.1937 |
| pairwise_feature_rerank | 0.4250 | 0.6375 | 0.8375 | 0.5376 | 0.3504 |

`best_l2=0.0`、`oracle_recall@50=0.9625`、重排 median 18.05 ms / P95 25.38 ms。特征权重：bias -0.5614；dense_cosine 0.5799；bm25 0.3491；char_bigram_jaccard -1.1692；model_token_match 0.5874；category_match 1.3894；condition_match -0.2847；length_ratio -0.0661。消融（val，去掉 category_match）：R@1 0.2750、R@5 0.4875、R@10 0.6125、MRR 0.3795、nDCG@10 0.2222。

## 备注

- `candidate_pool` 按排除自身记 399；第 17 章 `eval.json` 的 80 是含自身池大小，差 1 是口径。
- nDCG@10 累加所有同族相关项；test 每查询 3 个同族正样本，IDCG@10≈2.131，不是 1。
- 本机读数只作教学对照；ANN 延迟有 ±30% 抖动，80 条 test 不报显著性。
- 若某项读数不支持“混合/重排更好”，按实写；不要补一个“看起来合理”的数。
