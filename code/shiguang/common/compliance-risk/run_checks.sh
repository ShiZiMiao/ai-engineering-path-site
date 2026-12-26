#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PY="${PYTHON:-python}"
"$PY" main.py license --ledger fixtures/fixture_license_ok.json
"$PY" main.py license --ledger fixtures/fixture_license_bad.json || true
"$PY" main.py label --ledger fixtures/fixture_label_ok.json
"$PY" main.py label --ledger fixtures/fixture_label_bad.json || true
"$PY" main.py safety --cases fixtures/fixture_content_safety_ok.json --taxonomy fixtures/fixture_content_taxonomy.json
"$PY" main.py safety --cases fixtures/fixture_content_safety_bad.json --taxonomy fixtures/fixture_content_taxonomy.json || true
"$PY" main.py risk --assessment fixtures/fixture_risk_ok.json
"$PY" main.py risk --assessment fixtures/fixture_risk_bad.json || true
"$PY" main.py incident --report fixtures/fixture_incident_ok.json
"$PY" main.py incident --report fixtures/fixture_incident_bad.json || true
"$PY" main.py review --ledger fixtures/fixture_review_ok.json || true
"$PY" main.py review --ledger fixtures/fixture_review_bad.json || true
"$PY" -m compileall -q .
"$PY" -m pytest -q
"$PY" -m ruff check .
"$PY" -m ruff format --check .
