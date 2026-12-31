# C13 运行记录

> 2026-12-28 调度方最终实跑（第 5 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c13/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 19 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 已格式化 / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 13` | 通过（8293 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/13-distillation-small-models.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 2026-12-29 真实 GPU 平台实跑（调度方）

在 `SJFD01-ian` GPU0（≤24 GiB、`nice -n 19`，跑完清理）执行 `c13_kd_merge_toy.py`：构造玩具 Qwen2（hidden=64、2 层、vocab=128，随机权重）验证 GPU 蒸馏一步、线性模型合并与 10% 头部剪枝掩码。

| 项目 | 读数 |
|---|---|
| KD 一步 | loss 0.3854 → 0.2741；0.8051 s |
| 线性模型合并 | `merge_linear_soup_ok=true`，输出 logits 有限（最大幅值 0.4027） |
| lm_head 剪枝掩码 | 10% 最小绝对值 |
| 最大 GPU 分配 | 35.2 MiB |

边界：构造玩具模型与随机权重，**不是**真实大模型蒸馏、论文复现或剪枝后再训练评估；真实实验仍属 L3。

## 未验证

真实蒸馏/剪枝/模型合并大模型训练与论文复现（L3 地图；玩具 GPU 一步见上）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
