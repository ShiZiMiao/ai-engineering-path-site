#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .

for sub in image proxy health release storage; do
  python main.py "$sub" > /dev/null
done
python main.py config --env fixtures/fixture_env_values.env > /dev/null
echo "all checks finished"
