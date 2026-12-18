# RUNS：第 21 章运行记录

> 2026-12-16 本机已跑 data/forward/train/classify/sample/cond/cfg/eval_val/cost，all-null 冒烟已跑；**test、all --smoke 与工程门待调度方实跑**。读数见 `results/`；未跑项标“未验证”，不写成通过。

| 日期 | 命令 | seed | 状态 | 读数/备注 |
|---|---|---|---|---|
| 2026-12-16 | `python main.py data` | 2101 | 已完成 | 24 组合/1,200 图/900-150-150（`results/summary.json`） |
| 2026-12-16 | `python main.py forward` | 2101 | 已完成 | `results/samples/forward.png` |
| 2026-12-16 | `python main.py train` | 2103 | 旧版 full train 已完成；当前默认 `results/train.json`/`artifacts/model.pt` 被 all-null 冒烟覆盖，full train 待复跑 | full train 读数保留在 `results/cost.json` 的 `train` 段：1,200 步/134.05 秒；val_loss 0.047442；参数 319,027；full train 的 `train_history.csv`/`loss_curve.png` 待复跑 |
| 已跑（本机 2026-12-16，退出码 0；分离前未加 `--run-name`） | `python main.py train --all-null --epochs 1 --max-steps 10` | 2103 | all-null 冒烟已跑 | val_loss=0.7127；2.92 秒；生成 1 行 `train_history.csv` 与 `loss_curve.png`；**同时覆盖默认 `artifacts/model.pt`、`results/train.json`**；新 L1 命令用 `--run-name l1` 写 `artifacts/l1`/`results/l1` |
| 2026-12-16 | `python main.py classify` | 2102 | 已完成 | 真实 val 品类/颜色/背景/联合均 1.0000；训练 7.995 秒；**val 无“书”类** |
| 2026-12-16 | `python main.py sample --n 16` | 2107 | 已完成 | `results/samples/unconditional.png` |
| 2026-12-16 | `python main.py cond --prompt "红色的包，白色背景"` | 2107 | 已完成 | `results/samples/conditional.png` |
| 2026-12-16 | `python main.py cfg --scales 0,1,3,5,7,10` | 2107 | 已完成 | `results/samples/cfg.png` |
| 2026-12-16 | `python main.py eval --split val --cfg 1 --steps 200` | 2106 | 已完成 | 3 条 val 提示×16 张；条件聚合 0.3333/0.6458/0.3333/联合 0；无条件 0.3333/0.3333/0.3333/联合 0；`results/eval_val.json` |
| 2026-12-16 | `python main.py eval --split test --cfg 1 --steps 200` | 2106 | 已完成 | n=16；条件 0.3333/0.5000/0.6667/联合 0；无条件 0.3333/0/0.6667/联合 0（`results/eval_test.json`） |
| 2026-12-16 | `python main.py cost --steps 200` | 2107 | 已完成 | DDPM 200：2.448 秒/16 张、0.0122 秒/步、153.02 秒/千张、峰值 RSS 226.5 MB |
| 2026-12-16 | `python main.py cost --steps 20,50,100 --sampler ddim` | 2107 | 已完成（L3） | 0.252/0.680/1.114 秒/16 张；是 DDIM，不能与 DDPM 直接横比 |
| 待跑 | `python main.py all --smoke` | 2103/2102 | 未验证 | `results/smoke/` |

## 待调度方实跑 / 未验证

- 逐 epoch `train_history.csv` 与 `loss_curve.png`：分离前的 all-null 冒烟（1 epoch/10 步）写在默认 `results/`，只说明文件能生成；新 L1 命令写 `results/l1/`；full train 与 L1 300 步的完整曲线待复跑。
- **覆盖范围**：all-null 冒烟覆盖了默认 `artifacts/model.pt`、`results/train.json`、`results/train_history.csv`、`results/loss_curve.png`；`results/samples/*`、`eval_val.json`、`cost.json` 仍是 17:51 旧 full 产物。默认模型现在是 all-null，`sample`（默认）/`cond`/`eval`/`cost` 会被 `load_model` 拒绝，直到 full train 重跑；L1 采样必须用 `sample --run-name l1`。
- `pytest`、`ruff`、`compileall`、`quarto render`、CI：待调度方实跑。
- test、smoke：未跑；test 是唯一未参与选模的留出集，当前结论只到 val。
- macOS/Linux 未验证；Windows 为本机目标环境。
- 真实 GPU、预训练文生图模型、FID/CLIPScore、人类偏好评估未做，也不在本章范围。
- 图 21.2–21.4 为手写 SVG，未在 Quarto 双主题下渲染验证。
