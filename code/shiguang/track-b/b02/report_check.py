"""B2 评测报告核对器：只检查构造评估报告的字段完整性与术语边界，不计算指标。

构造示例/测试夹具，不是数据集；不调用真实模型、不联网、不写业务读数。
退出码：0 报告字段完整且无禁用术语；1 有缺失项或禁用术语；2 输入/参数错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_REPORT = BASE / "fixtures" / "constructed_eval_report_complete.json"
DEFAULT_OUT = BASE / "out" / "report_check.json"

REQUIRED_TOP = [
    "eval_set_version",
    "split",
    "code_version",
    "data_version",
    "metrics",
    "baseline",
    "cost_latency",
    "command",
    "not_applicable",
    "risks",
]
REQUIRED_SPLIT = ["method", "seed"]
REQUIRED_LATENCY = ["latency_p95_ms", "cost_per_1k"]
REQUIRED_METRIC = ["name", "value", "slice", "n", "ci"]
BANNED_TERMS = ["模型回归评测"]  # 统一用“模型能力回归评测”/“退化评测”


def check_report(report: dict[str, Any]) -> dict[str, Any]:
    """返回 status、missing_fields、banned_terms、warnings；不计算指标、不改输入。"""
    missing: list[str] = []
    warnings: list[str] = []
    banned: list[str] = []

    for key in REQUIRED_TOP:
        if key not in report or report[key] in (None, "", [], {}):
            missing.append(key)

    split = report.get("split")
    if isinstance(split, dict):
        for key in REQUIRED_SPLIT:
            if key not in split or split[key] in (None, ""):
                missing.append(f"split.{key}")
    elif "split" not in missing:
        missing.append("split")

    metrics = report.get("metrics")
    if isinstance(metrics, list) and metrics:
        for idx, metric in enumerate(metrics):
            if not isinstance(metric, dict):
                missing.append(f"metrics[{idx}]")
                continue
            for key in REQUIRED_METRIC:
                if key not in metric or metric[key] in (None, "", []):
                    missing.append(f"metrics[{idx}].{key}")
        if len(metrics) < 2 or len({m.get("slice") for m in metrics if isinstance(m, dict)}) < 2:
            warnings.append("metrics 只含一个切片或无切片对比：看涨点时要拆切片")
    elif "metrics" not in missing:
        missing.append("metrics")

    latency = report.get("cost_latency")
    if isinstance(latency, dict):
        for key in REQUIRED_LATENCY:
            if key not in latency or latency[key] in (None, ""):
                missing.append(f"cost_latency.{key}")
    elif "cost_latency" not in missing:
        missing.append("cost_latency")

    baseline = report.get("baseline")
    if isinstance(baseline, dict) and "metrics" not in baseline:
        missing.append("baseline.metrics")

    text = json.dumps(report, ensure_ascii=False)
    for term in BANNED_TERMS:
        if term in text:
            banned.append(term)
            warnings.append(f"出现禁用术语：{term}；统一用“模型能力回归评测”或“退化评测”")

    status = "fail" if (missing or banned) else "pass"
    return {
        "status": status,
        "missing_fields": missing,
        "banned_terms": banned,
        "warnings": warnings,
        "source": "构造示例/测试夹具，不是数据集",
    }


def load_report(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="核对构造评估报告字段完整性（不计算指标）")
    ap.add_argument("--report", default=str(DEFAULT_REPORT))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    try:
        report = load_report(args.report)
        if not isinstance(report, dict):
            raise ValueError("报告顶层必须是 JSON 对象")
        result = check_report(report)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
