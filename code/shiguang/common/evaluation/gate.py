"""回归门禁：比较 baseline 与 candidate 指标报告，按契约容差判定 pass/fail/skip。

这是**模型能力回归评测门禁**，不是软件回归测试（pytest 断言程序行为）。
容差与指标方向只从契约 gate_tolerances / higher_is_better 读取，不提供默认值；
缺少容差或方向时显式 skip 并写原因；candidate 缺少 baseline 已有的指标时判 fail。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from metrics import MetricError


def load_metrics_report(path: str | Path, label: str) -> dict[str, float]:
    p = Path(path)
    if not p.exists():
        raise MetricError(f"{label} 指标文件不存在：{p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise MetricError(f"{label} 指标文件不是合法 JSON：{p}（{exc}）") from exc
    metrics = data.get("metrics") if isinstance(data, dict) else None
    if not isinstance(metrics, dict):
        raise MetricError(f"{label} 指标文件缺少 metrics 对象：{p}")
    parsed: dict[str, float] = {}
    for key, value in metrics.items():
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            continue
        parsed[str(key)] = float(value)
    if not parsed:
        raise MetricError(f"{label} 指标文件中没有数值型指标：{p}")
    return parsed


def regression_gate(
    baseline: dict[str, float],
    candidate: dict[str, float],
    contract: dict[str, Any],
) -> dict[str, Any]:
    tolerances = contract.get("gate_tolerances")
    if not isinstance(tolerances, dict):
        raise MetricError("契约缺少 gate_tolerances（各指标允许退化幅度）")
    directions = contract.get("higher_is_better")
    if not isinstance(directions, dict):
        raise MetricError("契约缺少 higher_is_better（指标方向）")
    checks: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    degraded: list[dict[str, Any]] = []
    failed = False
    for metric in sorted(set(baseline) | set(candidate)):
        if metric not in candidate:
            failed = True
            item = {
                "metric": metric,
                "status": "fail",
                "baseline": baseline.get(metric),
                "candidate": None,
                "reason": f"candidate 缺少指标 {metric}，无法确认未退化",
            }
            checks.append(item)
            degraded.append(item)
            continue
        if metric not in baseline:
            skipped.append({"metric": metric, "reason": f"baseline 缺少指标 {metric}，只作新增指标记录"})
            checks.append(
                {
                    "metric": metric,
                    "status": "skip",
                    "baseline": None,
                    "candidate": candidate[metric],
                    "reason": skipped[-1]["reason"],
                }
            )
            continue
        tolerance_raw = tolerances.get(metric)
        if isinstance(tolerance_raw, bool) or not isinstance(tolerance_raw, (int, float)):
            skipped.append({"metric": metric, "reason": f"契约缺少 gate_tolerances.{metric}，跳过该指标"})
            checks.append(
                {
                    "metric": metric,
                    "status": "skip",
                    "baseline": baseline[metric],
                    "candidate": candidate[metric],
                    "reason": skipped[-1]["reason"],
                }
            )
            continue
        direction = directions.get(metric)
        if not isinstance(direction, bool):
            skipped.append({"metric": metric, "reason": f"契约缺少 higher_is_better.{metric}，跳过该指标"})
            checks.append(
                {
                    "metric": metric,
                    "status": "skip",
                    "baseline": baseline[metric],
                    "candidate": candidate[metric],
                    "reason": skipped[-1]["reason"],
                }
            )
            continue
        tolerance = float(tolerance_raw)
        delta = candidate[metric] - baseline[metric]
        degradation = (baseline[metric] - candidate[metric]) if direction else (candidate[metric] - baseline[metric])
        passed = degradation <= tolerance + 1e-12
        item = {
            "metric": metric,
            "status": "pass" if passed else "fail",
            "baseline": baseline[metric],
            "candidate": candidate[metric],
            "delta": delta,
            "tolerance": tolerance,
            "higher_is_better": direction,
            "degradation": max(0.0, degradation),
        }
        if not passed:
            failed = True
            degraded.append(item)
        checks.append(item)
    if failed:
        status = "fail"
    elif skipped:
        status = "skip"
    else:
        status = "pass"
    return {
        "status": status,
        "checks": checks,
        "degraded": degraded,
        "skipped": skipped,
        "note": "这是模型能力回归评测门禁，不是软件回归测试；任一口径退化超容差即 fail（退出码非 0）",
    }


def gate_exit_code(status: str) -> int:
    """fail → 1；pass/skip → 0；调用方应在 MetricError 时返回 2。"""
    return 1 if status == "fail" else 0
