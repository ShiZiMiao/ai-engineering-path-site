# C7 运行记录

> 2026-12-28 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c07/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 17 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 13 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 7` | 通过（7822 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/07-distributed-training-basics.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 2026-12-29 真实 GPU 平台实跑（调度方）

在 `SJFD01-ian` 上按资源表执行：仅 GPU0/GPU1、各 ≤24 GiB（`set_per_process_memory_fraction`）、`nice -n 19`、短任务，跑完已停止进程并清理临时目录。

| 命令（均在 `/home/ian/shiguang/gpu-probes`，`CUDA_VISIBLE_DEVICES=0`） | 结果 |
|---|---|
| `python gpu0_check.py` | torch 2.15.0+cu132、CUDA True；NVIDIA H20-3e，总显存 140.1 GiB、运行前可用 29.3 GiB；24 GiB 上限在 23.5 GiB 触发 OOM 约束；1024×1024 fp16 matmul 成功 |
| `python c07_gpu_budget.py` | 24 GiB cap fraction=0.1713；1024×1024 fp16 矩阵乘 20 次 0.1868 s（约 229.9 GFLOPS）；最大分配 0.039 GiB。仅作 GPU 信息/预算核对，真实多卡训练仍属 L3 |

## 未验证

真实多机多卡/NCCL/DeepSpeed/ZeRO 大规模训练（L3 地图；2 卡 NCCL 通信探针见 C11 RUNS）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
