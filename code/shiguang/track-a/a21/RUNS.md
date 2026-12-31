# A21 运行记录

> 2026-12-27 调度方最终实跑（第 2 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a21/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 14 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 10 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 21` | 通过（8270 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/21-interview-a-track.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 未验证

真实面试、公司流程与 ATS 平台（L3 地图）；不写公司面经、薪资与就业承诺；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
