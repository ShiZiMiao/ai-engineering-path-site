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
| gpu_smoke | `python main.py train --config configs/sft_small.json --smoke` | `data` | Qwen2.5-0.5B / `060db...` | 540,672 | 20 | 1/1 | 128 | 2e-4 | — | 1.3141 | 15.33 s | Linux + H20-3e GPU0（2.18 GiB），CUDA 13.2；`USE_HUB_KERNELS=NO` 离线缓存 |
| sft_small_gpu | `python main.py train --config configs/sft_small.json` | `data` | Qwen2.5-0.5B / `060db...` | 540,672 | 240 | 2/4 | 256 | 2e-4 | 见 metrics.csv | 0.0058743 | 157.91 s | Linux + H20-3e GPU0（CUDA `device=cuda`，峰值约 2.18 GiB），240 步，selected_adapter=best |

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

- 2026-12-23 调度方本机（Windows 11，CPU）已复跑 `main.py train --smoke --limit 20 --max-steps 20`（离线缓存，`HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1`）：exit 0，elapsed_sec=20.58，best_val_loss=1.19636，torch 2.15.0+cpu / transformers 5.27.1 / peft 0.22.0；并复跑 `pytest` 23 passed、`ruff check`、`ruff format --check`、`compileall` 通过。
- **L2 GPU 已验证**（2026-12-23，Linux + H20-3e，仅 GPU0）：GPU smoke 15.33 s（best_val_loss=1.3141）；`sft_small` 全量 240 步 157.91 s（best_val_loss=0.0058743，`device=cuda`，peak 约 2.18 GiB）；使用 `CUDA_VISIBLE_DEVICES=0`、nice 19、离线缓存。
- L3 QLoRA：本章仓库未提供 QLoRA 训练实现（正文只讲概念/示意，完整实验在方向册 C），无可执行命令，因此不作为本轮未跑项；Windows 原生 bitsandbytes 未验证（无 NVIDIA GPU Windows 环境）；Colab 无专用 notebook/链接（仅第 1 章/第 39 章的通用平台入口）。
- macOS 未验证（无 macOS 环境；本章未进 macOS CI，因 torch 依赖过重）。
