# C9 运行记录

> 2026-12-28 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c09/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 13 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 11 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 9` | 通过（8257 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/09-data-mix-continued-pretraining.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 未验证

真实继续预训练/长上下文训练 GPU 实验（L3 地图；服务器资源已登记但本章未上机）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
