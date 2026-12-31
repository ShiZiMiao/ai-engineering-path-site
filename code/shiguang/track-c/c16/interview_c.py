"""c16 面试：本方向八股与业务场景检查（静态 JSON 夹具）。

本脚本只做构造夹具上的规则检查：本方向核心概念追问（concepts）、业务场景题（scenarios）、
领域表达与模拟回答（expression）与三阶段汇总（summary）。
夹具是**测试夹具/构造示例，不是数据集、不是题库、不是公司面经**；不用于业务读数；不进入案例圣经；
示例参数是**示例参数，不是面试评分标准或公司流程**；不联网、不调用面试/招聘/ATS 平台 API、
不使用 GPU、不需要 API key，不访问服务器，不调用外部模型。
夹具只读；手工改动请复制到 out/ 副本后再传 --fixture。

退出码：0 仅当 status="ok"；1 当 status="ok_with_skip" 或 status="fail"；
2 参数/输入/夹具/规则文件错误（stderr 打 error:）。
输出 JSON 字段：stage、status、passed、failed（id/field/reason）、skipped（id/reason）、
assumptions、unverified、fixture_note、not_real_interview；summary 另有 stages（各阶段 status）。
检查规则读取 fixtures/contract.json（必填字段、七类问题域、六类场景、步骤枚举、示例参数与词表）。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
CONTRACT_PATH = FIXTURES / "contract.json"
DATA_NOTE = "测试夹具/构造示例，不是数据集、不是题库、不是公司面经；不用于业务读数；不进入案例圣经"
NOT_REAL_NOTE = "构造夹具与记录校验器，不是真实面试、招聘材料或录用结论；示例参数不是面试评分标准或公司流程"

ASSUMPTIONS = [
    "夹具是静态构造记录，不是真实面试、招聘材料、面试记录或真实模型读数",
    "本方向核心概念追问按五段组织：一句话结论、机制与最小例子、训练/对齐/推理业务落点、常见坑、边界与未验证；条目以 TQ 前缀编号",
    "问题域地图固定七类：预训练与数据配比、分布式与显存、微调与对齐、推理引擎与量化、蒸馏小模型与复现、评测与 benchmark、部署监控与合规",
    "业务场景题按七步作答；场景类型固定六类；条目以 SC 前缀编号",
    "领域表达与模拟回答按结论、机制/口径、证据或回链、限定/未验证组织；步骤枚举含 conclusion/mechanism/boundary，至少 4 步；条目以 AN 前缀编号",
    "status 取 answered/unverified；unverified 须写 unverified_note 并记 skip；skip 与 ok_with_skip 都不算通过",
    "C 侧工件（checkpoint 与版本、训练配置与 seed、显存与并行账、配比/CPT 方案、对齐实验与安全评测、benchmark 协议、复现记录与等级、模型卡、合规台账、成本基线）只作证据类别，按名称回链 C 章",
    "项目类别只按名称作类别名（P2 小 GPT、P3 图片理解、P5-C 继续预训练与推理 benchmark、P6 毕业项目），不附读数、不写已上线、不写就业承诺",
    "过度声称词表、红线词表与示例参数（max_answer_seconds）来自 fixtures/contract.json；示例参数不是面试评分标准、不是招聘标准、不是公司流程",
    "校验器只检查字段格式与状态规则，不判断答案好坏，不校验 ref 是否存在（ref 存在性由练习 align_answers 校验）",
]
UNVERIFIED = [
    "真实面试、招聘与录用结论（本章只校验构造记录）",
    "真实面试环节、在线笔试/在线评测、远程面试环境与录用沟通（只入 L3 地图并标未验证）",
    "真实模型训练、对齐、推理 benchmark 与安全评测读数（本章不写也不验证）",
    "未登记的合规/法律结论（本章不做规则判断，不构成法律意见）",
]


class InputError(Exception):
    """参数、输入、夹具或规则文件错误，退出码 2。"""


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


def _nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return bool(value)
    return True


def _load_contract() -> dict[str, Any]:
    if not CONTRACT_PATH.exists():
        raise InputError(f"规则文件不存在：{CONTRACT_PATH}")
    try:
        contract = json.loads(CONTRACT_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InputError(f"规则文件不是合法 JSON：{CONTRACT_PATH}（{exc}）") from exc
    if not isinstance(contract, dict):
        raise InputError(f"规则文件顶层必须是对象：{CONTRACT_PATH}")
    example_params = contract.get("example_params")
    if not isinstance(example_params, dict):
        raise InputError("规则文件缺少 example_params（示例参数说明）")
    seconds = example_params.get("max_answer_seconds")
    if not isinstance(seconds, int) or isinstance(seconds, bool) or seconds <= 0:
        raise InputError("规则文件 example_params.max_answer_seconds 必须是正整数（示例参数）")
    for key in ("concepts", "scenarios", "expression"):
        if not isinstance(contract.get(key), dict):
            raise InputError(f"规则文件缺少 {key} 段")
    return contract


def _stage_result(
    stage: str, failed: list[dict[str, str]], skipped: list[dict[str, str]], passed: int
) -> dict[str, Any]:
    if failed:
        status = "fail"
    elif skipped:
        status = "ok_with_skip"
    else:
        status = "ok"
    return {
        "stage": stage,
        "status": status,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "fixture_note": DATA_NOTE,
        "not_real_interview": True,
    }


def _fail(failed: list[dict[str, str]], entry_id: str, field: str, reason: str) -> None:
    failed.append({"id": entry_id, "field": field, "reason": reason})


def _overclaim_hit(text: str, terms: list[str]) -> str | None:
    for term in terms:
        if term and term in text:
            return term
    return None


def _scan_markers(
    entry: dict[str, Any],
    entry_id: str,
    fields: tuple[str, ...],
    terms: list[str],
    prefix: str,
    failed: list[dict[str, str]],
) -> None:
    for field in fields:
        value = entry.get(field)
        if isinstance(value, str):
            hit = _overclaim_hit(value, terms)
            if hit:
                _fail(failed, entry_id, field, f"{prefix}:{hit}")
                return


def check_concepts(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["concepts"]
    items = data.get("concepts")
    if not isinstance(items, list) or not items:
        raise InputError("核心概念追问夹具缺少非空 `concepts` 列表")
    required = list(rule.get("required_fields", []))
    topics = [str(t) for t in rule.get("topics", [])]
    terms = [str(t) for t in rule.get("overclaim_markers", [])]
    statuses = list(rule.get("statuses", ["answered", "unverified"]))
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in items:
        if not isinstance(entry, dict):
            raise InputError("核心概念追问条目必须是对象")
        question_id = str(entry.get("question_id") or "?")
        before = len(failed)
        if not question_id.startswith("TQ"):
            _fail(failed, question_id, "question_id", "prefix_not_TQ")
        if question_id in seen:
            _fail(failed, question_id, "question_id", "duplicate_question_id")
        seen.add(question_id)
        for field in required:
            if not _nonempty(entry.get(field)):
                _fail(failed, question_id, field, f"missing_{field}")
        topic = entry.get("topic")
        if _nonempty(topic) and topics and str(topic) not in topics:
            _fail(failed, question_id, "topic", "invalid_topic")
        status = entry.get("status")
        if _nonempty(status) and status not in statuses:
            _fail(failed, question_id, "status", "invalid_status")
        if status == "unverified" and not _nonempty(entry.get("unverified_note")):
            _fail(failed, question_id, "unverified_note", "unverified_without_note")
        _scan_markers(
            entry,
            question_id,
            ("question", "one_line_conclusion", "mechanism_example", "training_landing", "pitfall", "boundary"),
            terms,
            "overclaim_marker",
            failed,
        )
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": question_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("concepts", failed, skipped, passed)


def check_scenarios(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["scenarios"]
    items = data.get("scenarios")
    if not isinstance(items, list) or not items:
        raise InputError("业务场景题夹具缺少非空 `scenarios` 列表")
    required = list(rule.get("required_fields", []))
    scenario_types = [str(t) for t in rule.get("scenario_types", [])]
    terms = [str(t) for t in rule.get("overclaim_markers", [])]
    statuses = list(rule.get("statuses", ["answered", "unverified"]))
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in items:
        if not isinstance(entry, dict):
            raise InputError("业务场景题条目必须是对象")
        scenario_id = str(entry.get("scenario_id") or "?")
        before = len(failed)
        if not scenario_id.startswith("SC"):
            _fail(failed, scenario_id, "scenario_id", "prefix_not_SC")
        if scenario_id in seen:
            _fail(failed, scenario_id, "scenario_id", "duplicate_scenario_id")
        seen.add(scenario_id)
        for field in required:
            if not _nonempty(entry.get(field)):
                _fail(failed, scenario_id, field, f"missing_{field}")
        scenario_type = entry.get("scenario_type")
        if _nonempty(scenario_type) and scenario_types and str(scenario_type) not in scenario_types:
            _fail(failed, scenario_id, "scenario_type", "invalid_scenario_type")
        status = entry.get("status")
        if _nonempty(status) and status not in statuses:
            _fail(failed, scenario_id, "status", "invalid_status")
        if status == "unverified" and not _nonempty(entry.get("unverified_note")):
            _fail(failed, scenario_id, "unverified_note", "unverified_without_note")
        _scan_markers(
            entry,
            scenario_id,
            (
                "goal",
                "constraints",
                "metric_definition",
                "baseline",
                "data_split",
                "plan",
                "evaluation",
                "guardrail",
                "risks",
                "boundary",
            ),
            terms,
            "overclaim_marker",
            failed,
        )
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": scenario_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("scenarios", failed, skipped, passed)


def check_expression(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["expression"]
    items = data.get("answers")
    if not isinstance(items, list) or not items:
        raise InputError("领域表达夹具缺少非空 `answers` 列表")
    required = list(rule.get("required_fields", []))
    allowed_steps = [str(s) for s in rule.get("allowed_steps", [])]
    required_steps = [str(s) for s in rule.get("required_steps", [])]
    min_steps = rule.get("min_steps", 4)
    if not isinstance(min_steps, int) or isinstance(min_steps, bool) or min_steps <= 0:
        raise InputError("规则文件 expression.min_steps 必须是正整数")
    terms = [str(t) for t in rule.get("overclaim_markers", [])]
    redlines = [str(t) for t in rule.get("redline_markers", [])]
    statuses = list(rule.get("statuses", ["answered", "unverified"]))
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in items:
        if not isinstance(entry, dict):
            raise InputError("领域表达条目必须是对象")
        answer_id = str(entry.get("answer_id") or "?")
        before = len(failed)
        if not answer_id.startswith("AN"):
            _fail(failed, answer_id, "answer_id", "prefix_not_AN")
        if answer_id in seen:
            _fail(failed, answer_id, "answer_id", "duplicate_answer_id")
        seen.add(answer_id)
        for field in required:
            if field == "steps":
                continue
            if not _nonempty(entry.get(field)):
                _fail(failed, answer_id, field, f"missing_{field}")
        ref = entry.get("ref")
        if _nonempty(ref) and not (str(ref).startswith("TQ") or str(ref).startswith("SC")):
            _fail(failed, answer_id, "ref", "invalid_ref")
        steps = entry.get("steps")
        if not isinstance(steps, list):
            _fail(failed, answer_id, "steps", "invalid_steps")
        else:
            if len(steps) < min_steps:
                _fail(failed, answer_id, "steps", "too_few_steps")
            for step in steps:
                if allowed_steps and str(step) not in allowed_steps:
                    _fail(failed, answer_id, "steps", f"unknown_step:{step}")
            for step in required_steps:
                if step not in steps:
                    _fail(failed, answer_id, "steps", f"missing_required_step:{step}")
        status = entry.get("status")
        if _nonempty(status) and status not in statuses:
            _fail(failed, answer_id, "status", "invalid_status")
        if status == "unverified" and not _nonempty(entry.get("unverified_note")):
            _fail(failed, answer_id, "unverified_note", "unverified_without_note")
        redline_hit = False
        for field in ("conclusion", "mechanism_or_evidence", "source_ref", "limitation"):
            value = entry.get(field)
            if isinstance(value, str):
                hit = _overclaim_hit(value, redlines)
                if hit:
                    _fail(failed, answer_id, field, f"redline_marker:{hit}")
                    redline_hit = True
                    break
        if not redline_hit:
            _scan_markers(
                entry,
                answer_id,
                ("conclusion", "mechanism_or_evidence", "source_ref", "limitation"),
                terms,
                "overclaim_marker",
                failed,
            )
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": answer_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("expression", failed, skipped, passed)


STAGE_ORDER = ["concepts", "scenarios", "expression"]
STAGE_HANDLERS = {
    "concepts": check_concepts,
    "scenarios": check_scenarios,
    "expression": check_expression,
}


def combine_status(statuses: list[str]) -> str:
    if any(s == "fail" for s in statuses):
        return "fail"
    if any(s == "ok_with_skip" for s in statuses):
        return "ok_with_skip"
    return "ok"


def run_stage(stage: str, fixture_path: Path) -> dict[str, Any]:
    if stage not in STAGE_HANDLERS:
        raise InputError(f"未知阶段：{stage}")
    contract = _load_contract()
    data = _load_json(fixture_path)
    return STAGE_HANDLERS[stage](data, contract)


def run_summary(paths: dict[str, Path]) -> dict[str, Any]:
    stages: list[dict[str, Any]] = []
    for stage in STAGE_ORDER:
        if stage not in paths:
            raise InputError(f"summary 缺少 {stage} 夹具路径")
        stages.append(run_stage(stage, paths[stage]))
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
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "fixture_note": DATA_NOTE,
        "not_real_interview": True,
    }


def _emit(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def _exit_for(status: str) -> int:
    return 0 if status == "ok" else 1


def cmd_stage(args: argparse.Namespace) -> int:
    stage = args.stage_name
    cwd = Path.cwd()
    fixture = Path(args.fixture)
    fixture_path = fixture if fixture.is_absolute() else (cwd / fixture).resolve()
    payload = run_stage(stage, fixture_path)
    _emit(payload)
    return _exit_for(payload["status"])


def cmd_summary(args: argparse.Namespace) -> int:
    cwd = Path.cwd()
    mapping = {"concepts": args.concepts, "scenarios": args.scenarios, "expression": args.expression}
    paths: dict[str, Path] = {}
    for stage, value in mapping.items():
        p = Path(value)
        paths[stage] = p if p.is_absolute() else (cwd / p).resolve()
    payload = run_summary(paths)
    _emit(payload)
    return _exit_for(payload["status"])


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言：读取本目录 fixtures/ 下的构造夹具，不联网、不调用任何外部模型或平台 API。"""
    checks = 0
    contract = _load_contract()

    # 1) concepts：正常、unverified 记 skip、缺陷夹具
    c_ok = _load_json(FIXTURES / "concepts_ok.json")
    c1 = check_concepts(c_ok, contract)
    assert c1["status"] == "ok", c1["failed"]
    assert c1["not_real_interview"] is True and c1["assumptions"] and c1["unverified"]
    assert c1 == check_concepts(c_ok, contract)
    assert c1["passed"] == len(c_ok["concepts"])
    unv_concept = {
        **c_ok["concepts"][0],
        "question_id": "TQ9001",
        "status": "unverified",
        "unverified_note": "构造示例：真机显存峰值未测",
    }
    cu = check_concepts({**c_ok, "concepts": [*c_ok["concepts"], unv_concept]}, contract)
    assert cu["status"] == "ok_with_skip" and cu["skipped"] and not cu["failed"]
    c_bad = check_concepts(_load_json(FIXTURES / "concepts_bad.json"), contract)
    assert c_bad["status"] == "fail"
    c_reasons = {f["reason"].split(":")[0] for f in c_bad["failed"]}
    for expected in (
        "invalid_topic",
        "missing_one_line_conclusion",
        "missing_mechanism_example",
        "missing_source_ref",
        "overclaim_marker",
        "unverified_without_note",
        "invalid_status",
        "prefix_not_TQ",
    ):
        assert expected in c_reasons, expected
    checks += 1

    # 2) scenarios：正常、unverified 记 skip、缺陷夹具
    s_ok = _load_json(FIXTURES / "scenarios_ok.json")
    s1 = check_scenarios(s_ok, contract)
    assert s1["status"] == "ok", s1["failed"]
    assert s1 == check_scenarios(s_ok, contract)
    unv_scenario = {
        **s_ok["scenarios"][0],
        "scenario_id": "SC9001",
        "status": "unverified",
        "unverified_note": "构造示例：多 seed 复跑未做",
    }
    su = check_scenarios({**s_ok, "scenarios": [*s_ok["scenarios"], unv_scenario]}, contract)
    assert su["status"] == "ok_with_skip" and su["skipped"] and not su["failed"]
    s_bad = check_scenarios(_load_json(FIXTURES / "scenarios_bad.json"), contract)
    assert s_bad["status"] == "fail"
    s_reasons = {f["reason"].split(":")[0] for f in s_bad["failed"]}
    for expected in (
        "invalid_scenario_type",
        "missing_goal",
        "missing_constraints",
        "missing_metric_definition",
        "missing_baseline",
        "missing_guardrail",
        "missing_boundary",
        "overclaim_marker",
        "unverified_without_note",
        "invalid_status",
    ):
        assert expected in s_reasons, expected
    checks += 1

    # 3) expression：正常、unverified 记 skip、缺陷夹具
    e_ok = _load_json(FIXTURES / "expression_ok.json")
    e1 = check_expression(e_ok, contract)
    assert e1["status"] == "ok", e1["failed"]
    assert e1 == check_expression(e_ok, contract)
    unv_answer = {
        **e_ok["answers"][0],
        "answer_id": "AN9001",
        "status": "unverified",
        "unverified_note": "构造示例：真实评测未做",
    }
    eu = check_expression({**e_ok, "answers": [*e_ok["answers"], unv_answer]}, contract)
    assert eu["status"] == "ok_with_skip" and eu["skipped"] and not eu["failed"]
    e_bad = check_expression(_load_json(FIXTURES / "expression_bad.json"), contract)
    assert e_bad["status"] == "fail"
    e_reasons = {f["reason"].split(":")[0] for f in e_bad["failed"]}
    for expected in (
        "missing_ref",
        "too_few_steps",
        "unknown_step",
        "missing_required_step",
        "redline_marker",
        "overclaim_marker",
        "missing_conclusion",
        "missing_limitation",
        "unverified_without_note",
        "invalid_status",
    ):
        assert expected in e_reasons, expected
    checks += 1

    # 4) summary：三阶段合并规则
    ok_paths = {
        "concepts": FIXTURES / "concepts_ok.json",
        "scenarios": FIXTURES / "scenarios_ok.json",
        "expression": FIXTURES / "expression_ok.json",
    }
    s_ok_summary = run_summary(ok_paths)
    assert s_ok_summary["status"] == "ok" and s_ok_summary["stages"] == {
        "concepts": "ok",
        "scenarios": "ok",
        "expression": "ok",
    }
    s_fail = run_summary({**ok_paths, "concepts": FIXTURES / "concepts_bad.json"})
    assert s_fail["status"] == "fail"
    assert combine_status(["ok", "ok_with_skip", "ok"]) == "ok_with_skip"
    assert combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
    checks += 1

    # 5) 规则文件与夹具声明：示例参数、词表、_notice
    example_params = contract["example_params"]
    assert example_params["max_answer_seconds"] > 0
    assert len(contract["concepts"]["topics"]) == 7
    assert len(contract["scenarios"]["scenario_types"]) == 6
    for rule_name in ("concepts", "scenarios", "expression"):
        assert contract[rule_name].get("overclaim_markers")
    assert contract["expression"].get("required_steps") == ["conclusion", "mechanism", "boundary"]
    assert contract["expression"].get("redline_markers")
    for name in (
        "concepts_ok.json",
        "concepts_bad.json",
        "scenarios_ok.json",
        "scenarios_bad.json",
        "expression_ok.json",
        "expression_bad.json",
    ):
        assert "_notice" in _load_json(FIXTURES / name)
    checks += 1

    print(f"check: ok（{checks} 组断言通过）")
    return 0


