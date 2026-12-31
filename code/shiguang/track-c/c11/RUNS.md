# C11 运行记录

> 2026-12-28 调度方最终实跑（第 5 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c11/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 21 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 已格式化 / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 11` | 通过（8168 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/11-advanced-distributed-training.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 本回合修过的问题

- 起草后正文 8657 字超限，压到 8297；第 1 轮主编 P0：通信占比两套定义、TP 次数假设与夹具矛盾、异步 checkpoint 口径；改稿后又膨胀到 8715，再按 `preflight` 压回 8164/8168，5 轮双审通过。
- 两次手动 step 并发造成重复 revise（均成功，最终已以 8168 收尾）；看门狗挂起问题已通过重启/手动补跑绕过。

## 2026-12-29 真实 GPU 平台实跑（调度方）

在 `SJFD01-ian` 用 GPU0+GPU1（每卡 ≤24 GiB、`nice -n 19`、短任务，跑完清理）执行 `torchrun --standalone --nproc_per_node=2 c11_nccl_2gpu.py`。

| 项目 | 读数 |
|---|---|
| 后端 / world_size | NCCL 2.30.7 / 2（两张 NVIDIA H20-3e） |
| 4 MiB float32 allreduce | sum_ok=true；0.033 ms；约 254.4 GB/s |
| 每卡最大分配 | 24.0 MiB（进程级上限已按 24 GiB 设置） |

边界：只验证了同机双卡 NCCL allreduce；真实多机、容错恢复与大模型训练吞吐仍属 L3。

## 未验证

真实多机多卡通信/容错/调度平台（L3 地图；同机 2 卡 NCCL 探针见上）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
