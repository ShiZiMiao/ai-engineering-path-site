# RUNS：第 19 章

> 表 19.2/19.3/19.5 与日志来自 `results/` 的 5 seed 复跑，表 19.4 是 seed 1903；表 19.6 的 clean-only 路径已实跑（test exact 0.2222）；confound 的 3× 版已跑（balanced 1.0 / confound 0.0）。2026-12-23 调度方已复跑 `all --smoke`、`pytest`（13 passed）与工程门（ruff/format/compileall 通过）。

## 环境（按仓库记录，未在本会话复核）

- Windows，Python 3.12.10；`.venv` 内 torch 2.15.0+cpu、numpy 2.5.5、matplotlib 3.11.2。
- CPU-only；无 GPU、无 API key；L1/L2 离线；L3 的 `--encoder vit` 已做 smoke 实跑；SigLIP/预训练 CLIP 仓库未实现。

## 命令与状态

| # | 命令 | 状态 | 预期产物 |
|---|---|---|---|
| 1 | `python main.py data` | 已跑（results/） | `data/`、`data/confound/`、`results/summary.json` |
| 2 | `python main.py train` | 已跑（results/） | `artifacts/model.pt`、`config.json`、`labels.json`、`results/seeds/seed_1903/` |
| 3 | `python main.py train --seeds 1903,1904,1905,1906,1907` | 已跑（results/） | `results/seeds/seed_*/`、`results/train_log.csv`（train/val loss） |
| 4 | `python main.py zeroshot --all-seeds` | 已跑（results/） | `zeroshot.csv`、`zeroshot_by_combo.csv`、`zeroshot_range.csv`、`zeroshot_predictions.csv` |
| 5 | `python main.py attrs --all-seeds --head zero` | 已跑（results/） | `attrs_zero.csv`、`attrs_zero_confusion_<seed>.json` |
| 6 | `python main.py attrs --all-seeds --head linear` | 已跑（results/） | `attrs_linear.csv`、`attrs_linear_by_size.csv` |
| 7 | `python main.py confound` | 已跑（3×，balanced 1.0 / confound 0.0） | `results/confound.json`、`results/confound_model/` |
| 8 | `python main.py ocr` | 已跑（clean-only，test 0.2222） | `results/ocr.json`、`results/ocr_predictions.csv` |
| 9 | `python main.py all --smoke` | 已跑（2026-12-23） | `results/smoke/`；exit 0 |
| 10 | `ruff check .` / `ruff format --check .` / `python -m compileall -q .` / `python -m pytest` | 通过（2026-12-23） | 13 passed；All checks passed；17 files already formatted；compile-ok |
| 11 | `python main.py data --smoke` + `python main.py train --smoke --encoder vit`（L3 ViT 路径） | 已跑（2026-12-23） | seed=1903 encoder=vit final_loss=2.862197 val_loss=2.487627 |

## 回填表

| seed | train loss | val loss | image→text R@1 | R@5 | text→image R@1 | R@5 | 零样本 joint | 线性探测 joint |
|---|---|---|---|---|---|---|---|---|
| 1903 | 0.995624 | 2.857658 | 0.6667 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 0.7667 |
| 1904 | 1.059860 | 2.848747 | 0.6833 | 0.9833 | 1.0000 | 1.0000 | 0.6833 | 1.0000 |
| 1905 | 1.098396 | 2.799904 | 0.8667 | 1.0000 | 1.0000 | 1.0000 | 0.8667 | 1.0000 |
| 1906 | 1.063566 | 2.867095 | 0.6667 | 1.0000 | 1.0000 | 1.0000 | 0.6667 | 1.0000 |
| 1907 | 0.891818 | 2.928156 | 0.9833 | 1.0000 | 1.0000 | 1.0000 | 0.9833 | 1.0000 |
| 范围 | 0.891818–1.098396 | 2.799904–2.928156 | 0.6667–0.9833 | 0.9833–1.0000 | 1.0000 | 1.0000 | 0.6667–0.9833 | 0.7667–1.0000 |

- 单 seed 训练+评估耗时：未单独记录；5 seed 训练合计约 4 分钟（2026-12-15 本机实测）。
- `data/train/eval` 全流程耗时：约 6 分钟（2026-12-15 本机实测，目标 ≤15 分钟）。
- OCR test 18 张 exact match：clean-only 已跑，0.2222；分组读数见表 19.6/`results/ocr.json`。
- confound 红色非键盘 test 读数：3× 版已跑，balanced 1.0 / confound 0.0（单次消融，不做显著性）。
- 如果超时：先缩图 64→48 或 embed_dim 64→32，记录调整；不减 seed。

## 边界

- 本文件不写任何“已通过”；表 19.6 clean-only 与 confound 3× 已跑，工程门待调度方。
- 读数只对本章 480 张合成图/60 张 test/18 张 OCR test 成立，不外推真实 CLIP/VLM/OCR。
