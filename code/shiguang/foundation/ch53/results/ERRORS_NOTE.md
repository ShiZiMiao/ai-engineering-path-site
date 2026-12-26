# `errors.csv` 说明（旧字段）

当前 `results/errors.csv` 是旧版 `error_rows` 输出，只有 `score`（top-1 分），没有 `query_category`、`top1_category`、`top1_score`、`correct_best_score`、`correct_rank` 等字段。

新版 `evaluate.py` 已补这些字段，并默认导出全部 top-1 错例（`limit=0`）。复跑 `python main.py eval` 会覆盖本文件；复跑前不要把旧文件用于“分数接近正确族”的分析。
