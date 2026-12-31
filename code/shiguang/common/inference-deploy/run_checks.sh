#!/usr/bin/env bash
# inference-deploy 公共源本地检查：工程门 + 六个子命令（bash）。
set -euo pipefail
cd "$(dirname "$0")"

python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .

python main.py baseline --input fixtures/fixture_baseline_ok.csv
python main.py cost --params fixtures/fixture_cost_params.json
python main.py capacity --scenario fixtures/fixture_capacity_scenario.json
python main.py config --config fixtures/fixture_config_ok.json
python main.py degrade --thresholds fixtures/fixture_degrade_thresholds.json
python main.py select --scenarios fixtures/fixture_select_scenarios.json
