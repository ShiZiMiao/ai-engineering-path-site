"""A21 面试：本方向八股与业务场景 离线检查（静态 JSON 夹具）。

本模块只做构造夹具上的规则检查：概念追问（concepts）、业务场景题（scenarios）、
表达与模拟回答（expression）与整包汇总（summary）。
夹具是**静态 JSON 测试夹具/构造示例，不是数据集、不是题库、不是公司面经，
不进入案例圣经**；示例参数是**示例参数，不是面试评分标准、不是招聘标准、不是公司流程**；
不联网、不调用面试/招聘/ATS 平台 API、不使用 GPU、不需要 API key。
夹具只读；手工改动请复制到 out/ 副本后再传 --fixture/--fixtures。

退出码：0 仅当 status="ok"；1 ok_with_skip/skip/fail；2 参数/输入/夹具错误（stderr error:）。
输出 JSON 字段：stage、status、passed、failed（id/field/reason）、skipped（id/reason）、note；
summary 另有 stages（各阶段 status）。检查规则读取 fixtures/contract.json（必填字段、topic 与
scenario_type 枚举、steps 规则、状态值与检查词）；只查结构/字段/枚举/步骤/检查词，不评判
主观“答案质量”，不出分数；ref 存在性由 practice.py 的 align_answers 与挑战 1 校验。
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
DATA_NOTE = (
    "静态 JSON 测试夹具/构造示例，不是数据集、不是题库、不是公司面经，不进入案例圣经；"
    "示例参数，不是面试评分标准、不是招聘标准、不是公司流程"
)

DEFAULT_TOPICS = (
    "rag_retrieval",
    "agent_tools",
    "safety_guardrails",
    "backend_fullstack",
    "cost_latency",
    "eval_data",
    "deploy_monitor_compliance",
)
DEFAULT_SCENARIO_TYPES = (
    "rag_answer_issue",
    "agent_tool_failure",
    "cost_latency_overrun",
    "security_privacy",
    "eval_regression",
    "launch_growth_rollout",
)
DEFAULT_ALLOWED_STEPS = ("clarify", "conclusion", "mechanism", "business_landing", "boundary")
DEFAULT_REQUIRED_STEPS = ("conclusion", "mechanism", "boundary")
DEFAULT_MIN_STEPS = 4

DEFAULT_CONCEPT_FIELDS = (
    "question_id",
    "topic",
    "question",
    "one_line_conclusion",
    "mechanism",
    "business_landing",
    "pitfall",
    "boundary",
    "source_ref",
    "status",
)
DEFAULT_SCENARIO_FIELDS = (
    "scenario_id",
    "scenario_type",
    "goal",
    "constraints",
    "metric_definition",
    "baseline",
    "data_label",
    "plan",
    "evaluation",
    "guardrail",
    "risks",
    "boundary",
    "status",
)
DEFAULT_EXPRESSION_FIELDS = (
    "answer_id",
    "ref",
    "steps",
    "conclusion",
    "evidence_or_mechanism",
    "source_ref",
    "limitation",
    "unverified",
    "status",
)
DEFAULT_STATUSES = ("answered", "partial", "unverified")
DEFAULT_OVERCLAIM_MARKERS = ("零幻觉", "绝对安全", "肯定合规", "提升 30%", "保证录用")
DEFAULT_REDLINE_MARKERS = ("保证录用", "包过", "内推", "月薪", "押题", "公司面经", "零幻觉", "绝对安全", "肯定合规")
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
    value = example_params.get("max_answer_seconds")
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise InputError("契约 example_params.max_answer_seconds 必须是正整数（示例参数）")
    for section in ("concepts", "scenarios", "expression"):
        if not isinstance(contract.get(section), dict):
            raise InputError(f"契约缺少 {section} 段")
    expressions = contract["expression"]
    allowed = expressions.get("allowed_steps")
    required = expressions.get("required_steps")
    min_steps = expressions.get("min_steps")
    if not isinstance(allowed, list) or not allowed:
        raise InputError("契约缺少 expression.allowed_steps")
    if not isinstance(required, list) or not required:
        raise InputError("契约缺少 expression.required_steps")
    if not set(required).issubset(set(allowed)):
        raise InputError("契约 expression.required_steps 必须是 allowed_steps 的子集")
    if not isinstance(min_steps, int) or isinstance(min_steps, bool) or min_steps <= 0:
        raise InputError("契约 expression.min_steps 必须是正整数")
    CONTRACT_CACHE.clear()
    CONTRACT_CACHE.update(contract)
    return contract


def _section(name: str) -> dict[str, Any]:
    section = _load_contract().get(name)
    if not isinstance(section, dict):
        raise InputError(f"契约缺少 {name} 段")
    return section


def _str_list(section: str, key: str, default: tuple[str, ...]) -> tuple[str, ...]:
    raw = _section(section).get(key, list(default))
    if not isinstance(raw, list) or not raw:
        raise InputError(f"契约 {section}.{key} 必须是非空列表")
    return tuple(str(item) for item in raw)


def _topics() -> tuple[str, ...]:
    return _str_list("concepts", "topics", DEFAULT_TOPICS)


def _scenario_types() -> tuple[str, ...]:
    return _str_list("scenarios", "scenario_types", DEFAULT_SCENARIO_TYPES)


def _allowed_steps() -> tuple[str, ...]:
    return _str_list("expression", "allowed_steps", DEFAULT_ALLOWED_STEPS)


def _required_steps() -> tuple[str, ...]:
    return _str_list("expression", "required_steps", DEFAULT_REQUIRED_STEPS)


def _min_steps() -> int:
    value = _section("expression").get("min_steps", DEFAULT_MIN_STEPS)
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise InputError("契约 expression.min_steps 必须是正整数")
    return value


def _overclaim_markers(section: str = "concepts") -> tuple[str, ...]:
    raw = _section(section).get("overclaim_markers", list(DEFAULT_OVERCLAIM_MARKERS))
    return tuple(str(m) for m in raw)


def _redline_markers() -> tuple[str, ...]:
    raw = _section("expression").get("redline_markers", list(DEFAULT_REDLINE_MARKERS))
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


def _check_required(
    entry_id: str,
    entry: dict[str, Any],
    fields: tuple[str, ...],
    skip: tuple[str, ...],
    failed: list[dict[str, str]],
) -> None:
    for field in fields:
        if field in skip:
            continue
        if not _nonempty(entry.get(field)):
            failed.append({"id": entry_id, "field": field, "reason": f"missing_{field}"})


def _check_concept(
    entry: dict[str, Any], topics: tuple[str, ...], statuses: tuple[str, ...], failed: list[dict[str, str]]
) -> tuple[str, str]:
    question_id = str(entry.get("question_id") or "?")
    if not question_id.startswith("CQ"):
        failed.append({"id": question_id, "field": "question_id", "reason": "prefix_not_CQ"})
    topic = entry.get("topic")
    if not _nonempty(topic) or str(topic) not in topics:
        failed.append({"id": question_id, "field": "topic", "reason": "invalid_topic"})
    status = entry.get("status")
    if status not in statuses:
        failed.append({"id": question_id, "field": "status", "reason": "invalid_status"})
    concept_fields = _str_list("concepts", "required_fields", DEFAULT_CONCEPT_FIELDS)
    _check_required(question_id, entry, concept_fields, ("status", "topic"), failed)
    text = " ".join(
        str(entry.get(field) or "") for field in ("one_line_conclusion", "mechanism", "pitfall", "boundary")
    )
    for marker in _overclaim_markers("concepts"):
        if marker in text:
            failed.append({"id": question_id, "field": "answer_text", "reason": "overclaim_marker"})
            break
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": question_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return question_id, str(status or "")


def check_concepts(data: dict[str, Any]) -> dict[str, Any]:
    concepts = data.get("concepts")
    if not isinstance(concepts, list) or not concepts:
        raise InputError("概念追问夹具缺少非空 `concepts` 列表")
    topics = _topics()
    statuses = _str_list("concepts", "statuses", DEFAULT_STATUSES)
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in concepts:
        if not isinstance(entry, dict):
            raise InputError("概念追问条目必须是对象")
        before = len(failed)
        question_id, status = _check_concept(entry, topics, statuses, failed)
        if question_id in seen:
            failed.append({"id": question_id, "field": "question_id", "reason": "duplicate_question_id"})
        seen.add(question_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": question_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("concepts", failed, skipped, passed)


def _check_scenario(
    entry: dict[str, Any], types: tuple[str, ...], statuses: tuple[str, ...], failed: list[dict[str, str]]
) -> tuple[str, str]:
    scenario_id = str(entry.get("scenario_id") or "?")
    if not scenario_id.startswith("SQ"):
        failed.append({"id": scenario_id, "field": "scenario_id", "reason": "prefix_not_SQ"})
    scenario_type = entry.get("scenario_type")
    if not _nonempty(scenario_type) or str(scenario_type) not in types:
        failed.append({"id": scenario_id, "field": "scenario_type", "reason": "invalid_scenario_type"})
    status = entry.get("status")
    if status not in statuses:
        failed.append({"id": scenario_id, "field": "status", "reason": "invalid_status"})
    scenario_fields = _str_list("scenarios", "required_fields", DEFAULT_SCENARIO_FIELDS)
    _check_required(scenario_id, entry, scenario_fields, ("status", "scenario_type"), failed)
    text = " ".join(str(entry.get(field) or "") for field in ("goal", "plan", "evaluation", "boundary"))
    for marker in _overclaim_markers("scenarios"):
        if marker in text:
            failed.append({"id": scenario_id, "field": "scenario_text", "reason": "overclaim_marker"})
            break
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": scenario_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return scenario_id, str(status or "")


def check_scenarios(data: dict[str, Any]) -> dict[str, Any]:
    scenarios = data.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise InputError("业务场景夹具缺少非空 `scenarios` 列表")
    types = _scenario_types()
    statuses = _str_list("scenarios", "statuses", DEFAULT_STATUSES)
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in scenarios:
        if not isinstance(entry, dict):
            raise InputError("业务场景条目必须是对象")
        before = len(failed)
        scenario_id, status = _check_scenario(entry, types, statuses, failed)
        if scenario_id in seen:
            failed.append({"id": scenario_id, "field": "scenario_id", "reason": "duplicate_scenario_id"})
        seen.add(scenario_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": scenario_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("scenarios", failed, skipped, passed)


def _check_expression(
    entry: dict[str, Any], statuses: tuple[str, ...], failed: list[dict[str, str]]
) -> tuple[str, str]:
    answer_id = str(entry.get("answer_id") or "?")
    if not answer_id.startswith("EQ"):
        failed.append({"id": answer_id, "field": "answer_id", "reason": "prefix_not_EQ"})
    status = entry.get("status")
    if status not in statuses:
        failed.append({"id": answer_id, "field": "status", "reason": "invalid_status"})
    expression_fields = _str_list("expression", "required_fields", DEFAULT_EXPRESSION_FIELDS)
    _check_required(answer_id, entry, expression_fields, ("status", "steps"), failed)
    steps = entry.get("steps")
    allowed = _allowed_steps()
    required = _required_steps()
    min_steps = _min_steps()
    if not isinstance(steps, list) or not steps:
        failed.append({"id": answer_id, "field": "steps", "reason": "missing_steps"})
    else:
        names = [str(s) for s in steps]
        if len(names) < min_steps:
            failed.append({"id": answer_id, "field": "steps", "reason": "too_few_steps"})
        if any(name not in allowed for name in names):
            failed.append({"id": answer_id, "field": "steps", "reason": "unknown_step"})
        missing_required = [name for name in required if name not in names]
        if missing_required:
            failed.append({"id": answer_id, "field": "steps", "reason": "missing_required_step"})
    text = " ".join(
        str(entry.get(field) or "") for field in ("conclusion", "evidence_or_mechanism", "limitation", "unverified")
    )
    for marker in _redline_markers():
        if marker in text:
            failed.append({"id": answer_id, "field": "answer_text", "reason": "redline_marker"})
            break
    if status == "unverified" and not _nonempty(entry.get("unverified_note")):
        failed.append({"id": answer_id, "field": "unverified_note", "reason": "unverified_without_note"})
    return answer_id, str(status or "")


def check_expression(data: dict[str, Any]) -> dict[str, Any]:
    answers = data.get("answers")
    if not isinstance(answers, list) or not answers:
        raise InputError("表达夹具缺少非空 `answers` 列表")
    statuses = _str_list("expression", "statuses", DEFAULT_STATUSES)
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in answers:
        if not isinstance(entry, dict):
            raise InputError("表达条目必须是对象")
        before = len(failed)
        answer_id, status = _check_expression(entry, statuses, failed)
        if answer_id in seen:
            failed.append({"id": answer_id, "field": "answer_id", "reason": "duplicate_answer_id"})
        seen.add(answer_id)
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": answer_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("expression", failed, skipped, passed)


STAGE_HANDLERS = {
    "concepts": ("concepts_ok.json", check_concepts),
    "scenarios": ("scenarios_ok.json", check_scenarios),
    "expression": ("expression_ok.json", check_expression),
}
STAGE_ORDER = ["concepts", "scenarios", "expression"]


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
    parser = argparse.ArgumentParser(description="a21 面试准备检查（静态 JSON 夹具）")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("concepts", "本方向核心概念追问检查"),
        ("scenarios", "业务场景题检查"),
        ("expression", "表达与模拟回答检查"),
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
