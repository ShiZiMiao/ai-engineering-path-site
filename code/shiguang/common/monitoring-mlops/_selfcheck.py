"""自检：不依赖 pytest/ruff，直接用标准库跑六个子命令的核心断言与 CLI 退出码。

用途：在 pytest/ruff 不可用的环境里先验证逻辑；正式工程门仍以 pytest/ruff 为准。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

from alerts import run_alerts  # noqa: E402
from common import exit_code_for, load_contract  # noqa: E402
from drift import run_drift  # noqa: E402
from incident_review import run_incident  # noqa: E402
from metrics import run_metrics  # noqa: E402
from mlops_gate import run_gate  # noqa: E402
from trace_logs import run_trace  # noqa: E402

FIXTURES = BASE / "fixtures"
CONTRACT = load_contract(FIXTURES / "contract.json")


def show(name: str, result: dict) -> None:
    print(f"[{name}] status={result['status']} failed={result.get('failed', [])} skipped={result.get('skipped', [])}")
    for item in result.get("checks", []):
        line = f"  - {item['id']}: {item['status']}"
        if item.get("detail"):
            line += f" | {item['detail']}"
        if item.get("reason"):
            line += f" | reason={item['reason']}"
        print(line)
    print(f"  exit={exit_code_for(result)}")


def main() -> int:
    r = run_trace(str(FIXTURES / "fixture_logs_ok.jsonl"), CONTRACT)
    show("trace ok", r)
    for t in r.get("traces", []):
        print(
            f"  trace={t['trace_id']} request={t['request_id']} status={t['status']} root_ms={t['root_ms']} "
            f"critical={t['critical_path_ms']} wait={t['uncovered_wait_ms']} tokens={t['tokens']} "
            f"first_error={t['first_error_span']} tool_calls={t['tool_calls']}"
        )
    show("trace broken", run_trace(str(FIXTURES / "fixture_logs_broken.jsonl"), CONTRACT))

    m = run_metrics(str(FIXTURES / "fixture_metrics.csv"), CONTRACT)
    show("metrics ok", m)
    for w in m["windows"]:
        print(
            f"  {w['service']} {w['window_start']} derived={w['derived']} latency={w['metrics'].get('latency_ms', {}).get('percentiles')}"
        )
    show("metrics gappy", run_metrics(str(FIXTURES / "fixture_metrics_gappy.csv"), CONTRACT))

    a = run_alerts(
        str(FIXTURES / "fixture_slo_alert_rules.json"), str(FIXTURES / "fixture_alert_observations.json"), CONTRACT
    )
    show("alerts", a)
    for rule in a["rules"]:
        print(
            f"  rule={rule['rule_id']} state={rule['state']} silenced={rule.get('silenced')} last={rule.get('last_point')} reason={rule.get('reason')}"
        )
    for slo in a["slos"]:
        print(
            f"  slo={slo['slo_id']} consumed={slo.get('error_budget_consumed')} remaining={slo.get('error_budget_remaining')}"
        )
    print(f"  dedup={a['deduplicated']}")

    drift_cases = {
        "ok": "fixture_drift_current_ok.csv",
        "shift": "fixture_drift_current_shift.csv",
        "small_sample": "fixture_drift_small_sample.csv",
    }
    for name, filename in drift_cases.items():
        d = run_drift(str(FIXTURES / "fixture_drift_baseline.csv"), str(FIXTURES / filename), CONTRACT)
        show(f"drift {name}", d)
        print(f"  review_required={d['review_required']}")
        for f in d["features"]:
            print(
                f"  feature={f['feature']} status={f['status']} psi={f.get('psi')} null_delta={f.get('null_rate_delta')} unseen={f.get('unseen_category_rate')} reason={f.get('reason')}"
            )
        print(f"  label_quality={d['label_quality']}")
    d = run_drift(
        str(FIXTURES / "fixture_drift_baseline.csv"),
        str(FIXTURES / "fixture_drift_current_ok.csv"),
        CONTRACT,
        labels_path=str(FIXTURES / "fixture_quality_labels_delayed.json"),
    )
    show("drift labels", d)
    print(f"  label_quality={d['label_quality']}")

    show("gate ok", run_gate(str(FIXTURES / "fixture_mlops_bundle_ok.json"), CONTRACT))
    show("gate bad", run_gate(str(FIXTURES / "fixture_mlops_bundle_bad.json"), CONTRACT))

    show("incident ok", run_incident(str(FIXTURES / "fixture_incident_ok.json"), CONTRACT))
    show("incident bad", run_incident(str(FIXTURES / "fixture_incident_bad.json"), CONTRACT))

    proc = subprocess.run(
        [sys.executable, str(BASE / "main.py"), "--help"], cwd=str(BASE), capture_output=True, text=True
    )
    print(
        "cli --help rc=",
        proc.returncode,
        "has all six:",
        all(n in proc.stdout for n in ("trace", "metrics", "alerts", "drift", "gate", "incident")),
    )
    proc = subprocess.run(
        [sys.executable, str(BASE / "main.py"), "trace", "--logs", "fixtures/fixture_logs_ok.jsonl"],
        cwd=str(BASE),
        capture_output=True,
        text=True,
    )
    print("cli trace rc=", proc.returncode)
    proc = subprocess.run(
        [sys.executable, str(BASE / "main.py"), "trace", "--logs", "fixtures/missing.jsonl"],
        cwd=str(BASE),
        capture_output=True,
        text=True,
    )
    print("cli missing rc=", proc.returncode, "stderr=", proc.stderr.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
