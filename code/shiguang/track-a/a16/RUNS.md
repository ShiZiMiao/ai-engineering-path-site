# A16 运行记录

> 2026-12-26 调度方最终实跑（第 2 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a16/`；共享逻辑在 `code/shiguang/common/compliance-risk/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 16 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 16` | 通过（8293 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/16-compliance-risk.html` 生成；已补 `_quarto.yml`/`_quarto-publish.yml` 与 `index.qmd` 入口） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 通过；B14 8298、C6 8237 |

## 未验证

真实法务意见、监管备案、内容审核服务（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
