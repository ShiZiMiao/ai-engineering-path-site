#!/usr/bin/env bash
# 可选：本地一键跑工程门与六个子命令（bash / macOS / Linux）。
# 在 code/shiguang/common/monitoring-mlops/ 下执行：bash run_checks.sh
set -euo pipefail
cd "$(dirname "$0")"

python main.py trace --logs fixtures/fixture_logs_ok.jsonl --out out/trace.json >/dev/null
python main.py trace --logs fixtures/fixture_logs_broken.jsonl --out out/trace_broken.json >/dev/null || test $? -eq 1
python main.py metrics --input fixtures/fixture_metrics.csv --out out/metrics.json >/dev/null
python main.py metrics --input fixtures/fixture_metrics_gappy.csv --out out/metrics_gappy.json >/dev/null || test $? -eq 1
python main.py alerts --rules fixtures/fixture_slo_alert_rules.json --observations fixtures/fixture_alert_observations.json --out out/alerts.json >/dev/null || test $? -eq 1
python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_ok.csv --out out/drift_ok.json >/dev/null || test $? -eq 1
python main.py drift --baseline fixtures/fixture_drift_baseline.csv --current fixtures/fixture_drift_current_shift.csv --out out/drift_shift.json >/dev/null || test $? -eq 1
python main.py gate --bundle fixtures/fixture_mlops_bundle_ok.json --out out/gate_ok.json >/dev/null
python main.py gate --bundle fixtures/fixture_mlops_bundle_bad.json --out out/gate_bad.json >/dev/null || test $? -eq 1
python main.py incident --incident fixtures/fixture_incident_ok.json --out out/incident_ok.json >/dev/null
python main.py incident --incident fixtures/fixture_incident_bad.json --out out/incident_bad.json >/dev/null || test $? -eq 1
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
