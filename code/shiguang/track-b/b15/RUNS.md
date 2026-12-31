# B15 运行记录

> 2026-12-26 调度方最终实跑（第 2 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b15/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 17 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 15` | 通过（8261 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/15-launch-retro-portfolio.html` 生成；已补 `_quarto.yml`/`_quarto-publish.yml` 与 `index.qmd` 入口） |

## 未验证

真实上线、面试/招聘平台、作品集发布平台（L3 地图）；就业与薪资承诺不在本书范围；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
