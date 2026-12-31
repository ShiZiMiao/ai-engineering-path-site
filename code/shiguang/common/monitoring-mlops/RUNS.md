# monitoring-mlops 公共源运行记录

> 2026-12-24 调度方本机实跑（Windows `.venv` Python 3.12，CPU-only，离线；纯标准库；无 GPU/API/Docker/云）。fixtures 为测试夹具，不是数据集；示例参数不是 SLO 承诺/不是实测/不是平台事故或读数。

## 实跑结果（在 `code/shiguang/common/monitoring-mlops/`）

| 命令 | 结果 |
|---|---|
| `python main.py trace --logs fixtures/fixture_logs_ok.jsonl` | 退出码 0；`status=ok` |
| `python main.py trace --logs fixtures/fixture_logs_broken.jsonl` | 退出码 1；`status=fail` |
| `python main.py metrics --input fixtures/fixture_metrics.csv` | 退出码 0；`status=ok` |
| `python main.py metrics --input fixtures/fixture_metrics_gappy.csv` | 退出码 1；`status=fail`（窗口缺口被捕获） |
| `python main.py alerts --rules fixtures/fixture_slo_alert_rules.json --observations fixtures/fixture_alert_observations.json` | 退出码 1；`status=fail`（示例告警触发按预期非零） |
| `python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_ok.csv` | 退出码 1；`status=ok_with_skip`（有 skip，按契约跳过不算通过） |
| `python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_shift.csv` | 退出码 1；`status=fail`（漂移注入被捕获） |
| `python main.py gate --bundle fixtures/fixture_mlops_bundle_ok.json` | 退出码 0；`status=ok` |
| `python main.py gate --bundle fixtures/fixture_mlops_bundle_bad.json` | 退出码 1；`status=fail` |
| `python main.py incident --incident fixtures/fixture_incident_ok.json` | 退出码 0；`status=ok` |
| `python main.py incident --incident fixtures/fixture_incident_bad.json` | 退出码 1；`status=fail` |
| `python main.py --help` | 列出 6 个子命令：`trace/metrics/alerts/drift/gate/incident` |
| `python -m pytest -q` | 40 passed |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 14 files already formatted / 退出码 0 |

修复记录：`ruff format` 整理 6 文件；无逻辑改动。

## 第 1 轮修改后（待调度方复跑）

按审核意见改了 `mlops_gate.py`（`repro_manifest_linkage` 增查 `code_commit`/`data_version`）、`alerts.py`（去重后 `suppressed_by_dedup`）、`_selfcheck.py`（小样本夹具文件名）、`tests/test_monitoring_mlops.py`（新增断言）与 `body.qmd`/`README.md`/`CHECKLIST.md`/`review-record.md`。以下复跑项**待调度方实跑回填**：`pytest`、`ruff`、`compileall`、`main.py` 六个子命令、`build_track_common.py --check`。上述首轮结果仅作对照。

## 组装与字数

- `book/common/monitoring-mlops/body.qmd` 6278 字（≤6300）；`wrapper-c.qmd` 2021 字；C5 生成章 8299 字（≤8300），第 3 轮双审双方通过。
- `book/common/modules.json` 已登记 `monitoring-mlops`（A15/B13 pending true，C5 pending false）；`build --check` 通过（7 shared chapters）。

## 未验证

- 真实 APM/日志/追踪/告警/值班/托管 MLOps/GPU 训练监控（L3 地图，未验证可跳过）；示例参数/告警读数不是真实 SLO 效果。
- macOS/Linux、远端 CI、浏览器目检。
