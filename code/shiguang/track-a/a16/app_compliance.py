"""A16 合规与风险上线前串场演练：只读调用公共模块 compliance-risk 的六个子命令。

本脚本只做 A 册编排、上线前副本构造与汇总，所有判定以公共模块输出为准；不复制公共检查逻辑，
不联网、不调用法务数据库/监管系统/内容审核服务/模型 API、不使用 GPU、不需要 API key。
夹具都是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**；``label_policy``、``scoring``、
复核周期与教学类别是**示例参数，不是法律要求、不是合规结论**；本脚本不替代法务与发布决策。
产物只用于上线前工程自检，建议档位为 ``blocked`` / ``pending_confirmation`` /
``all_ok_requires_human_gate`` / ``error``；工程自检通过≠合规结论，仍需人工复核与 A13 发布门。
本脚本不提供法律意见或合规结论。

三个模式：
- run：用公共夹具跑六个子命令（license / label / safety / risk / incident / review），
  汇总每个阶段的 status 与退出码；
- defects：把缺陷夹具复制到 out/defects/ 副本并逐项运行，观察 fail 以退出码 1 收口；
  可手工改副本后用 --mode run --stages <阶段> ... 单阶段重跑；
- launch-review（A 侧主线）：把六组正常夹具与 contract.json 复制到 out/launch-review/，
  按上线前检查顺序运行六阶段并写出 out/launch-review/summary.json；只依据公共 status 给出建议，
  不重造判定；--keep-launch-review 只在 launch-review 下生效，复用已有副本、不重写手工改动。

路径约定：命令行传入的相对路径按调用者当前目录（cwd）解析为绝对路径再交给子进程；
默认夹具指向公共模块 ../../common/compliance-risk/fixtures/。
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
COMMON = BASE.parents[1] / "common" / "compliance-risk"
FIXTURES = COMMON / "fixtures"
ALL_STAGES = ["license", "label", "safety", "risk", "incident", "review"]
FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
EXAMPLE_NOTICE = "示例参数，不是法律要求、不是合规结论，不替代法务与发布决策"
HUMAN_GATE_NOTE = "工程自检通过≠合规结论，仍需人工复核与 A13 发布门"
PATH_KEYS = {
    "contract",
    "license",
    "label",
    "safety_cases",
    "taxonomy",
    "risk",
    "incident",
    "review",
}
DEFECTS_DIR = BASE / "out" / "defects"
LAUNCH_REVIEW_DIR = BASE / "out" / "launch-review"

DEFECT_FILES = {
    "license": "fixture_license_bad.json",
    "label": "fixture_label_bad.json",
    "safety_cases": "fixture_content_safety_bad.json",
    "risk": "fixture_risk_bad.json",
    "incident": "fixture_incident_bad.json",
    "review": "fixture_review_bad.json",
}

LAUNCH_REVIEW_FILES = [
    "contract.json",
    "fixture_license_ok.json",
    "fixture_label_ok.json",
    "fixture_content_safety_ok.json",
    "fixture_content_taxonomy.json",
    "fixture_risk_ok.json",
    "fixture_incident_ok.json",
    "fixture_review_ok.json",
]


def _defaults() -> dict[str, str | None]:
    return {
        "contract": str(FIXTURES / "contract.json"),
        "license": str(FIXTURES / "fixture_license_ok.json"),
        "label": str(FIXTURES / "fixture_label_ok.json"),
        "safety_cases": str(FIXTURES / "fixture_content_safety_ok.json"),
        "taxonomy": str(FIXTURES / "fixture_content_taxonomy.json"),
        "risk": str(FIXTURES / "fixture_risk_ok.json"),
        "incident": str(FIXTURES / "fixture_incident_ok.json"),
        "review": str(FIXTURES / "fixture_review_ok.json"),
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
    if stage == "license":
        return ["license", "--ledger", str(paths["license"])] + contract
    if stage == "label":
        return ["label", "--ledger", str(paths["label"])] + contract
    if stage == "safety":
        return [
            "safety",
            "--cases",
            str(paths["safety_cases"]),
            "--taxonomy",
            str(paths["taxonomy"]),
        ] + contract
    if stage == "risk":
        return ["risk", "--assessment", str(paths["risk"])] + contract
    if stage == "incident":
        return ["incident", "--report", str(paths["incident"])] + contract
    if stage == "review":
        return ["review", "--ledger", str(paths["review"])] + contract
    raise ValueError(f"未知阶段：{stage}")


def _run_one(stage: str, paths: dict[str, str | None]) -> dict[str, Any]:
    main_py = COMMON / "main.py"
    if not main_py.exists():
        raise FileNotFoundError(f"未找到公共模块 compliance-risk：{COMMON}")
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
    if stage in {"license", "label", "risk", "review"}:
        entry["item_count"] = len(payload.get("items") or [])
    if stage == "safety":
        entry["case_count"] = len(payload.get("cases") or [])
        entry["summary"] = payload.get("summary", {})
    if stage == "risk":
        entry["high_risks"] = payload.get("high_risks", [])
    if stage == "incident":
        entry["incident_id"] = payload.get("incident_id")
        entry["reporting_decision"] = payload.get("reporting_decision")
        entry["completeness"] = payload.get("completeness")
    if stage == "review":
        entry["overdue"] = payload.get("overdue", [])
        entry["blocked"] = payload.get("blocked", [])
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


def launch_recommendation(results: list[dict[str, Any]]) -> str:
    """只依据公共 status 的上线前建议：blocked / pending_confirmation / all_ok_requires_human_gate / error。"""
    if any(item["returncode"] == 2 or item["status"] == "error" for item in results):
        return "error"
    if any(item["status"] == "fail" for item in results):
        return "blocked"
    if any(item["status"] in {"ok_with_skip", "skip"} for item in results):
        return "pending_confirmation"
    if results and all(item["status"] == "ok" for item in results):
        return "all_ok_requires_human_gate"
    return "error"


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
            if key in PATH_KEYS:
                paths[key] = _resolve(value, caller_cwd)
            else:
                paths[key] = value
    results = [_run_one(stage, paths) for stage in selected]
    status = overall_status(results)
    return {
        "command": "app_compliance",
        "status": status,
        "stages": results,
        "summary": _summary(results),
        "note": EXAMPLE_NOTICE,
        "example_notice": HUMAN_GATE_NOTE,
    }


def prepare_defects(out_dir: Path | str | None = None) -> dict[str, str]:
    """把缺陷夹具复制到 out/defects 副本；不改公共夹具源。"""
    target = Path(out_dir) if out_dir is not None else DEFECTS_DIR
    target.mkdir(parents=True, exist_ok=True)
    copied: dict[str, str] = {}
    for key, filename in DEFECT_FILES.items():
        source = FIXTURES / filename
        dest = target / filename
        shutil.copyfile(source, dest)
        copied[key] = str(dest)
    return copied


def prepare_launch_review(out_dir: Path | str | None = None, keep: bool = False) -> dict[str, str]:
    """把六组正常夹具与契约复制到 out/launch-review 副本；keep=True 时复用已有副本、不覆盖。"""
    target = Path(out_dir) if out_dir is not None else LAUNCH_REVIEW_DIR
    target.mkdir(parents=True, exist_ok=True)
    if keep:
        missing = [name for name in LAUNCH_REVIEW_FILES if not (target / name).exists()]
        if missing:
            raise FileNotFoundError(
                f"launch-review 副本缺失：{', '.join(missing)}；先跑一次 --mode launch-review 生成副本"
            )
    copied: dict[str, str] = {}
    for name in LAUNCH_REVIEW_FILES:
        dest = target / name
        if not keep:
            shutil.copyfile(FIXTURES / name, dest)
        copied[name] = str(dest)
    return copied


def run_launch_review(copied: dict[str, str]) -> dict[str, Any]:
    paths: dict[str, str | None] = {
        "contract": copied["contract.json"],
        "license": copied["fixture_license_ok.json"],
        "label": copied["fixture_label_ok.json"],
        "safety_cases": copied["fixture_content_safety_ok.json"],
        "taxonomy": copied["fixture_content_taxonomy.json"],
        "risk": copied["fixture_risk_ok.json"],
        "incident": copied["fixture_incident_ok.json"],
        "review": copied["fixture_review_ok.json"],
    }
    results = [_run_one(stage, paths) for stage in ALL_STAGES]
    status = overall_status(results)
    recommendation = launch_recommendation(results)
    suggestions = {
        "blocked": f"阻断：先按 failed 项补齐证据再走 A13 发布门（{HUMAN_GATE_NOTE}）",
        "pending_confirmation": f"跳过不算通过：按 skipped 项交法务/责任人确认后再走 A13 发布门（{HUMAN_GATE_NOTE}）",
        "all_ok_requires_human_gate": f"{HUMAN_GATE_NOTE}（仍需人工复核与发布决策）",
        "error": f"检查参数、输入路径与公共模块契约（退出 2）；{HUMAN_GATE_NOTE}",
    }
    return {
        "command": "app_compliance",
        "mode": "launch-review",
        "status": status,
        "recommendation": recommendation,
        "suggestion": suggestions[recommendation],
        "stages": results,
        "summary": _summary(results),
        "note": EXAMPLE_NOTICE,
        "example_notice": HUMAN_GATE_NOTE,
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="A16 合规与风险上线前串场演练（只读调用公共模块 compliance-risk 夹具）"
    )
    parser.add_argument(
        "--mode",
        choices=["run", "defects", "launch-review"],
        default="run",
        help="run=正常夹具六阶段；defects=out/defects 副本；launch-review=上线前合规自检副本与建议",
    )
    parser.add_argument(
        "--stages",
        default=None,
        help=f"逗号分隔，可选 {ALL_STAGES}；仅在 --mode run / --mode defects 下生效（launch-review 固定六阶段）",
    )
    parser.add_argument("--license-ledger", dest="license", help="许可与授权链台账夹具路径")
    parser.add_argument("--label-ledger", dest="label", help="标识与披露记录夹具路径")
    parser.add_argument("--safety-cases", dest="safety_cases", help="内容安全案例清单夹具路径")
    parser.add_argument("--taxonomy", help="教学类别定义夹具路径")
    parser.add_argument("--risk-assessment", dest="risk", help="风险评估夹具路径")
    parser.add_argument("--incident-report", dest="incident", help="合规事件记录夹具路径")
    parser.add_argument("--review-ledger", dest="review", help="合规运营复核台账夹具路径")
    parser.add_argument("--contract", help="契约路径（默认公共 fixtures/contract.json）")
    parser.add_argument("--defects-dir", default=None, help="defects 副本目录（默认 out/defects）")
    parser.add_argument("--launch-review-dir", default=None, help="launch-review 副本目录（默认 out/launch-review）")
    parser.add_argument(
        "--keep-launch-review",
        action="store_true",
        help="只在 --mode launch-review 下生效：复用已有副本，不重写手工改动",
    )
    parser.add_argument("--out", default=None, help="可选：把汇总 JSON 写到该路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    overrides: dict[str, str | None] = {
        "contract": args.contract,
        "license": args.license,
        "label": args.label,
        "safety_cases": args.safety_cases,
        "taxonomy": args.taxonomy,
        "risk": args.risk,
        "incident": args.incident,
        "review": args.review,
    }
    try:
        if args.keep_launch_review and args.mode != "launch-review":
            raise ValueError("--keep-launch-review 只能与 --mode launch-review 连用")
        if args.mode == "launch-review" and args.stages is not None:
            raise ValueError("--stages 只在 --mode run / --mode defects 生效，--mode launch-review 固定六阶段")
        if args.mode == "launch-review":
            copied = prepare_launch_review(args.launch_review_dir, keep=args.keep_launch_review)
            result = run_launch_review(copied)
            summary_path = Path(args.launch_review_dir or LAUNCH_REVIEW_DIR) / "summary.json"
            _write_json(summary_path, result)
        else:
            stages = [item.strip() for item in (args.stages or ",".join(ALL_STAGES)).split(",") if item.strip()]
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
