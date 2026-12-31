# 运行记录（P2 小 GPT）

> 状态：**主训练与 300 步对照已由调度方本机实跑（2026-12-14，CPU）**；150 步与
> 4 层对比未跑，写“未跑”，不写计划值。读数抄自 `runs/<run_id>/run.json`。

| run_id | command | seed | config | train_loss | val_loss | val_ppl | grad_norm | duration_s | checkpoint | 备注 |
|---|---|---|---|---:|---|---:|---:|---:|---:|---:|---|---|
| 未跑 | `python main.py train --config configs/p2_small.json --steps 150` | 42 | `configs/p2_small.json` | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | — | L1 小步训练 |
| 20261214-215553 | `python main.py train --config configs/p2_small.json --steps 800` | 42 | `configs/p2_small.json` | 0.8714 | 0.8855 | 2.42 | 0.340 | 342 | `runs/20261214-215553/model.pt` | L2 主训练 |
| cmp300 | `python main.py train --config configs/p2_small.json --steps 300` | 42 | `configs/p2_small.json` | 0.9423 | 1.0131 | 2.75 | 0.493 | 见 run.json | `runs/cmp300/model.pt` | 300 步短跑对照 |
| 未跑 | `python main.py train --config configs/p2_cmp.json --steps 600` | 42 | `configs/p2_cmp.json` | 未跑 | 未跑 | 未跑 | 未跑 | 未跑 | — | 4 层 vs 6 层单变量对比 |

> 评测（`python main.py eval --run 20261214-215553`）：train loss 0.8421 / ppl 2.32，
> val loss 0.8855 / ppl 2.42，overfit_gap 0.0433；test 只用一次，读数见 `runs/20261214-215553/eval.json`。

## 每条运行必须记录

- `run_id`、日期、命令、git commit（或“未记录”）；
- seed、data seed、config 路径、tokenizer 路径；
- 模型参数、train sequences、train positions、non-pad tokens、tokens read、steps、batch、seq；
- train/val/test loss 与 ppl、grad norm，test 是否只用了一次；
- checkpoint 路径、耗时、CPU/GPU 环境；
- 待调度方实跑项写“待调度方实跑/未验证”，不写“通过”。
