# A17 运行记录

> 2026-12-27 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a17/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 30 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 14 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 17` | 通过（8290 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/17-product-release-assistant.html` 生成；已补 `_quarto.yml`/`_quarto-publish.yml` 与 `index.qmd` 入口） |

## 本回合修过的问题

- `permissions.py` 第 109 行两条语句粘在同一行导致语法错误与 ruff 失败；拆行后修复，`pytest` 通过。

## 未验证

真实部署、第三方 API、生产权限/审批系统（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
