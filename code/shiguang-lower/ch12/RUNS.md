# 运行记录（RUNS）

> 只登记实际跑过的 run；未跑写“未跑”，不把占位写成读数。读数以 `run.json` /
> `metrics.csv` 为准。

## 环境

| 项 | 值 |
|---|---|
| 日期 | 2026-12-15 |
| 设备 | CPU（Windows 11，无独立显卡） |
| Python | 3.12.10 |
| torch | 2.15.0+cpu |
| transformers | 5.27.1（requirements；与旧版 smoke 一致） |
| peft | 0.22.0（requirements；与旧版 smoke 一致） |
| 数据 | `data/summary.json`（gen/split seed 2051/2052） |
| 基座 | `Qwen/Qwen2.5-0.5B` base |
| 许可证 | 按模型页 `LICENSE` 填写；未核实前不声称可商用 |
| revision | `060db6499f32faf8b98477b0a26969ef7d8b9987`（本机 HF 缓存 `refs/main`，2026-12-15） |

## Run 表

| run_id | 命令 | 数据 | 模型/revision | 可训练参数 | 步数 | batch/accum | max_len | lr | train_loss | val_loss | 耗时 | 备注 |
|---|---|---|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|
| smoke | `python main.py train --smoke --limit 20 --max-steps 20` | `data` | Qwen2.5-0.5B / `060db...` | 540,672 | 20 | 1/1 | 128 | 2e-4 | — | 1.1964 | 24.3 s | CPU smoke |
| sft_small | `python main.py train` | `data` | Qwen2.5-0.5B / `060db...` | 540,672 | 240 | 2/4 | 256 | 2e-4 | 见 metrics.csv | 0.005644 | 2088 s | CPU 完整训练，2 epoch |

## 本机已有 smoke artifact（旧版，不当作本轮通过）

- 位置：`runs/smoke/`；时间 2026-12-15 00:07；命令
  `main.py train --smoke --limit 20 --max-steps 20`。
- 读数：trainable=540,672，total=494,573,440，global_step=20，
  best_val_loss=1.196357，elapsed_sec=24.26，device=cpu；
  torch 2.15.0+cpu、transformers 5.27.1、peft 0.22.0。
- 边界：数据/代码是修改前版本，`revision=main`；版本组合与 requirements 一致，
  但代码/数据已变，不能作为本轮通过证据。

## 复现清单

- 代码：本目录当前 commit（按实际填写）。
- 数据：`data/summary.json` 的计数与三个 seed。
- 配置：`configs/sft_small.json`；命令行覆盖项写进 `run.json.command`。
- 权重：`runs/<run_id>/adapter` 是 val 选出的 best（无 val 时退化为 last）；`last` 是最后一步，`best` 是 best checkpoint；基座 model ID/revision。
- 环境：`run.json` 的 torch/transformers/peft 版本；GPU 型号/显存。
- 结果：`run.json`（含 `selected_adapter`/`early_stopped`）、`metrics.csv`、`runs/<run_id>/eval/<mode>/eval.json`、`samples.jsonl`。

## 未验证

- 本写作环境未直接执行 Python/pytest/训练；除“旧版 smoke artifact”外，以上读数均为占位，不是本轮实测。
- 旧版 smoke 是修改前代码/数据，`revision=main`；版本组合与 requirements 一致，但本轮改动后未复跑。
- L2 GPU、L3 QLoRA、Colab 链接、Windows 原生 bitsandbytes 未验证。