def _cmd_figures(args: argparse.Namespace) -> int:
    import make_figures

    paths = make_figures.main(args.out)
    for path in paths:
        print(path)
    return 0


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        print(f"error: {message}", file=sys.stderr)
        raise SystemExit(2)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(description="C16 面试：本方向八股与业务场景：CPU-only 离线构造夹具检查")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("concepts", "核心概念追问五段检查（七类问题域、五段字段、来源回链）"),
        ("scenarios", "业务场景题七步检查（六类场景、目标/约束/指标/基线/护栏/边界）"),
        ("expression", "领域表达与模拟回答检查（ref、steps、结论/机制或证据/限定、红线）"),
    ]:
        sub = subparsers.add_parser(name, help=desc)
        sub.add_argument("--fixture", required=True, help="JSON 夹具文件路径（显式传入，无默认）")
        sub.set_defaults(func=cmd_stage, stage_name=name)
    summary = subparsers.add_parser("summary", help="三阶段汇总（显式传入三个夹具路径）")
    summary.add_argument("--concepts", required=True, help="核心概念追问夹具路径（显式传入，无默认）")
    summary.add_argument("--scenarios", required=True, help="业务场景题夹具路径（显式传入，无默认）")
    summary.add_argument("--expression", required=True, help="领域表达夹具路径（显式传入，无默认）")
    summary.set_defaults(func=cmd_summary, stage_name="summary")
    cp = subparsers.add_parser("check", help="内置关键断言")
    cp.set_defaults(func=cmd_check)
    fp = subparsers.add_parser("figures", help="生成 2 对浅/深 SVG")
    fp.add_argument("--out", default=None, help="可选：输出目录（默认 book/track-c/assets/images/c16）")
    fp.set_defaults(func=_cmd_figures)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        return int(args.func(args))
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except SystemExit as exc:
        code = exc.code
        return int(code) if isinstance(code, int) else 2


if __name__ == "__main__":
    sys.exit(main())
