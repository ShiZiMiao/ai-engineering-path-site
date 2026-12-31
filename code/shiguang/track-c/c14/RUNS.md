# C14 运行记录

> 2026-12-29 调度方最终实跑（第 2 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c14/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 16 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 10 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 14` | 通过（8279 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/14-launch-retro-portfolio.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 未验证

真实上线平台、招聘/作品集托管平台（L3 地图）；就业与薪资承诺不在本书范围；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
