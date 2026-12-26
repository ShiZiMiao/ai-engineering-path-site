# `leak.csv` 说明（旧结果，不可比）

`results/leak.csv` 是旧版 `leak.py` 的输出：family 与 item 各自在自己的 test 池上评估。

- item 级 80 条 test 查询里，有 44 条在 item test 池内没有同族正样本；旧 `metrics_from_embeddings` 把它们按 0 分计入，item 的 R@1/R@5 因此结构性偏低。
- family 与 item 的候选池、正样本数、查询集都不同，**不能**用这份差值证明“泄漏”或“item 虚高”。

新版 `leak.py` 已在同一 family test 池（80 查询、79 候选、3 正样本）上评估两个模型，并分别报告 all/seen 子集；复跑 `python main.py leak --epochs 10` 会覆盖 `results/leak.csv`。复跑前不要把旧文件写进结论或表 17.5。
