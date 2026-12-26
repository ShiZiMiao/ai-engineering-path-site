# A15 运行记录

> 2026-12-26 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a15/`；共享逻辑在 `code/shiguang/common/monitoring-mlops/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 14 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 15` | 通过（8256 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/15-monitoring-mlops.html` 生成；已补 `_quarto.yml`/`_quarto-publish.yml` 与 `index.qmd` 入口） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 通过；B13 8241、C5 8287 |

## 字数处理

按主编口径删公共 body 3 处重复「本节即达标」句，A15 8256、B13 8241、C5 8287 均回 8300 内。

## 未验证

真实 OpenTelemetry/Prometheus/Grafana/MLflow 集成；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
