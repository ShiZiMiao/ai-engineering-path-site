"""A20 简历与项目讲述检查（静态 JSON 夹具）。

本模块只做构造夹具上的规则检查：简历项目条目与量化四件套（bullets）、
STAR 项目讲述（star）、常见追问与证据对齐（followups）与整包汇总（summary）。
夹具是**静态 JSON 测试夹具/构造示例，不是数据集、不是招聘材料/面试记录，
不进入案例圣经**；阈值、窗口、状态是**示例参数，不是招聘标准或公司流程**；
不联网、不调用招聘/面试/ATS 平台 API、不使用 GPU、不需要 API key。
夹具只读；手工改动请复制到 out/ 副本后再传 --fixture/--fixtures。

退出码：0 仅当 status="ok"；1 ok_with_skip/skip/fail；2 参数/输入/夹具错误（stderr error:）。
输出 JSON 字段：stage、status、passed、failed（id/field/reason）、skipped（id/reason）、note；
summary 另有 stages（各阶段 status）。检查规则读取 fixtures/contract.json。
STAR 只查 S/T/A/R 四段、证据、角色与 1 分钟版一致；不查 Learning。
量化只查基线/口径版本/时间窗/证据指针四件套，不因缺区间判 fail。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_FIXTURES = BASE / "fixtures"
CONTRACT_PATH = DEFAULT_FIXTURES / "contract.json"
EXAMPLE_NOTICE = (
    "静态 JSON 测试夹具/构造示例，不是数据集、不是招聘材料/面试记录，"
    "不进入案例圣经；示例参数不是招聘标准或公司流程，不构成招聘、面试或就业结论"
)
DEFAULT_BULLET_FIELDS = (
    "bullet_id",
    "project",
    "role",
    "scope",
    "role_basis",
    "action",
    "result",
    "baseline",
    "metric_definition",
    "window",
    "evidence",
    "limitation",
    "status",
)
DEFAULT_FOUR_REQUIRED = ("baseline", "metric_definition", "window", "evidence")
DEFAULT_ROLE_BASIS = ("independent", "on_existing_baseline", "reproduce")
DEFAULT_BULLET_STATUSES = ("verified", "unverified")
DEFAULT_OVERCLAIM_MARKERS = ("上线系统", "提升 30%", "保证录用")
DEFAULT_ROLE_MARKERS = ("独立完成团队", "独立搭建整个团队")
DEFAULT_STAR_FIELDS = (
    "star_id",
    "project_ref",
    "situation",
    "task",
    "action",
    "result",
    "result_conclusion",
    "role",
    "evidence",
    "can_say",
    "cannot_say",
    "unverified",
    "one_minute",
    "status",
)
DEFAULT_STAR_SEGMENTS = ("situation", "task", "action", "result")
DEFAULT_ONE_MINUTE_FIELDS = ("situation", "task", "action", "result", "result_conclusion")
DEFAULT_STAR_STATUSES = ("verified", "unverified")
DEFAULT_FOLLOWUP_FIELDS = (
    "followup_id",
    "bullet_ref",
    "category",
    "question",
    "question_topic",
    "answer",
    "evidence",
    "limitation",
    "status",
)
DEFAULT_FOLLOWUP_STATUSES = ("answered", "partial", "unverified")
DEFAULT_CATEGORIES = (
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
    """读取 Markdown 文件的标题文本（小写、去首尾空白、去反引号）。"""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return set()
    return {m.group(1).replace("`", "").strip().lower() for m in re.finditer(r"(?m)^#{1,6}\s+(.+?)\s*$", text)}


def evidence_problem(artifact: Any, locator: Any, base: Path | None = None) -> str | None:
    """检查证据（工件 + 字段位置）是否存在，返回 None 或原因码。

    工件路径相对 `code/shiguang/track-a/a20/` 解析（`artifacts/` 放构造示例工件）；
    locator 以 `#` 开头或直接给锚点名；锚点按 Markdown 标题文字匹配（不区分大小写），
    仅 `.md` 文件检查锚点，JSON 等非 Markdown 文件只查文件存在。
    """
    if not isinstance(artifact, str) or not artifact.strip():
        return "missing_artifact"
    if not isinstance(locator, str) or not locator.strip():
        return "missing_locator"
    path = _resolve(artifact.strip(), base or BASE)
    if not path.is_file():
        return "artifact_not_found"
    locator_text = locator.strip()
    anchor = locator_text[1:] if locator_text.startswith("#") else locator_text
    if anchor.strip() and path.suffix.lower() in (".md", ".markdown"):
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
    window_days = example_params.get("window_days")
    if not isinstance(window_days, int) or isinstance(window_days, bool) or window_days <= 0:
        raise InputError("契约 example_params.window_days 必须是正整数（示例参数）")
    for section in ("bullets", "star", "followups"):
        if not isinstance(contract.get(section), dict):
            raise InputError(f"契约缺少 {section} 段")
    return contract


def _section(contract: dict[str, Any], name: str) -> dict[str, Any]:
    section = contract.get(name)
    if not isinstance(section, dict):
        raise InputError(f"契约缺少 {name} 段")
    return section


def _field_list(contract: dict[str, Any], section: str, key: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = _section(contract, section).get(key, list(default))
    if not isinstance(raw, list) or not raw:
        raise InputError(f"契约 {section}.{key} 必须是非空列表")
    return tuple(str(item) for item in raw)


def _markers(contract: dict[str, Any], section: str, key: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = _section(contract, section).get(key, list(default))
    if not isinstance(raw, list):
        raise InputError(f"契约 {section}.{key} 必须是列表")
    return tuple(str(item) for item in raw)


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
        "note": EXAMPLE_NOTICE,
    }


def _check_evidence(entry_id: str, evidence: Any, failed: list[dict[str, str]]) -> None:
    if not isinstance(evidence, list) or not evidence:
        failed.append({"id": entry_id, "field": "evidence", "reason": "missing_evidence"})
        return
    for idx, item in enumerate(evidence):
        if not isinstance(item, dict):
            failed.append({"id": entry_id, "field": f"evidence[{idx}]", "reason": "missing_artifact_or_locator"})
            continue
        problem = evidence_problem(item.get("artifact"), item.get("locator"))
        if problem in ("missing_artifact", "missing_locator"):
            failed.append({"id": entry_id, "field": f"evidence[{idx}]", "reason": "missing_artifact_or_locator"})
        elif problem:
            failed.append({"id": entry_id, "field": f"evidence[{idx}]", "reason": problem})


def _check_bullet(entry: dict[str, Any], contract: dict[str, Any], failed: list[dict[str, str]]) -> tuple[str, str]:
    bullet_id = str(entry.get("bullet_id") or "?")
    if not bullet_id.startswith("RB"):
        failed.append({"id": bullet_id, "field": "bullet_id", "reason": "prefix_not_RB"})
    statuses = _field_list(contract, "bullets", "statuses", DEFAULT_BULLET_STATUSES)
    status = entry.get("status")
    if status not in statuses:
        failed.append({"id": bullet_id, "field": "status", "reason": "invalid_status"})
    required = tuple(
        dict.fromkeys(
            _field_list(contract, "bullets", "required_fields", DEFAULT_BULLET_FIELDS)
            + _field_list(contract, "bullets", "four_required", DEFAULT_FOUR_REQUIRED)
        )
    )
    for field in required:
        if field == "evidence":
            continue
        if not _nonempty(entry.get(field)):
            failed.append({"id": bullet_id, "field": field, "reason": f"missing_{field}"})
    role_basis = entry.get("role_basis")
    allowed = _field_list(contract, "bullets", "role_basis_allowed", DEFAULT_ROLE_BASIS)
    if _nonempty(role_basis) and str(role_basis) not in allowed:
        failed.append({"id": bullet_id, "field": "role_basis", "reason": "invalid_role_basis"})
    _check_evidence(bullet_id, entry.get("evidence"), failed)
    role_text = str(entry.get("role") or "")
    for marker in _markers(contract, "bullets", "role_overclaim_markers", DEFAULT_ROLE_MARKERS):
        if marker and marker in role_text:
            failed.append({"id": bullet_id, "field": "role", "reason": "role_overclaim"})
            break
    result_text = str(entry.get("result") or "")
    for marker in _markers(contract, "bullets", "overclaim_markers", DEFAULT_OVERCLAIM_MARKERS):
        if marker and marker in result_text:
            failed.append({"id": bullet_id, "field": "result", "reason": "overclaim_marker"})
            break
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": bullet_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return bullet_id, str(status or "")


def check_bullets(data: dict[str, Any]) -> dict[str, Any]:
    bullets = data.get("bullets")
    if not isinstance(bullets, list) or not bullets:
        raise InputError("简历条目夹具缺少非空 `bullets` 列表")
    contract = _load_contract()
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in bullets:
        if not isinstance(entry, dict):
            raise InputError("简历条目必须是对象")
        before = len(failed)
        bullet_id, status = _check_bullet(entry, contract, failed)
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


def _check_star(entry: dict[str, Any], contract: dict[str, Any], failed: list[dict[str, str]]) -> tuple[str, str]:
    star_id = str(entry.get("star_id") or "?")
    if not star_id.startswith("ST"):
        failed.append({"id": star_id, "field": "star_id", "reason": "prefix_not_ST"})
    statuses = _field_list(contract, "star", "statuses", DEFAULT_STAR_STATUSES)
    status = entry.get("status")
    if status not in statuses:
        failed.append({"id": star_id, "field": "status", "reason": "invalid_status"})
    required = tuple(
        dict.fromkeys(
            _field_list(contract, "star", "required_fields", DEFAULT_STAR_FIELDS)
            + _field_list(contract, "star", "segments", DEFAULT_STAR_SEGMENTS)
        )
    )
    for field in required:
        if field in ("evidence", "one_minute"):
            continue
        if not _nonempty(entry.get(field)):
            failed.append({"id": star_id, "field": field, "reason": f"missing_{field}"})
    _check_evidence(star_id, entry.get("evidence"), failed)
    one_minute = entry.get("one_minute")
    one_minute_fields = _field_list(contract, "star", "one_minute_fields", DEFAULT_ONE_MINUTE_FIELDS)
    if not isinstance(one_minute, dict):
        failed.append({"id": star_id, "field": "one_minute", "reason": "missing_one_minute"})
    else:
        for field in one_minute_fields:
            if not _nonempty(one_minute.get(field)):
                failed.append({"id": star_id, "field": f"one_minute.{field}", "reason": f"missing_one_minute_{field}"})
        short_conc = one_minute.get("result_conclusion")
        long_conc = entry.get("result_conclusion")
        if _nonempty(short_conc) and _nonempty(long_conc):
            if str(short_conc).strip() != str(long_conc).strip():
                failed.append(
                    {"id": star_id, "field": "one_minute.result_conclusion", "reason": "short_version_mismatch"}
                )
    role_text = str(entry.get("role") or "")
    for marker in _markers(contract, "star", "role_overclaim_markers", DEFAULT_ROLE_MARKERS):
        if marker and marker in role_text:
            failed.append({"id": star_id, "field": "role", "reason": "role_overclaim"})
            break
    result_text = str(entry.get("result") or "")
    for marker in _markers(contract, "star", "overclaim_markers", DEFAULT_OVERCLAIM_MARKERS):
        if marker and marker in result_text:
            failed.append({"id": star_id, "field": "result", "reason": "overclaim_marker"})
            break
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": star_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return star_id, str(status or "")


def check_star(data: dict[str, Any]) -> dict[str, Any]:
    stars = data.get("stars")
    if not isinstance(stars, list) or not stars:
        raise InputError("STAR 夹具缺少非空 `stars` 列表")
    contract = _load_contract()
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in stars:
        if not isinstance(entry, dict):
            raise InputError("STAR 条目必须是对象")
        before = len(failed)
        star_id, status = _check_star(entry, contract, failed)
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


def _check_followup(entry: dict[str, Any], contract: dict[str, Any], failed: list[dict[str, str]]) -> tuple[str, str]:
    followup_id = str(entry.get("followup_id") or "?")
    if not followup_id.startswith("FQ"):
        failed.append({"id": followup_id, "field": "followup_id", "reason": "prefix_not_FQ"})
    categories = _field_list(contract, "followups", "categories", DEFAULT_CATEGORIES)
    category = entry.get("category")
    if not _nonempty(category) or str(category) not in categories:
        failed.append({"id": followup_id, "field": "category", "reason": "invalid_category"})
    topic = entry.get("question_topic")
    if _nonempty(topic):
        if str(topic) not in categories:
            failed.append({"id": followup_id, "field": "question_topic", "reason": "invalid_question_topic"})
        elif _nonempty(category) and str(topic) != str(category):
            failed.append({"id": followup_id, "field": "question_topic", "reason": "topic_mismatch"})
    statuses = _field_list(contract, "followups", "statuses", DEFAULT_FOLLOWUP_STATUSES)
    status = entry.get("status")
    if status not in statuses:
        failed.append({"id": followup_id, "field": "status", "reason": "invalid_status"})
    required = _field_list(contract, "followups", "required_fields", DEFAULT_FOLLOWUP_FIELDS)
    for field in required:
        if field in ("evidence", "category", "question_topic", "status"):
            continue
        if not _nonempty(entry.get(field)):
            failed.append({"id": followup_id, "field": field, "reason": f"missing_{field}"})
    bullet_ref = entry.get("bullet_ref")
    if _nonempty(bullet_ref) and not str(bullet_ref).startswith("RB"):
        failed.append({"id": followup_id, "field": "bullet_ref", "reason": "prefix_not_RB"})
    _check_evidence(followup_id, entry.get("evidence"), failed)
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": followup_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return followup_id, str(status or "")


def check_followups(data: dict[str, Any]) -> dict[str, Any]:
    followups = data.get("followups")
    if not isinstance(followups, list) or not followups:
        raise InputError("追问夹具缺少非空 `followups` 列表")
    contract = _load_contract()
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in followups:
        if not isinstance(entry, dict):
            raise InputError("追问条目必须是对象")
        before = len(failed)
        followup_id, status = _check_followup(entry, contract, failed)
        if followup_id in seen:
            failed.append({"id": followup_id, "field": "followup_id", "reason": "duplicate_followup_id"})
        seen.add(followup_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": followup_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("followups", failed, skipped, passed)


STAGE_HANDLERS = {
    "bullets": ("resume_ok.json", check_bullets),
    "star": ("star_ok.json", check_star),
    "followups": ("followups_ok.json", check_followups),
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
    parser = argparse.ArgumentParser(description="A20 简历与项目讲述检查（静态 JSON 夹具）")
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
