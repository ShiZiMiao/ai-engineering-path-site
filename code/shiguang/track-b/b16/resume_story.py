"""b16 简历与项目讲述检查（静态 JSON 夹具）。

本脚本只做构造夹具上的规则检查：简历项目条目（bullets）、STAR 项目讲述（star）、
常见追问与证据对齐（followups）与整包汇总（summary）。
夹具是**测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经**；
阈值、窗口、状态是**示例参数，不是招聘标准、不是公司流程**；不联网、不调用招聘/面试/ATS 平台 API、
不使用 GPU、不需要 API key。夹具只读；手工改动请复制到 out/ 副本后再传 --fixture/--fixtures。

退出码：0 仅当 status="ok"；1 ok_with_skip/skip/fail；2 参数/输入/夹具错误（stderr error:）。
输出 JSON 字段：stage、status、passed、failed（id/field/reason）、skipped（id/reason）、note；
summary 另有 stages（各阶段 status）。检查规则读取 fixtures/contract.json（必填字段、四件套、状态值、
STAR 分段、追问类别与角色/过度声称检查词），未写时回退到内置默认值。
STAR 只查 S/T/A/R 四段与证据、角色、两版一致；不查 Learning。量化只查基线/口径版本/时间窗/证据指针
四件套，不因缺区间判 fail。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_FIXTURES = BASE / "fixtures"
CONTRACT_PATH = DEFAULT_FIXTURES / "contract.json"
DATA_NOTE = "构造夹具/示例参数，不是招聘标准、不是公司流程、不是投递或面试结论"
DEFAULT_FOUR_REQUIRED = ("baseline", "metric_definition", "window", "evidence")
DEFAULT_STAR_SEGMENTS = ("situation", "task", "action", "result")
STAR_BOUNDARY = ("role", "evidence", "can_say", "cannot_say", "unverified")
DEFAULT_BULLET_FIELDS = (
    "project",
    "role",
    "scope",
    "action",
    "result",
    "baseline",
    "metric_definition",
    "window",
    "evidence",
    "limitation",
)
DEFAULT_BULLET_STATUSES = ("verified", "unverified")
DEFAULT_STAR_FIELDS = (
    "project_ref",
    "situation",
    "task",
    "action",
    "result",
    "role",
    "evidence",
    "can_say",
    "cannot_say",
    "unverified",
    "short_conclusion",
    "long_conclusion",
)
DEFAULT_STAR_STATUSES = ("verified", "unverified")
DEFAULT_FOLLOWUP_FIELDS = ("bullet_ref", "category", "question", "answer", "evidence", "limitation")
DEFAULT_FOLLOWUP_STATUSES = ("answered", "partial", "unverified")
FOLLOWUP_CATEGORIES = (
    "data_split",
    "baseline",
    "metric",
    "offline_online",
    "reproducibility",
    "tradeoff_cost",
    "launch_scope",
    "compliance_privacy",
    "failure_limit",
)
DEFAULT_ROLE_MARKERS = ("独立完成团队", "独立搭建团队")
DEFAULT_RESULT_MARKERS = ("上线系统", "提升 30%", "保证录用")
CONTRACT_CACHE: dict[str, Any] = {}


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


def _load_contract() -> dict[str, Any]:
    if CONTRACT_CACHE:
        return CONTRACT_CACHE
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
    value = example_params.get("window_days")
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise InputError("契约 example_params.window_days 必须是正整数（示例参数）")
    bullets = contract.get("bullets")
    if not isinstance(bullets, dict) or not isinstance(bullets.get("four_required"), list):
        raise InputError("契约缺少 bullets.four_required")
    star = contract.get("star")
    if not isinstance(star, dict) or not isinstance(star.get("segments"), list):
        raise InputError("契约缺少 star.segments")
    followups = contract.get("followups")
    if not isinstance(followups, dict) or not isinstance(followups.get("categories"), list):
        raise InputError("契约缺少 followups.categories")
    CONTRACT_CACHE.clear()
    CONTRACT_CACHE.update(contract)
    return contract


def _section(name: str) -> dict[str, Any]:
    section = _load_contract().get(name)
    if not isinstance(section, dict):
        raise InputError(f"契约缺少 {name} 段")
    return section


def _field_list(section: str, key: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = _section(section).get(key, list(default))
    if not isinstance(raw, list) or not raw:
        raise InputError(f"契约 {section}.{key} 必须是非空列表")
    return tuple(str(item) for item in raw)


def _bullet_fields() -> tuple[str, ...]:
    return _field_list("bullets", "required_fields", DEFAULT_BULLET_FIELDS)


def _bullet_four_required() -> tuple[str, ...]:
    return _field_list("bullets", "four_required", DEFAULT_FOUR_REQUIRED)


def _bullet_statuses() -> tuple[str, ...]:
    return _field_list("bullets", "statuses", DEFAULT_BULLET_STATUSES)


def _star_fields() -> tuple[str, ...]:
    return _field_list("star", "required_fields", DEFAULT_STAR_FIELDS)


def _star_segments() -> tuple[str, ...]:
    return _field_list("star", "segments", DEFAULT_STAR_SEGMENTS)


def _star_statuses() -> tuple[str, ...]:
    return _field_list("star", "statuses", DEFAULT_STAR_STATUSES)


def _followup_fields() -> tuple[str, ...]:
    return _field_list("followups", "required_fields", DEFAULT_FOLLOWUP_FIELDS)


def _followup_statuses() -> tuple[str, ...]:
    return _field_list("followups", "statuses", DEFAULT_FOLLOWUP_STATUSES)


def _categories() -> tuple[str, ...]:
    raw = _section("followups").get("categories", list(FOLLOWUP_CATEGORIES))
    if not isinstance(raw, list) or not raw:
        raise InputError("契约 followups.categories 必须是非空列表")
    return tuple(str(c) for c in raw)


def _role_markers() -> tuple[str, ...]:
    raw = _section("bullets").get("role_overclaim_markers", list(DEFAULT_ROLE_MARKERS))
    return tuple(str(m) for m in raw)


def _result_markers() -> tuple[str, ...]:
    raw = _section("bullets").get("overclaim_markers", list(DEFAULT_RESULT_MARKERS))
    return tuple(str(m) for m in raw)


def _stage_result(
    stage: str, failed: list[dict[str, str]], skipped: list[dict[str, str]], passed: int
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
        "note": DATA_NOTE,
    }


def _check_evidence(entry_id: str, field: str, evidence: Any, failed: list[dict[str, str]]) -> None:
    if not isinstance(evidence, list) or not evidence:
        failed.append({"id": entry_id, "field": field, "reason": f"missing_{field}"})
        return
    for idx, item in enumerate(evidence):
        if not isinstance(item, dict) or not _nonempty(item.get("artifact")) or not _nonempty(item.get("locator")):
            failed.append({"id": entry_id, "field": f"{field}[{idx}]", "reason": "missing_artifact_or_locator"})


def _check_bullet(entry: dict[str, Any], failed: list[dict[str, str]]) -> tuple[str, str]:
    bullet_id = str(entry.get("bullet_id") or "?")
    if not bullet_id.startswith("RB"):
        failed.append({"id": bullet_id, "field": "bullet_id", "reason": "prefix_not_RB"})
    status = entry.get("status")
    if status not in _bullet_statuses():
        failed.append({"id": bullet_id, "field": "status", "reason": "invalid_status"})
    required = tuple(dict.fromkeys(_bullet_fields() + _bullet_four_required()))
    for field in required:
        if field == "evidence":
            continue
        if not _nonempty(entry.get(field)):
            failed.append({"id": bullet_id, "field": field, "reason": f"missing_{field}"})
    _check_evidence(bullet_id, "evidence", entry.get("evidence"), failed)
    role_text = str(entry.get("role") or "")
    for marker in _role_markers():
        if marker in role_text:
            failed.append({"id": bullet_id, "field": "role", "reason": "role_overclaim"})
            break
    result_text = str(entry.get("result") or "")
    for marker in _result_markers():
        if marker in result_text:
            failed.append({"id": bullet_id, "field": "result", "reason": "overclaim_marker"})
            break
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": bullet_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return bullet_id, str(status or "")


def check_bullets(data: dict[str, Any]) -> dict[str, Any]:
    bullets = data.get("bullets")
    if not isinstance(bullets, list) or not bullets:
        raise InputError("简历条目夹具缺少非空 `bullets` 列表")
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in bullets:
        if not isinstance(entry, dict):
            raise InputError("简历条目必须是对象")
        before = len(failed)
        bullet_id, status = _check_bullet(entry, failed)
        if bullet_id in seen:
            failed.append({"id": bullet_id, "field": "bullet_id", "reason": "duplicate_bullet_id"})
        seen.add(bullet_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": bullet_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("bullets", failed, skipped, passed)


def _check_star(entry: dict[str, Any], failed: list[dict[str, str]]) -> tuple[str, str]:
    star_id = str(entry.get("star_id") or "?")
    if not star_id.startswith("ST"):
        failed.append({"id": star_id, "field": "star_id", "reason": "prefix_not_ST"})
    status = entry.get("status")
    if status not in _star_statuses():
        failed.append({"id": star_id, "field": "status", "reason": "invalid_status"})
    required = tuple(dict.fromkeys(_star_fields() + _star_segments() + STAR_BOUNDARY))
    for field in required:
        if field == "evidence":
            continue
        if not _nonempty(entry.get(field)):
            failed.append({"id": star_id, "field": field, "reason": f"missing_{field}"})
    _check_evidence(star_id, "evidence", entry.get("evidence"), failed)
    if entry.get("short_version_consistent") is not True:
        failed.append({"id": star_id, "field": "short_version_consistent", "reason": "short_version_inconsistent"})
    elif _nonempty(entry.get("short_conclusion")) and _nonempty(entry.get("long_conclusion")):
        if str(entry.get("short_conclusion")).strip() != str(entry.get("long_conclusion")).strip():
            failed.append({"id": star_id, "field": "short_conclusion", "reason": "short_version_mismatch"})
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": star_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return star_id, str(status or "")


def check_star(data: dict[str, Any]) -> dict[str, Any]:
    stars = data.get("stars")
    if not isinstance(stars, list) or not stars:
        raise InputError("STAR 夹具缺少非空 `stars` 列表")
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in stars:
        if not isinstance(entry, dict):
            raise InputError("STAR 条目必须是对象")
        before = len(failed)
        star_id, status = _check_star(entry, failed)
        if star_id in seen:
            failed.append({"id": star_id, "field": "star_id", "reason": "duplicate_star_id"})
        seen.add(star_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": star_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("star", failed, skipped, passed)


def _check_followup(
    entry: dict[str, Any], categories: tuple[str, ...], failed: list[dict[str, str]]
) -> tuple[str, str]:
    qa_id = str(entry.get("qa_id") or "?")
    if not qa_id.startswith("QA"):
        failed.append({"id": qa_id, "field": "qa_id", "reason": "prefix_not_QA"})
    category = entry.get("category")
    if not _nonempty(category) or str(category) not in categories:
        failed.append({"id": qa_id, "field": "category", "reason": "invalid_category"})
    status = entry.get("status")
    if status not in _followup_statuses():
        failed.append({"id": qa_id, "field": "status", "reason": "invalid_status"})
    for field in _followup_fields():
        if field in ("evidence", "category"):
            continue
        if not _nonempty(entry.get(field)):
            failed.append({"id": qa_id, "field": field, "reason": f"missing_{field}"})
    _check_evidence(qa_id, "evidence", entry.get("evidence"), failed)
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": qa_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return qa_id, str(status or "")


def check_followups(data: dict[str, Any]) -> dict[str, Any]:
    followups = data.get("followups")
    if not isinstance(followups, list) or not followups:
        raise InputError("追问夹具缺少非空 `followups` 列表")
    categories = _categories()
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in followups:
        if not isinstance(entry, dict):
            raise InputError("追问条目必须是对象")
        before = len(failed)
        qa_id, status = _check_followup(entry, categories, failed)
        if qa_id in seen:
            failed.append({"id": qa_id, "field": "qa_id", "reason": "duplicate_qa_id"})
        seen.add(qa_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": qa_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("followups", failed, skipped, passed)


STAGE_HANDLERS = {
    "bullets": ("fixture_resume.json", check_bullets),
    "star": ("fixture_star.json", check_star),
    "followups": ("fixture_followups.json", check_followups),
}
STAGE_ORDER = ["bullets", "star", "followups"]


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
        "note": DATA_NOTE,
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
    parser = argparse.ArgumentParser(description="b16 简历与项目讲述检查（静态 JSON 夹具）")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("bullets", "简历项目条目与量化四件套检查"),
        ("star", "STAR 项目讲述检查"),
        ("followups", "常见追问与证据对齐检查"),
        ("summary", "三阶段汇总"),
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
