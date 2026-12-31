# C10 运行记录

> 2026-12-28 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c10/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 21 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 已格式化 / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 10` | 通过（8150 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/10-finetune-alignment.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 2026-12-29 真实 GPU 平台实跑（调度方）

在 `SJFD01-ian` GPU0（≤24 GiB、`nice -n 19`，跑完已停止并清理）跑 `c10_lora_toy.py`：构造玩具 Qwen2 配置（hidden=64、2 层、vocab=128，随机权重）验证 GPU 上 LoRA 与 DPO 一步可执行。

| 项目 | 读数 |
|---|---|
| LoRA 可训练参数 / 总参数 | 84,416 / 101,056 |
| SFT 一步 | loss 4.8642 → 4.6289；0.7886 s |
| DPO 一步 | loss 0.6931；0.0228 s |
| 最大 GPU 分配 | 34.2 MiB |
| 设备 | NVIDIA H20-3e |

边界：这是构造玩具模型与随机权重的机制验证，**不是**真实 1×24GB/多卡 LoRA、DPO 或 GRPO 训练；真实 7B 对齐实验仍属 L3。

## 未验证

真实 LoRA/DPO/GRPO 7B 训练与多卡实验（L3 地图；玩具 GPU 一步见上）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
