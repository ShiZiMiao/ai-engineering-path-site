# C8 运行记录

> 2026-12-28 调度方最终实跑（第 5 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-c/c08/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 21 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 14 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向C --chapter 8` | 通过（8299 字） |
| 仓库根 `quarto render book/track-c` | 通过（`_book/08-pretraining-data-engineering.html` 生成；已补 `_quarto-publish.yml` 与 `index.qmd` 入口） |

## 本回合修过的问题

- `synthetic.py` 的 `REQUIRED_FIELDS` 误含布尔字段 `synthetic`，导致 `provenance_fields` 恒失败；移出后 `pytest` 通过。
- 一处 import 排序 ruff I001；`ruff check --fix` 修复。

## 未验证

真实大规模分布式采集/去重平台（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
