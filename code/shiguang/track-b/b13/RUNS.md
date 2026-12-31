# B13 运行记录

> 2026-12-25 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线，CPU-only；无 GPU/API/Docker/云）。构造示例/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-b/b13/`；共享逻辑在 `code/shiguang/common/monitoring-mlops/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 12 passed、4 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 7 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 13` | 通过（8254 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/13-monitoring-mlops.html` 生成） |
| 公共源校验 | `build_track_common.py --check` 与 `check_track_common.py` 通过；C5 8300 字 |

## 修复记录

保留写作会话对 `monitoring-mlops` 公共 body 的合理修正（Span/字段/治理/门禁口径）；删除 wrapper-b 末尾链接段与 body 中 3 处达标提示、2 处括号备注，把 B13 压到 8254、C5 8300（均在 8300 以内）。

## 未验证

真实 Prometheus/Grafana/OpenTelemetry/MLflow 部署、线上漂移与门禁联动（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
