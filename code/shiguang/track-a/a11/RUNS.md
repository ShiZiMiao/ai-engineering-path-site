# A11 运行记录

> 2026-12-25 调度方最终实跑（第 6 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a11/`；共享逻辑在 `code/shiguang/common/data-pipeline/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 14 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 10 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 11` | 通过（8225 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/11-data-pipeline-annotation.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 均 `ok: 10 shared chapter(s) up to date` |

## 修复记录

公共 `data-pipeline` body 的 4 处「见 C1 章」与 1 处「见上一节」悬空引用改为中性表述；明确区分公共包 10 行 `fixture_double_label.csv` 与练习 16 行 `constructed_double_label.csv`；把公共夹具补进 A11；同步重建 A11、B1、C1（B1 8292、C1 8287，均 ≤8300）。body 最终 6104 字。

## 未验证

真实大数据/Spark/分布式、真实语料许可审查（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
