# C5 运行记录

> 2026-12-24 调度方本机实跑（Windows `.venv` Python 3.12，CPU-only，离线；无 GPU/API/Docker/云）。夹具/示例参数为测试夹具/示例参数，不是 SLO 承诺/不是实测/不是平台事故或读数。

## 实跑结果（在 `code/shiguang/track-c/c05/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 8 passed、4 skipped（练习默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 7 files formatted / 退出码 0 |
| 仓库根 `build_track_common.py --check` | `ok: 7 shared chapter(s) up to date` |
| 仓库根 `preflight --volume 方向C --chapter 5` | 通过（生成章 8266 字） |

## 组装与字数

- 公共源 `book/common/monitoring-mlops/body.qmd` 6278 字（≤6300）；`wrapper-c.qmd` 2021 字；C5 生成章 `book/track-c/05-monitoring-mlops.qmd` **8299** 字（≤8300）；第 3 轮双审双方通过、`stage=done`。
- `book/common/modules.json` 已登记 `monitoring-mlops`（A15/B13 pending true，C5 pending false）。

## 第 1 轮修改后（待调度方复跑）

按审核意见修改了公共 `mlops_gate.py`（`repro_manifest_linkage` 增查 `code_commit`/`data_version`）、`alerts.py`（去重后 `suppressed_by_dedup`）、`_selfcheck.py`（修正小样本夹具文件名）、公共 `tests/` 断言，以及 `body.qmd`、`wrapper-c.qmd`、生成章与公共 README/CHECKLIST/review-record；`pytest`/`ruff`/`compileall`/`monitoring_drill.py`/`build_track_common.py --check`/`quarto render` 与字数统计**待调度方复跑回填**，以下首轮结果仅作对照。

## 未验证

- 第 1 轮修改后的 `pytest`/`ruff`/`compileall`/`monitoring_drill.py`/`quarto render` 与字数复跑（待调度方）。
- 真实 APM/日志/追踪/告警/值班/托管 MLOps 平台（L3 地图，未验证可跳过）；示例参数不是 SLO 承诺或实测。
- macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
