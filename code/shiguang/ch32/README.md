# 第 32 章：无监督学习

本目录是《AI 工程之路》基础·上第 32 章的示例代码。它使用一份运行时生成的
600 行合成买家行为表，演示 KMeans、PCA/SVD、t-SNE、簇画像与距离型异常检测。
数据不是平台真实行为；生成口径见 `DATA_NOTES.md`。

## 文件

- `data.py`：600 行生成器、4 个生成组、12 个注入异常 + 3 个正常极端、6 行手算表；
- `features.py`：7 列特征、z-score、数据字典；
- `kmeans.py`：从零 KMeans（assign/update/inertia）、sklearn 对照、L3 k-means++；
- `evaluate.py`：k=2..8 的 inertia/轮廓系数、seed/子样本 ARI；
- `pca.py`：z-score 后 SVD = PCA、载荷、解释方差、L3 重构误差；
- `tsne.py`：t-SNE 二维可视化（只用于看图）；
- `profile.py`：簇规模、中位数、top 特征；
- `anomaly.py`：到最近质心距离、top share、注入检查、L3 对照；
- `compare.py`：不缩放 vs 缩放；
- `report.py`：一页报告模板；
- `main.py`：命令行入口；
- `make_figures.py`：4 组 light/dark SVG；
- `practice.py`：6 个必做 TODO + 3 个 L3 TODO；
- `tests/`：数据/KMeans/PCA/评估/异常/练习。

## 安装

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## L1：先看数据，再跑 KMeans/PCA

下面的 `--k 4` 只是示例；先跑 `elbow`/`stability`，选定 k 后再替换。

```powershell
python main.py data
python main.py demo_kmeans
python main.py elbow
python main.py stability --k 4
python main.py kmeans --k 4
python main.py raw_vs_scaled --k 4
python main.py pca
python main.py compare --k 4
python main.py check
```

`data` 打印 `(600, 8)`、injected 12 / normal extremes 3、7 个特征的描述统计与前 3 行，不打印隐藏组标签；
`demo_kmeans` 是可手算的 6 行小表；`elbow` 给 k=2..8 的 inertia 与轮廓系数；
`stability` 给 seed/子样本 ARI；`kmeans` 的 `--k` 必须显式给，不要默认 4 是标准答案。

## L2：画像、异常、报告

```powershell
python main.py tsne --perplexity 10 --plot --k 4
python main.py tsne --perplexity 30 --plot --k 4
python main.py tsne --variants --plot --k 4
python main.py tsne --subset 300 --plot --k 4
python main.py profile --k 4
python main.py anomaly --k 4 --share 0.02 --top 20
python main.py report --k 4
```

`tsne` 只看邻域团块，不用于选 k；`--plot` 保存 `exports/tsne_p<perplexity>_s<seed>.png`，`--variants --plot` 为每组 perplexity/seed 各存一张；`--subset` 会在文件名加 `_n<行数>`，是机器慢时的降级路线（只用于看图，不用于选 k）；
`anomaly` 的 P/R 是 in-sample 构造检查，不是泛化指标；KMeans 在全量（含注入异常）上拟合，异常可能自成一簇，距离法会漏报。

## L3（可跳过）

```powershell
python main.py kmeanspp --k 4
python main.py recon_anomaly --k 4 --components 2
python main.py isolation --k 4 --share 0.02
```

## 图与测试

```powershell
python make_figures.py
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

## 数据口径

- 600 行，`U0001`–`U0600`，`seed=2032`，90 天教学窗口；不生成日期列、不做时间趋势；
- 7 个行为特征：`orders_90d`、`gmv_90d`、`views_90d`、`active_days_90d`、
  `days_since_last_active`、`return_rate`、`category_count`；
- 4 个生成组只是生成装置（注入前 30/20/30/20；注入覆盖 15 行后组计数会变），不是标准答案；正文跑 k=2..8 再选；
- 12 个注入异常（2%）+ 3 个正常极端，都在 600 行内，注入不改变总行数；
- 隐藏标签（`latent_group`、`is_injected_outlier`、`outlier_type`、`is_normal_extreme`）
  只在最后的构造检查里用，不进特征、不参与拟合/选 k/定阈值；
- 只覆盖买家侧；`orders_90d`/`gmv_90d` 由生成器直接生成，不是从订单表聚合；
- 合成教学数据，不是平台真实行为/规模；不用于 P1；无 PII。

## 边界

- 不做推荐系统/排序/投放；不做风控策略、处置、反作弊、封号；
- 异常≠错误≠欺诈；分群不是用户事实，不能用于个人决策；
- UMAP/DBSCAN/HDBSCAN 只点名，不跑；
- `IsolationForest` 只在 L3/选做，`contamination=0.02` 是假设，不是真实污染率。
