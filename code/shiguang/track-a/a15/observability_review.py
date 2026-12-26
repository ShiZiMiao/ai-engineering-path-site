"""A15 监控与 MLOps 编排演练：只读调用公共模块 monitoring-mlops 的六个子命令。

本脚本只做 A 册编排、副本构造与汇总，所有判定以公共模块输出为准；不复制公共检查逻辑，
不联网、不调用真实 APM/日志/追踪/告警/MLOps 平台、不使用 GPU、不需要 API key，
不调用 A12 回归门禁脚本。夹具都是**测试夹具，不是数据集；不用于业务读数/不作为案例数据引用**；
SLO/阈值/窗口/分桶是示例参数，不是承诺、不是实测。

三个模式：
- run：用公共夹具跑六个子命令（trace / metrics / alerts / drift / gate / incident），
  汇总每个阶段的 status 与退出码；
- defects：把缺陷夹具复制到 out/defects/ 副本并逐项运行，观察 fail / ok_with_skip / skip
  都以退出码 1 收口；可手工改副本后用 --mode run --stages <阶段> ... 单阶段重跑；
- service-review（A 侧主线 9 项检查）：把日志、指标、告警、事故与门禁夹具复制到
  out/service_review/，按 9 项检查（trace_ok、trace_broken、metrics_ok、metrics_gappy、
  alerts_default、incident_ok、incident_bad、gate_ok、gate_bad）运行并写出
  out/service_review/summary.json；只依据公共 status 给出建议动作，不重造判定；
  --keep-service-review 只在 service-review 下生效，复用已有副本、不重写手工改动。

路径约定：命令行传入的相对路径按调用者当前目录（cwd）解析为绝对路径再交给子进程；
默认夹具指向公共模块 ../../common/monitoring-mlops/fixtures/。
退出码：0 仅当所有阶段 status="ok"；1 任一 fail 或 ok_with_skip/skip（跳过不算通过）；
2 参数、输入或公共模块缺失（error）。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
COMMON = BASE.parents[1] / "common" / "monitoring-mlops"
FIXTURES = COMMON / "fixtures"
ALL_STAGES = ["trace", "metrics", "alerts", "drift", "gate", "incident"]
FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不作为案例数据引用"
EXAMPLE_NOTICE = "示例参数，不是 SLO 承诺、不是实测、不是平台事故/读数"
PATH_KEYS = {"logs", "metrics", "rules", "observations", "baseline", "current", "labels", "bundle", "incident"}
DEFECTS_DIR = BASE / "out" / "defects"
SERVICE_REVIEW_DIR = BASE / "out" / "service_review"

DEFECT_FILES = {
    "logs": "fixture_logs_broken.jsonl",
    "metrics": "fixture_metrics_gappy.csv",
    "rules": "fixture_slo_alert_rules.json",
    "observations": "fixture_alert_observations.json",
    "baseline": "fixture_drift_baseline.csv",
    "current": "fixture_drift_current_shift.csv",
    "bundle": "fixture_mlops_bundle_bad.json",
    "incident": "fixture_incident_bad.json",
}

SERVICE_REVIEW_FILES = [
    "fixture_logs_ok.jsonl",
    "fixture_logs_broken.jsonl",
    "fixture_metrics.csv",
    "fixture_metrics_gappy.csv",
    "fixture_slo_alert_rules.json",
    "fixture_alert_observations.json",
    "fixture_incident_ok.json",
    "fixture_incident_bad.json",
    "fixture_mlops_bundle_ok.json",
    "fixture_mlops_bundle_bad.json",
]

# (check_id, stage, 单文件键) —— 9 项检查，只读公共子命令
SERVICE_REVIEW_CHECKS = [
    ("trace_ok", "trace", "logs_ok"),
    ("trace_broken", "trace", "logs_broken"),
    ("metrics_ok", "metrics", "metrics_ok"),
    ("metrics_gappy", "metrics", "metrics_gappy"),
    ("alerts_default", "alerts", "alerts_default"),
    ("incident_ok", "incident", "incident_ok"),
    ("incident_bad", "incident", "incident_bad"),
    ("gate_ok", "gate", "gate_ok"),
    ("gate_bad", "gate", "gate_bad"),
]

SERVICE_REVIEW_NAMES = {
    "logs_ok": "fixture_logs_ok.jsonl",
    "logs_broken": "fixture_logs_broken.jsonl",
    "metrics_ok": "fixture_metrics.csv",
    "metrics_gappy": "fixture_metrics_gappy.csv",
    "alerts_default": None,
    "incident_ok": "fixture_incident_ok.json",
    "incident_bad": "fixture_incident_bad.json",
    "gate_ok": "fixture_mlops_bundle_ok.json",
    "gate_bad": "fixture_mlops_bundle_bad.json",
}


def _defaults() -> dict[str, str | None]:
    return {
        "contract": str(FIXTURES / "contract.json"),
        "logs": str(FIXTURES / "fixture_logs_ok.jsonl"),
        "metrics": str(FIXTURES / "fixture_metrics.csv"),
        "rules": str(FIXTURES / "fixture_slo_alert_rules.json"),
        "observations": str(FIXTURES / "fixture_alert_observations.json"),
        "baseline": str(FIXTURES / "fixture_drift_baseline.csv"),
        "current": str(FIXTURES / "fixture_drift_current_ok.csv"),
        "labels": None,
        "bundle": str(FIXTURES / "fixture_mlops_bundle_ok.json"),
        "incident": str(FIXTURES / "fixture_incident_ok.json"),
    }


def _resolve(value: str | None, cwd: Path) -> str | None:
    if value is None or value == "":
        return None
    path = Path(value)
    if not path.is_absolute():
        path = (cwd / path).resolve()
    return str(path)


def _build_args(stage: str, paths: dict[str, str | None]) -> list[str]:
    contract = ["--contract", str(paths["contract"])]
    if stage == "trace":
        return ["trace", "--logs", str(paths["logs"])] + contract
    if stage == "metrics":
        return ["metrics", "--input", str(paths["metrics"])] + contract
    if stage == "alerts":
        return [
            "alerts",
            "--rules",
            str(paths["rules"]),
            "--observations",
            str(paths["observations"]),
        ] + contract
    if stage == "drift":
        args = [
            "drift",
            "--baseline",
            str(paths["baseline"]),
            "--current",
            str(paths["current"]),
        ]
        if paths.get("labels"):
            args += ["--labels", str(paths["labels"])]
        return args + contract
    if stage == "gate":
        return ["gate", "--bundle", str(paths["bundle"])] + contract
    if stage == "incident":
        return ["incident", "--incident", str(paths["incident"])] + contract
    raise ValueError(f"未知阶段：{stage}")


def _run_one(stage: str, paths: dict[str, str | None]) -> dict[str, Any]:
    main_py = COMMON / "main.py"
    if not main_py.exists():
        raise FileNotFoundError(f"未找到公共模块 monitoring-mlops：{COMMON}")
    proc = subprocess.run(
        [sys.executable, str(main_py), *_build_args(stage, paths)],
        cwd=str(COMMON),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    entry: dict[str, Any] = {"stage": stage, "returncode": proc.returncode}
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
        entry["parse_error"] = proc.stdout[:200]
    entry["status"] = payload.get("status", "error")
    entry["failed"] = payload.get("failed", [])
    entry["skipped"] = payload.get("skipped", [])
    entry["blocking_skips"] = payload.get("blocking_skips", [])
    if stage == "trace":
        entry["trace_count"] = payload.get("trace_count")
        entry["error_trace_count"] = payload.get("error_trace_count")
        traces = payload.get("traces") or []
        entry["first_error_spans"] = [
            (item.get("first_error_span") or {}).get("span_id") for item in traces if item.get("first_error_span")
        ]
    elif stage == "metrics":
        entry["window_count"] = payload.get("window_count")
        entry["gaps"] = len(payload.get("gaps") or [])
    elif stage == "alerts":
        entry["rule_states"] = {item.get("rule_id"): item.get("state") for item in payload.get("rules") or []}
        entry["deduplicated"] = len(payload.get("deduplicated") or [])
    elif stage == "drift":
        entry["review_required"] = payload.get("review_required")
        label_quality = payload.get("label_quality") or {}
        entry["label_quality_status"] = label_quality.get("status")
    elif stage == "gate":
        entry["gate_passed"] = payload.get("gate_passed")
        entry["failed_sections"] = payload.get("failed_sections", [])
    elif stage == "incident":
        entry["completeness"] = payload.get("completeness")
    if proc.returncode == 2 and proc.stderr.strip():
        entry["error"] = proc.stderr.strip()[:300]
    return entry


def overall_status(results: list[dict[str, Any]]) -> str:
    """汇总状态：error → error；任一 fail → fail；全 skip → skip；任一 ok_with_skip/skip → ok_with_skip；否则 ok。"""
    if any(item["returncode"] == 2 or item["status"] == "error" for item in results):
        return "error"
    if any(item["status"] == "fail" for item in results):
        return "fail"
    if results and all(item["status"] == "skip" for item in results):
        return "skip"
    if any(item["status"] in {"ok_with_skip", "skip"} for item in results):
        return "ok_with_skip"
    return "ok"


def exit_code_for(status: str) -> int:
    if status == "error":
        return 2
    if status == "ok":
        return 0
    return 1


def _summary(results: list[dict[str, Any]]) -> dict[str, int]:
    return {
        "total": len(results),
        "ok": sum(1 for item in results if item["status"] == "ok"),
        "ok_with_skip": sum(1 for item in results if item["status"] == "ok_with_skip"),
        "fail": sum(1 for item in results if item["status"] == "fail"),
        "skip": sum(1 for item in results if item["status"] == "skip"),
        "error": sum(1 for item in results if item["returncode"] == 2 or item["status"] == "error"),
    }


def run_review(
    stages: list[str] | None = None,
    overrides: dict[str, str | None] | None = None,
    cwd: Path | str | None = None,
) -> dict[str, Any]:
    selected = list(stages) if stages else ALL_STAGES
    unknown = [item for item in selected if item not in ALL_STAGES]
    if unknown:
        raise ValueError(f"未知阶段：{unknown}；可选 {ALL_STAGES}")
    caller_cwd = Path(cwd) if cwd is not None else Path.cwd()
    paths = _defaults()
    if overrides:
        for key, value in overrides.items():
            if value is None or value == "":
                continue
            if key in PATH_KEYS or key == "contract":
                paths[key] = _resolve(value, caller_cwd)
            else:
                paths[key] = value
    results = [_run_one(stage, paths) for stage in selected]
    status = overall_status(results)
    return {
        "command": "observability_review",
        "status": status,
        "stages": results,
        "summary": _summary(results),
        "note": FIXTURE_NOTICE,
        "example_notice": EXAMPLE_NOTICE,
    }


def prepare_defects(out_dir: Path | str | None = None) -> dict[str, str]:
    """把缺陷夹具复制到 out/defects 副本；不修改公共夹具源。"""
    target = Path(out_dir) if out_dir is not None else DEFECTS_DIR
    target.mkdir(parents=True, exist_ok=True)
    copied: dict[str, str] = {}
    for key, filename in DEFECT_FILES.items():
        source = FIXTURES / filename
        dest = target / filename
        shutil.copyfile(source, dest)
        copied[key] = str(dest)
    return copied


def prepare_service_review(out_dir: Path | str | None = None, keep: bool = False) -> dict[str, str]:
    """把 A 侧主线演练夹具复制到 out/service_review 副本；keep=True 时复用已有副本、不覆盖。"""
    target = Path(out_dir) if out_dir is not None else SERVICE_REVIEW_DIR
    target.mkdir(parents=True, exist_ok=True)
    if keep:
        missing = [name for name in SERVICE_REVIEW_FILES if not (target / name).exists()]
        if missing:
            raise FileNotFoundError(
                f"service-review 副本缺失：{', '.join(missing)}；先跑一次 --mode service-review 生成副本"
            )
    copied: dict[str, str] = {}
    for name in SERVICE_REVIEW_FILES:
        dest = target / name
        if not keep:
            shutil.copyfile(FIXTURES / name, dest)
        copied[name] = str(dest)
    return copied


def review_action(entry: dict[str, Any]) -> str:
    """按公共 status 与字段给出建议动作（只做呈现，不重造判定）。"""
    if entry.get("returncode") == 2 or entry.get("status") == "error":
        return "检查参数、输入路径与公共模块契约（退出 2）"
    if entry.get("status") == "fail":
        if entry.get("stage") == "drift" and entry.get("review_required") is True:
            return "触发复核（review_required）：查上游 schema、窗口、样本量与分桶，不自动重训"
        return "阻断：按 failed 项补齐后再继续"
    if entry.get("status") in {"ok_with_skip", "skip"}:
        return "补样本/标签或写明原因：按 skipped 项补数据，skip 不算通过"
    return "继续观察"


def run_service_review(copied: dict[str, str]) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    for check_id, stage, single_key in SERVICE_REVIEW_CHECKS:
        paths = _defaults()
        paths["contract"] = str(FIXTURES / "contract.json")
        if stage == "alerts":
            paths["rules"] = copied["fixture_slo_alert_rules.json"]
            paths["observations"] = copied["fixture_alert_observations.json"]
        elif stage == "trace":
            paths["logs"] = copied[SERVICE_REVIEW_NAMES[single_key]]
        elif stage == "metrics":
            paths["metrics"] = copied[SERVICE_REVIEW_NAMES[single_key]]
        elif stage == "gate":
            paths["bundle"] = copied[SERVICE_REVIEW_NAMES[single_key]]
        elif stage == "incident":
            paths["incident"] = copied[SERVICE_REVIEW_NAMES[single_key]]
        else:  # pragma: no cover - 9 项检查已固定
            raise ValueError(f"service-review 不支持的阶段：{stage}")
        entry = _run_one(stage, paths)
        entry["check_id"] = check_id
        entry["suggestion"] = review_action(entry)
        checks.append(entry)
    return {
        "command": "observability_review",
        "mode": "service-review",
        "status": overall_status(checks),
        "checks": checks,
        "summary": _summary(checks),
        "note": FIXTURE_NOTICE,
        "example_notice": EXAMPLE_NOTICE,
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A15 监控与 MLOps 编排演练（只读调用公共模块 monitoring-mlops 夹具）")
    parser.add_argument(
        "--mode",
        choices=["run", "defects", "service-review"],
        default="run",
        help="run=正常夹具六阶段；defects=out/defects 副本；service-review=日志/指标/告警/事故/门禁 9 项检查",
    )
    parser.add_argument("--stages", default=",".join(ALL_STAGES), help=f"逗号分隔，可选 {ALL_STAGES}")
    parser.add_argument("--logs")
    parser.add_argument("--metrics")
    parser.add_argument("--rules")
    parser.add_argument("--observations")
    parser.add_argument("--baseline")
    parser.add_argument("--current")
    parser.add_argument("--labels")
    parser.add_argument("--bundle")
    parser.add_argument("--incident")
    parser.add_argument("--contract")
    parser.add_argument("--defects-dir", default=None, help="defects 副本目录（默认 out/defects）")
    parser.add_argument("--service-review-dir", default=None, help="service-review 副本目录（默认 out/service_review）")
    parser.add_argument(
        "--keep-service-review",
        action="store_true",
        help="只在 --mode service-review 下生效：复用已有副本，不重写手工改动",
    )
    parser.add_argument("--out", default=None, help="可选：把汇总 JSON 写到该路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    stages = [item.strip() for item in args.stages.split(",") if item.strip()]
    overrides: dict[str, str | None] = {
        "logs": args.logs,
        "metrics": args.metrics,
        "rules": args.rules,
        "observations": args.observations,
        "baseline": args.baseline,
        "current": args.current,
        "labels": args.labels,
        "bundle": args.bundle,
        "incident": args.incident,
        "contract": args.contract,
    }
    try:
        if args.keep_service_review and args.mode != "service-review":
            raise ValueError("--keep-service-review 只能与 --mode service-review 连用")
        if args.mode == "service-review":
            copied = prepare_service_review(args.service_review_dir, keep=args.keep_service_review)
            result = run_service_review(copied)
            summary_path = Path(args.service_review_dir or SERVICE_REVIEW_DIR) / "summary.json"
            _write_json(summary_path, result)
        else:
            if args.mode == "defects":
                copied_defects = prepare_defects(args.defects_dir)
                for key, value in copied_defects.items():
                    if overrides.get(key) is None:
                        overrides[key] = value
            result = run_review(stages, overrides, cwd=Path.cwd())
            result["mode"] = args.mode
    except (FileNotFoundError, ValueError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    if args.out:
        _write_json(Path(args.out), result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return exit_code_for(result["status"])


if __name__ == "__main__":
    raise SystemExit(main())
