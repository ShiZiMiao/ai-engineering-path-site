"""A19 上线、复盘与作品集检查（静态 JSON 夹具）。

本模块只做构造夹具上的规则检查：上线清单（checklist）、上线复盘（retro）、
结论/证据链（claims）、作品集四入口与项目故事（portfolio）与整包汇总（summary）。
夹具是**静态 JSON 测试夹具/构造示例，不是数据集、不是平台上线记录/用户反馈/招聘材料，
不进入案例圣经**；阈值、窗口、状态是**示例参数，不是平台流程或招聘标准**；
不联网、不调用代码托管/站点/云/招聘/面试平台 API、不使用 GPU、不需要 API key。
夹具只读；手工改动请复制到 out/ 副本后再传 --fixture/--fixtures。

退出码：0 仅当 status="ok"；1 ok_with_skip/skip/fail；2 参数/输入/夹具错误（stderr error:）。
输出 JSON 字段：stage、status、passed、failed（id/field/reason）、skipped（id/reason）、note；
summary 另有 stages（各阶段 status）。检查规则读取 fixtures/contract.json。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
ARTIFACTS = BASE / "artifacts"
DEFAULT_FIXTURES = BASE / "fixtures"
CONTRACT_PATH = DEFAULT_FIXTURES / "contract.json"
EXAMPLE_NOTICE = (
    "静态 JSON 测试夹具/构造示例，不是数据集、不是平台上线记录/用户反馈/招聘材料，"
    "不进入案例圣经；示例参数不是平台流程或招聘标准，不构成上线、就业或薪资结论"
)
DEFAULT_CATEGORIES = ("data", "evaluation", "release_gate", "deploy_rollback", "monitoring", "compliance")
STORY_FIELDS = (
    "problem_constraints",
    "data_baseline",
    "approach_tradeoff",
    "result_interval",
    "launch_retro",
    "boundary_unverified",
)
STORY_BOUNDARY = ("can_say", "cannot_say", "unverified")
REQUIRED_SLOTS = ("repo", "report", "article", "demo")
RUN_STEPS_SLOTS = ("repo", "demo")


class InputError(Exception):
    """参数、输入或夹具错误，退出码 2。"""


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise InputError(f"夹具不存在：{path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"夹具不是合法 JSON：{path}（{exc}）") from exc
    if not isinstance(data, dict):
        raise InputError(f"夹具顶层必须是对象：{path}")
    if "_notice" not in data:
        raise InputError(f"夹具缺少 `_notice` 字段（测试夹具声明）：{path}")
    return data


def _resolve(value: str | Path, cwd: Path) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = (cwd / path).resolve()
    return path


def _nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def _markdown_headings(path: Path) -> set[str]:
    """读取 Markdown 文件的一级到六级标题文本（小写、去首尾空白、去反引号）。"""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return set()
    return {m.group(1).replace("`", "").strip().lower() for m in re.finditer(r"(?m)^#{1,6}\s+(.+?)\s*$", text)}


def evidence_problem(value: Any) -> str | None:
    """检查证据字符串 `文件` 或 `文件#锚点` 是否存在，返回 None 或原因码。

    文件路径相对 `code/shiguang/track-a/a19/` 解析（ARTIFACTS 目录放构造示例工件）；
    锚点按 Markdown 标题文字匹配（不区分大小写）；JSON 文件只查文件存在，不查锚点。
    """
    if not isinstance(value, str) or not value.strip():
        return "missing_evidence"
    text = value.strip()
    rel, anchor = text.split("#", 1) if "#" in text else (text, "")
    path = _resolve(rel, BASE)
    if not path.is_file():
        return "artifact_not_found"
    if anchor and path.suffix.lower() in (".md", ".markdown"):
        if anchor.strip().lower() not in _markdown_headings(path):
            return "locator_not_found"
    return None


def _load_contract() -> dict[str, Any]:
    if not CONTRACT_PATH.exists():
        raise InputError(f"契约文件不存在：{CONTRACT_PATH}")
    try:
        contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"契约文件不是合法 JSON：{CONTRACT_PATH}（{exc}）") from exc
    if not isinstance(contract, dict):
        raise InputError(f"契约文件顶层必须是对象：{CONTRACT_PATH}")
    example_params = contract.get("example_params")
    if not isinstance(example_params, dict):
        raise InputError("契约缺少 example_params（示例参数说明）")
    for key in ("window_days", "due_max_days"):
        value = example_params.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise InputError(f"契约 example_params.{key} 必须是正整数（示例参数）")
    return contract


def _checklist_categories() -> tuple[str, ...]:
    categories = _load_contract().get("checklist", {}).get("categories", DEFAULT_CATEGORIES)
    if not isinstance(categories, list) or not categories:
        raise InputError("契约缺少 checklist.categories")
    return tuple(str(c) for c in categories)


def _stage_result(
    stage: str,
    failed: list[dict[str, str]],
    skipped: list[dict[str, str]],
    passed: int,
) -> dict[str, Any]:
    if failed:
        status = "fail"
    elif skipped and passed:
        status = "ok_with_skip"
    elif skipped:
        status = "skip"
    else:
        status = "ok"
    return {
        "stage": stage,
        "status": status,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "note": EXAMPLE_NOTICE,
    }


def check_checklist(data: dict[str, Any]) -> dict[str, Any]:
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise InputError("清单夹具缺少非空 `items` 列表")
    categories = _checklist_categories()
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    present_categories: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            raise InputError("清单项必须是对象")
        item_id = str(item.get("item_id") or "?")
        if not item_id.startswith("LK"):
            failed.append({"id": item_id, "field": "item_id", "reason": "prefix_not_LK"})
        if item_id in seen:
            failed.append({"id": item_id, "field": "item_id", "reason": "duplicate_item_id"})
            continue
        seen.add(item_id)
        before = len(failed)
        for field in ("category", "check", "owner", "status"):
            if not _nonempty(item.get(field)):
                failed.append({"id": item_id, "field": field, "reason": f"missing_{field}"})
        category = item.get("category")
        if _nonempty(category):
            if str(category) not in categories:
                failed.append({"id": item_id, "field": "category", "reason": "invalid_category"})
            else:
                present_categories.add(str(category))
        status = item.get("status")
        if status not in ("done", "pending", "na"):
            failed.append({"id": item_id, "field": "status", "reason": "invalid_status"})
        elif status == "done":
            evidence = item.get("evidence")
            if not _nonempty(evidence):
                failed.append({"id": item_id, "field": "evidence", "reason": "done_without_evidence"})
            else:
                problem = evidence_problem(evidence)
                if problem:
                    failed.append({"id": item_id, "field": "evidence", "reason": problem})
        elif status == "pending":
            failed.append({"id": item_id, "field": "status", "reason": "pending_not_closed"})
        elif status == "na":
            if _nonempty(item.get("reason")):
                skipped.append({"id": item_id, "reason": str(item.get("reason"))})
            else:
                failed.append({"id": item_id, "field": "reason", "reason": "na_without_reason"})
        if len(failed) == before and status == "done":
            passed += 1
    for category in categories:
        if category not in present_categories:
            failed.append({"id": "categories", "field": "category", "reason": f"missing_category_{category}"})
    return _stage_result("checklist", failed, skipped, passed)


def _check_action(entry: dict[str, Any], failed: list[dict[str, str]]) -> str:
    action_id = str(entry.get("action_id") or "?")
    if not action_id.startswith("RR"):
        failed.append({"id": action_id, "field": "action_id", "reason": "prefix_not_RR"})
    for field in ("owner", "due", "status"):
        if not _nonempty(entry.get(field)):
            failed.append({"id": action_id, "field": field, "reason": f"missing_{field}"})
    status = entry.get("status")
    if status not in ("open", "in_progress", "closed"):
        failed.append({"id": action_id, "field": "status", "reason": "invalid_status"})
    elif status == "closed":
        if not _nonempty(entry.get("verification")):
            failed.append({"id": action_id, "field": "verification", "reason": "closed_without_verification"})
    elif not _nonempty(entry.get("verification")):
        failed.append({"id": action_id, "field": "verification", "reason": "missing_verification"})
    return action_id


def check_retro(data: dict[str, Any]) -> dict[str, Any]:
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    retro_id = str(data.get("retro_id") or "?")
    if not retro_id.startswith("RR"):
        failed.append({"id": retro_id, "field": "retro_id", "reason": "prefix_not_RR"})
    for field in ("window", "conclusion", "limitation", "next_step"):
        if not _nonempty(data.get(field)):
            failed.append({"id": retro_id, "field": field, "reason": f"missing_{field}"})
    actions = data.get("action_items")
    if not isinstance(actions, list) or not actions:
        failed.append({"id": retro_id, "field": "action_items", "reason": "missing_action_items"})
        actions = []
    seen: set[str] = set()
    for entry in actions:
        if not isinstance(entry, dict):
            raise InputError("行动项必须是对象")
        action_id = _check_action(entry, failed)
        if action_id in seen:
            failed.append({"id": action_id, "field": "action_id", "reason": "duplicate_action_id"})
        seen.add(action_id)
    passed = 0 if failed else 1
    return _stage_result("retro", failed, skipped, passed)


def _check_claim(entry: dict[str, Any], failed: list[dict[str, str]]) -> tuple[str, str]:
    claim_id = str(entry.get("claim_id") or "?")
    if not claim_id.startswith("EC"):
        failed.append({"id": claim_id, "field": "claim_id", "reason": "prefix_not_EC"})
    status = entry.get("status")
    if status not in ("supported", "partial", "unverified"):
        failed.append({"id": claim_id, "field": "status", "reason": "invalid_status"})
    for field in ("claim", "limitation", "can_say", "cannot_say"):
        if not _nonempty(entry.get(field)):
            failed.append({"id": claim_id, "field": field, "reason": f"missing_{field}"})
    evidence = entry.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        failed.append({"id": claim_id, "field": "evidence", "reason": "missing_evidence"})
    else:
        for idx, item in enumerate(evidence):
            if not isinstance(item, dict) or not _nonempty(item.get("artifact")) or not _nonempty(item.get("locator")):
                failed.append({"id": claim_id, "field": f"evidence[{idx}]", "reason": "missing_artifact_or_locator"})
                continue
            locator = str(item.get("locator")).strip()
            joined = f"{str(item.get('artifact')).strip()}{locator if locator.startswith('#') else '#' + locator}"
            problem = evidence_problem(joined)
            if problem:
                failed.append({"id": claim_id, "field": f"evidence[{idx}]", "reason": problem})
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": claim_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return claim_id, str(status or "")


def check_claims(data: dict[str, Any]) -> dict[str, Any]:
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        raise InputError("结论夹具缺少非空 `claims` 列表")
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in claims:
        if not isinstance(entry, dict):
            raise InputError("结论条目必须是对象")
        before = len(failed)
        claim_id, status = _check_claim(entry, failed)
        if claim_id in seen:
            failed.append({"id": claim_id, "field": "claim_id", "reason": "duplicate_claim_id"})
        seen.add(claim_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": claim_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("claims", failed, skipped, passed)


def check_portfolio(data: dict[str, Any]) -> dict[str, Any]:
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        raise InputError("作品集夹具缺少非空 `entries` 列表")
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    slots: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise InputError("作品集条目必须是对象")
        slot = str(entry.get("slot") or "?")
        if slot not in REQUIRED_SLOTS:
            failed.append({"id": slot, "field": "slot", "reason": "unknown_slot"})
            continue
        if slot in slots:
            failed.append({"id": slot, "field": "slot", "reason": "duplicate_slot"})
            continue
        slots[slot] = entry
    for slot in REQUIRED_SLOTS:
        if slot not in slots:
            failed.append({"id": slot, "field": "slot", "reason": "missing_slot"})
    for slot, entry in slots.items():
        before = len(failed)
        if not _nonempty(entry.get("path")):
            failed.append({"id": slot, "field": "path", "reason": "missing_path"})
        else:
            path = entry.get("path")
            problem = evidence_problem(path)
            if problem:
                reason = "path_not_found" if problem != "missing_evidence" else "missing_path"
                failed.append({"id": slot, "field": "path", "reason": reason})
        if slot in RUN_STEPS_SLOTS and not _nonempty(entry.get("run_steps")):
            failed.append({"id": slot, "field": "run_steps", "reason": "missing_local_run_steps"})
        if not _nonempty(entry.get("answers_question")):
            failed.append({"id": slot, "field": "answers_question", "reason": "missing_answers_question"})
        evidence = entry.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            failed.append({"id": slot, "field": "evidence", "reason": "missing_evidence"})
        else:
            for idx, item in enumerate(evidence):
                problem = evidence_problem(item)
                if problem:
                    failed.append({"id": slot, "field": f"evidence[{idx}]", "reason": problem})
        if len(failed) == before:
            passed += 1
    story = data.get("project_story")
    if not isinstance(story, dict):
        failed.append({"id": "project_story", "field": "project_story", "reason": "missing_project_story"})
    else:
        for field in STORY_FIELDS + STORY_BOUNDARY:
            if not _nonempty(story.get(field)):
                failed.append({"id": "project_story", "field": field, "reason": f"missing_{field}"})
    return _stage_result("portfolio", failed, skipped, passed)


STAGE_HANDLERS = {
    "checklist": ("launch_plan_ok.json", check_checklist),
    "retro": ("retro_ok.json", check_retro),
    "claims": ("claims_ok.json", check_claims),
    "portfolio": ("portfolio_ok.json", check_portfolio),
}
STAGE_ORDER = ["checklist", "retro", "claims", "portfolio"]


def combine_status(statuses: list[str]) -> str:
    if any(s == "fail" for s in statuses):
        return "fail"
    if any(s == "ok_with_skip" for s in statuses):
        return "ok_with_skip"
    if any(s == "skip" for s in statuses):
        return "ok_with_skip" if any(s == "ok" for s in statuses) else "skip"
    return "ok"


def run_stage(stage: str, fixture_path: Path) -> dict[str, Any]:
    if stage not in STAGE_HANDLERS:
        raise InputError(f"未知阶段：{stage}")
    data = _load_json(fixture_path)
    return STAGE_HANDLERS[stage][1](data)


def run_summary(fixtures_dir: Path) -> dict[str, Any]:
    if not fixtures_dir.is_dir():
        raise InputError(f"夹具目录不存在：{fixtures_dir}")
    stages: list[dict[str, Any]] = []
    for stage in STAGE_ORDER:
        name = STAGE_HANDLERS[stage][0]
        stages.append(run_stage(stage, fixtures_dir / name))
    status = combine_status([s["status"] for s in stages])
    failed = [f for s in stages for f in s["failed"]]
    skipped = [f for s in stages for f in s["skipped"]]
    return {
        "stage": "summary",
        "status": status,
        "stages": {s["stage"]: s["status"] for s in stages},
        "passed": sum(s["passed"] for s in stages),
        "failed": failed,
        "skipped": skipped,
        "note": EXAMPLE_NOTICE,
    }


def _emit(payload: dict[str, Any], out: str | None) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        target = Path(out)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _exit_for(status: str) -> int:
    return 0 if status == "ok" else 1


def cmd_stage(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    stage = args.stage_name
    default_name, _ = STAGE_HANDLERS[stage]
    if args.fixture:
        fixture_path = _resolve(args.fixture, cwd)
    elif args.fixtures:
        fixture_path = _resolve(args.fixtures, cwd) / default_name
    else:
        fixture_path = DEFAULT_FIXTURES / default_name
    payload = run_stage(stage, fixture_path)
    _emit(payload, args.out)
    return _exit_for(payload["status"])


def cmd_summary(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    fixtures_dir = _resolve(args.fixtures, cwd) if args.fixtures else DEFAULT_FIXTURES
    payload = run_summary(fixtures_dir)
    _emit(payload, args.out)
    return _exit_for(payload["status"])


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A19 上线复盘与作品集检查（静态 JSON 夹具）")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("checklist", "上线清单检查"),
        ("retro", "上线复盘与行动项检查"),
        ("claims", "结论/证据链检查"),
        ("portfolio", "作品集四入口与项目故事检查"),
        ("summary", "四阶段汇总"),
    ]:
        sub = subparsers.add_parser(name, help=desc)
        sub.add_argument("--fixture", default=None, help="单个夹具文件（相对路径按调用者 cwd 解析）")
        sub.add_argument("--fixtures", default=None, help="夹具目录（相对路径按调用者 cwd 解析）")
        sub.add_argument("--out", default=None, help="写入路径")
        sub.set_defaults(func=cmd_summary if name == "summary" else cmd_stage, stage_name=name)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        return int(args.func(args))
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
