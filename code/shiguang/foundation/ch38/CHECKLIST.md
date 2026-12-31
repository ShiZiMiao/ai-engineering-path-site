# 第 38 章工程门清单

> 内容评审（主编审核 + 读者试读）已通过；工程门已由调度方实跑通过（2026-12-23）。
> GPU device mismatch 由调度方在 Linux + H20-3e GPU0 复现（`device_mismatch_demo.py`，2026-12-23）；其他环境未验证。

| 门 | 检查 | 状态 |
|---|---|---|
| G1 结构 | 章号/前置/节级目录/跨章引用一致；`_quarto.yml`、`part-4.qmd`、`STYLE.md`、`DEPENDENCIES.md`、`GLOSSARY.md` 同步 | 已核对（本次收尾渲染通过） |
| G2 代码 | `ruff check .`、`ruff format --check .`、`python -m compileall -q .` | 通过（2026-12-23） |
| G2 代码 | `python -m pytest -q`（练习默认 skip） | 20 passed、8 skipped（2026-12-23） |
| G2 代码 | `python device_mismatch_demo.py`（CUDA 复现） | H20-3e GPU0 复现 `Expected all tensors to be on the same device`（2026-12-23） |
| G2 代码 | `python main.py train --data xor --epochs 4000`：4/4、loss <0.01 | 主编本机 PASS（loss 0.0069） |
| G2 代码 | `python main.py autograd-check`：四项 <1e-6 | 主编本机 PASS（loss 0.300999；四项 0.00e+00） |
| G2 代码 | `python main.py save-load`：max_abs_diff <1e-7 | 主编本机 PASS（max_abs_diff 0.00e+00）；默认 4000，保存前检查 4/4，旧 500 会被拒绝 |
| G2 代码 | `python main.py mode-demo`：train diff >0、eval diff =0 | 主编本机 PASS（0.170641 / 0.000000） |
| G2 代码 | `python main.py batches --data moons --batch-size 32`：8/2 批 | 已复跑（train=8 批、val=2 批，2026-12-23） |
| G3 事实 | PyTorch 安装/版本、`BCEWithLogitsLoss`、`torch.load(weights_only=...)` 逐条核对官方文档 | torch 2.15.0+cpu 已记录；API 已按官方文档核对 |
| G4 教学 | 概念簇 ≤3；L1→L2→L3；无“显然/易得”；必做可做 | 静态通过 |
| G5 一致 | 术语、案例、字段、代码风格与第 37 章一致 | 静态通过 |
| G6 工程 | 类型注解、README、requirements、review record、CI 工作流 | 通过（2026-12-23：ruff/format/compileall/pytest/CI `ch38.yml` success） |
| G7 时效/算力 | 工具层标注、CPU 路线、GPU 分支说明 | GPU device mismatch 已在 H20-3e GPU0 复现；其他环境未验证 |
| G8 AI 审查 | `review-record.md` 记录意图/改动/跑了什么/查了什么/残余风险 | 已记录（未执行项如实标注） |

## 复跑命令

```powershell
python -m pytest -q
python main.py train --data xor --epochs 4000
python main.py train --data moons --epochs 800 --lr 1.0 --hidden 8
python main.py autograd-check
python main.py save-load
python main.py mode-demo
python main.py batches --data moons --batch-size 32
python make_figures.py
```

`make_figures.py` 会覆盖 `book/assets/images/ch38/` 下的 5 组 SVG；图 5
必须使用实跑读数，运行后把读数回填 `DATA_NOTES.md`/`review-record.md`。
