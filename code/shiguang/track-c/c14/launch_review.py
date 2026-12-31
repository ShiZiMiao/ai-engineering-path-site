"""c14 上线复盘与作品集检查（静态 JSON 夹具）。

本脚本只做构造夹具上的规则检查：上线清单（readiness）、上线复盘与行动项（retro）、
结论/证据链（evidence）、作品集四入口与项目故事（portfolio）与四阶段汇总（summary）。
夹具是**测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经**；
阈值、窗口、期限与状态是**示例参数，不是平台流程或招聘标准**；不联网、不调用招聘/面试/云平台 API、
不使用 GPU、不需要 API key，不访问服务器，不调用外部模型。
夹具只读；手工改动请复制到 out/ 副本后再传 --fixture。

退出码：0 仅当 status="ok"；1 当 status="ok_with_skip" 或 status="fail"；
2 参数/输入/夹具/规则文件错误（stderr 打 error:）。
输出 JSON 字段：stage、status、passed、failed（id/field/reason）、skipped（id/reason）、
assumptions、unverified、fixture_note、not_real_launch；summary 另有 stages（各阶段 status）。
检查规则读取 fixtures/contract.json（类别集合、必填字段、示例参数与过度声称词表）。
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
CONTRACT_PATH = FIXTURES / "contract.json"
DATA_NOTE = "测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经"
NOT_REAL_NOTE = (
    "构造夹具与记录校验器，不是真实上线记录、真实项目、真实招聘结论或法律意见；合规台账只写流程与检查项，不构成法律意见"
)

ASSUMPTIONS = [
    "夹具是静态构造记录，不是真实上线记录、真实模型 benchmark、真实项目材料或招聘材料",
    "上线清单六类接口行：数据 / 评测 / 发布门 / 降级与回滚 / 监控 / 合规；类别来自 fixtures/contract.json",
    "done 必须有可读 evidence（工件#字段位置，多个用分号或逗号分隔）；pending 不算通过；na 必须写 reason 并记 skip（不算通过）",
    "复盘只留结论、限制、下一步；行动项须有 owner、due、verification 与 status；closed 缺验证不算关闭",
    "证据链字段为结论、工件与字段位置、限定、can_say、cannot_say、status；unverified 须写 unverified_note 并记 skip",
    "作品集四入口为仓库 / 报告 / 文章 / 演示；repo 与 demo 须写本地可运行步骤或说明；项目故事六段加边界三栏",
    "项目类别按名称点名 P2 小 GPT、P3 图片理解、P5-C 继续预训练与推理 benchmark、P6 毕业项目，只作类别，不附读数、不写已上线、不写就业承诺",
    "过度声称词表与示例参数（window_days、due_max_days）来自 fixtures/contract.json；示例参数不是平台流程或招聘标准",
    "合规台账只写流程与检查项；涉及规则判断标注不构成法律意见，不写未登记的法律结论",
]
UNVERIFIED = [
    "真实模型上线与发布状态（本章只校验构造记录）",
    "真实实验追踪、模型注册、代码托管与演示托管平台（只入 L3 地图并标未验证）",
    "真实招聘、面试与录用结论（本章不写也不验证）",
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


def _locator_ok(value: Any) -> bool:
    """evidence 必须是 工件#字段位置；多个用分号或逗号分隔（含中文分号/逗号）。"""
    if not isinstance(value, str) or not value.strip():
        return False
    parts = value.replace("，", ",").replace("；", ",").replace(";", ",").split(",")
    for part in parts:
        part = part.strip()
        if not part or "#" not in part:
            return False
        artifact, locator = part.split("#", 1)
        if not artifact.strip() or not locator.strip():
            return False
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
    for key in ("window_days", "due_max_days"):
        value = example_params.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise InputError(f"规则文件 example_params.{key} 必须是正整数（示例参数）")
    for key in ("readiness", "retro", "evidence", "portfolio"):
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
        "not_real_launch": True,
    }


def _fail(failed: list[dict[str, str]], entry_id: str, field: str, reason: str) -> None:
    failed.append({"id": entry_id, "field": field, "reason": reason})


def check_readiness(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["readiness"]
    items = data.get("items")
    if not isinstance(items, list) or not items:
        raise InputError("上线清单夹具缺少非空 `items` 列表")
    categories = rule.get("categories")
    if not isinstance(categories, list) or not categories:
        raise InputError("规则文件缺少 readiness.categories")
    compliance_kinds = rule.get("compliance_allowed_kinds", ["process_check"])
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    present_categories: set[str] = set()

    release = data.get("release")
    if not isinstance(release, dict):
        raise InputError("上线清单夹具缺少 `release` 对象（版本/checkpoint/配置与 seed）")
    for field in rule.get("release_required", []):
        if not _nonempty(release.get(field)):
            _fail(failed, "release", f"release.{field}", f"release_missing:{field}")
    seed = release.get("seed")
    if "seed" in release:
        if isinstance(seed, bool) or not isinstance(seed, int):
            _fail(failed, "release", "release.seed", "release_invalid_seed")
    window_days = release.get("window_days")
    if "window_days" in release:
        if isinstance(window_days, bool) or not isinstance(window_days, int) or window_days <= 0:
            _fail(failed, "release", "release.window_days", "release_invalid_window_days")

    for item in items:
        if not isinstance(item, dict):
            raise InputError("清单项必须是对象")
        before = len(failed)
        item_id = str(item.get("item_id") or "?")
        if not item_id.startswith("LR"):
            _fail(failed, item_id, "item_id", "prefix_not_LR")
        if item_id in seen:
            _fail(failed, item_id, "item_id", "duplicate_item_id")
            continue
        seen.add(item_id)
        for field in rule.get("item_required_fields", []):
            if field == "evidence":
                continue
            if not _nonempty(item.get(field)):
                _fail(failed, item_id, field, f"missing_{field}")
        category = item.get("category")
        if _nonempty(category):
            if str(category) not in categories:
                _fail(failed, item_id, "category", "invalid_category")
            else:
                present_categories.add(str(category))
        status = item.get("status")
        if status not in rule.get("statuses", ["done", "pending", "na"]):
            _fail(failed, item_id, "status", "invalid_status")
        elif status == "done":
            evidence = item.get("evidence")
            if not _nonempty(evidence):
                _fail(failed, item_id, "evidence", "done_without_evidence")
            elif rule.get("done_requires_locator", True) and not _locator_ok(evidence):
                _fail(failed, item_id, "evidence", "evidence_without_locator")
        elif status == "pending":
            _fail(failed, item_id, "status", "pending_not_closed")
        elif status == "na":
            if _nonempty(item.get("reason")):
                skipped.append({"id": item_id, "reason": str(item.get("reason"))})
            else:
                _fail(failed, item_id, "reason", "na_without_reason")
        if str(category) == "compliance" and _nonempty(item.get("kind")):
            if str(item.get("kind")) not in compliance_kinds:
                _fail(failed, item_id, "kind", "compliance_not_process_check")
        if len(failed) == before and status == "done":
            passed += 1
    for category in categories:
        if category not in present_categories:
            _fail(failed, "categories", "category", f"missing_category_{category}")
    return _stage_result("readiness", failed, skipped, passed)


def _check_action(entry: dict[str, Any], failed: list[dict[str, str]], contract: dict[str, Any]) -> None:
    rule = contract["retro"]
    action_id = str(entry.get("action_id") or "?")
    if not action_id.startswith("RT"):
        _fail(failed, action_id, "action_id", "prefix_not_RT")
    for field in rule.get("action_required", []):
        if not _nonempty(entry.get(field)):
            _fail(failed, action_id, field, f"missing_{field}")
    status = entry.get("status")
    if _nonempty(status) and status not in rule.get("action_statuses", ["open", "in_progress", "closed"]):
        _fail(failed, action_id, "status", "invalid_status")
    elif status == "closed" and not _nonempty(entry.get("verification")):
        _fail(failed, action_id, "verification", "closed_without_verification")
    due_text = entry.get("due")
    if isinstance(due_text, str) and due_text.strip():
        try:
            due_date = date.fromisoformat(due_text.strip())
        except ValueError as exc:
            raise InputError(f"行动项 {action_id} 的 due 不是 ISO 日期（YYYY-MM-DD）：{due_text}") from exc
        retro_text = entry.get("_retro_date")
        if isinstance(retro_text, str) and retro_text.strip():
            retro_date = date.fromisoformat(retro_text.strip())
            max_days = contract["example_params"]["due_max_days"]
            delta = (due_date - retro_date).days
            if delta < 0:
                _fail(failed, action_id, "due", "due_before_retro_date")
            elif delta > max_days:
                _fail(failed, action_id, "due", "due_exceeds_example_window")


def check_retro(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["retro"]
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    retro_id = str(data.get("retro_id") or "?")
    if not retro_id.startswith("RT"):
        _fail(failed, retro_id, "retro_id", "prefix_not_RT")
    retro_date_text = data.get("retro_date")
    if not _nonempty(retro_date_text):
        _fail(failed, retro_id, "retro_date", "missing_retro_date")
    else:
        try:
            date.fromisoformat(str(retro_date_text).strip())
        except ValueError as exc:
            raise InputError(f"retro_date 不是 ISO 日期（YYYY-MM-DD）：{retro_date_text}") from exc
    for field in rule.get("required_text", []):
        if not _nonempty(data.get(field)):
            _fail(failed, retro_id, field, f"missing_{field}")
    target = str(data.get("target_checkpoint") or "").strip()
    rollback = str(data.get("rollback_checkpoint") or "").strip()
    if target and rollback and target == rollback:
        _fail(failed, retro_id, "rollback_checkpoint", "rollback_same_as_target")
    actions = data.get("action_items")
    if not isinstance(actions, list) or not actions:
        _fail(failed, retro_id, "action_items", "missing_action_items")
        actions = []
    seen: set[str] = set()
    retro_date_text = str(retro_date_text).strip() if _nonempty(retro_date_text) else ""
    for entry in actions:
        if not isinstance(entry, dict):
            raise InputError("行动项必须是对象")
        action_id = str(entry.get("action_id") or "?")
        if action_id in seen:
            _fail(failed, action_id, "action_id", "duplicate_action_id")
        seen.add(action_id)
        entry = {**entry, "_retro_date": retro_date_text}
        _check_action(entry, failed, contract)
    passed = 0 if failed else 1
    return _stage_result("retro", failed, skipped, passed)


def _overclaim_hit(text: str, terms: list[str]) -> str | None:
    for term in terms:
        if term and term in text:
            return term
    return None


def check_evidence(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["evidence"]
    claims = data.get("claims")
    if not isinstance(claims, list) or not claims:
        raise InputError("证据链夹具缺少非空 `claims` 列表")
    terms = [str(t) for t in rule.get("overclaim_terms", [])]
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in claims:
        if not isinstance(entry, dict):
            raise InputError("结论条目必须是对象")
        claim_id = str(entry.get("claim_id") or "?")
        before = len(failed)
        if not claim_id.startswith("EC"):
            _fail(failed, claim_id, "claim_id", "prefix_not_EC")
        if claim_id in seen:
            _fail(failed, claim_id, "claim_id", "duplicate_claim_id")
        seen.add(claim_id)
        for field in rule.get("required_fields", []):
            if field == "evidence":
                continue
            if not _nonempty(entry.get(field)):
                _fail(failed, claim_id, field, f"missing_{field}")
        evidence = entry.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            _fail(failed, claim_id, "evidence", "missing_evidence")
        else:
            for idx, item in enumerate(evidence):
                if (
                    not isinstance(item, dict)
                    or not _nonempty(item.get("artifact"))
                    or not _nonempty(item.get("locator"))
                ):
                    _fail(failed, claim_id, f"evidence[{idx}]", "missing_artifact_or_locator")
        status = entry.get("status")
        if _nonempty(status) and status not in rule.get("statuses", ["supported", "partial", "unverified"]):
            _fail(failed, claim_id, "status", "invalid_status")
        if status == "unverified" and not _nonempty(entry.get("unverified_note")):
            _fail(failed, claim_id, "unverified_note", "unverified_without_note")
        for field in ("claim", "can_say"):
            value = entry.get(field)
            if isinstance(value, str):
                hit = _overclaim_hit(value, terms)
                if hit:
                    _fail(failed, claim_id, field, f"overclaim_term:{hit}")
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": claim_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("evidence", failed, skipped, passed)


def check_portfolio(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["portfolio"]
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        raise InputError("作品集夹具缺少非空 `entries` 列表")
    required_slots = list(rule.get("required_slots", ["repo", "report", "article", "demo"]))
    run_steps_slots = set(rule.get("run_steps_required_slots", ["repo", "demo"]))
    allowed_categories = [str(c) for c in rule.get("project_categories", [])]
    terms = [str(t) for t in rule.get("overclaim_terms", [])]
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen_entries: set[str] = set()
    slots: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise InputError("作品集条目必须是对象")
        before = len(failed)
        entry_id = str(entry.get("entry_id") or "?")
        if not entry_id.startswith("PF"):
            _fail(failed, entry_id, "entry_id", "prefix_not_PF")
        if entry_id in seen_entries:
            _fail(failed, entry_id, "entry_id", "duplicate_entry_id")
        seen_entries.add(entry_id)
        slot = str(entry.get("slot") or "?")
        if slot not in required_slots:
            _fail(failed, entry_id, "slot", "unknown_slot")
            continue
        if slot in slots:
            _fail(failed, entry_id, "slot", "duplicate_slot")
            continue
        slots[slot] = entry
        if not _nonempty(entry.get("path")):
            _fail(failed, entry_id, "path", "missing_path")
        if slot in run_steps_slots and not _nonempty(entry.get("run_steps")):
            _fail(failed, entry_id, "run_steps", "missing_local_run_steps")
        if not _nonempty(entry.get("answers_question")):
            _fail(failed, entry_id, "answers_question", "missing_answers_question")
        evidence = entry.get("evidence")
        if not _nonempty(evidence):
            _fail(failed, entry_id, "evidence", "missing_evidence")
        elif not _locator_ok(evidence):
            _fail(failed, entry_id, "evidence", "evidence_without_locator")
        category = entry.get("project_category")
        if _nonempty(category):
            if allowed_categories and str(category) not in allowed_categories:
                _fail(failed, entry_id, "project_category", "project_category_not_allowed")
        for field in ("run_steps", "answers_question"):
            value = entry.get(field)
            if isinstance(value, str):
                hit = _overclaim_hit(value, terms)
                if hit:
                    _fail(failed, entry_id, field, f"overclaim_term:{hit}")
        if len(failed) == before:
            passed += 1
    for slot in required_slots:
        if slot not in slots:
            _fail(failed, slot, "slot", "missing_slot")

    story = data.get("project_story")
    story_before = len(failed)
    if not isinstance(story, dict):
        _fail(failed, "project_story", "project_story", "missing_project_story")
    else:
        for field in rule.get("story_fields", []):
            if not _nonempty(story.get(field)):
                _fail(failed, "project_story", field, f"missing_{field}")
            elif isinstance(story.get(field), str):
                hit = _overclaim_hit(str(story.get(field)), terms)
                if hit:
                    _fail(failed, "project_story", field, f"overclaim_term:{hit}")
        for field in rule.get("story_boundary_fields", []):
            if not _nonempty(story.get(field)):
                _fail(failed, "project_story", field, f"missing_{field}")
        can_say = story.get("can_say")
        if isinstance(can_say, str):
            hit = _overclaim_hit(can_say, terms)
            if hit:
                _fail(failed, "project_story", "can_say", f"overclaim_term:{hit}")
    if len(failed) == story_before:
        passed += 1
    return _stage_result("portfolio", failed, skipped, passed)


STAGE_ORDER = ["readiness", "retro", "evidence", "portfolio"]
STAGE_HANDLERS = {
    "readiness": check_readiness,
    "retro": check_retro,
    "evidence": check_evidence,
    "portfolio": check_portfolio,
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
        "not_real_launch": True,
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
    paths: dict[str, Path] = {}
    for stage in STAGE_ORDER:
        value = getattr(args, stage)
        p = Path(value)
        paths[stage] = p if p.is_absolute() else (cwd / p).resolve()
    payload = run_summary(paths)
    _emit(payload)
    return _exit_for(payload["status"])


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言：读取本目录 fixtures/ 下的构造夹具，不联网、不调用任何外部模型或平台 API。"""
    checks = 0

    # 1) readiness：正常全 done、skip 规则、缺陷夹具、释放块校验
    r_ok = _load_json(FIXTURES / "readiness_ok.json")
    r1 = check_readiness(r_ok, _load_contract())
    assert r1["status"] == "ok", r1["failed"]
    assert r1["not_real_launch"] is True and r1["assumptions"] and r1["unverified"]
    assert r1 == check_readiness(r_ok, _load_contract())
    assert r1["passed"] == len(r_ok["items"])
    r_skip = {**r_ok, "items": [*r_ok["items"][:-1], {**r_ok["items"][-1], "status": "na", "reason": "构造示例"}]}
    rs = check_readiness(r_skip, _load_contract())
    assert rs["status"] == "ok_with_skip" and rs["skipped"] and not rs["failed"]
    r_bad = check_readiness(_load_json(FIXTURES / "readiness_bad.json"), _load_contract())
    assert r_bad["status"] == "fail" and r_bad["failed"]
    bad_reasons = {f["reason"] for f in r_bad["failed"]}
    for expected in (
        "done_without_evidence",
        "na_without_reason",
        "pending_not_closed",
        "missing_category_compliance",
        "release_missing:previous_checkpoint",
        "release_invalid_seed",
    ):
        assert expected in bad_reasons, expected
    r_comp_items = [
        {**item, "kind": "legal_advice"} if item.get("category") == "compliance" else item for item in r_ok["items"]
    ]
    r_comp = check_readiness({**r_ok, "items": r_comp_items}, _load_contract())
    assert r_comp["status"] == "fail"
    assert any(f["reason"] == "compliance_not_process_check" for f in r_comp["failed"])
    checks += 1

    # 2) retro：正常、关闭须验证、缺陷夹具、回滚不得等于目标
    t_ok = _load_json(FIXTURES / "retro_ok.json")
    t1 = check_retro(t_ok, _load_contract())
    assert t1["status"] == "ok", t1["failed"]
    assert t1 == check_retro(t_ok, _load_contract())
    t_bad = check_retro(_load_json(FIXTURES / "retro_bad.json"), _load_contract())
    assert t_bad["status"] == "fail"
    t_reasons = {f["reason"] for f in t_bad["failed"]}
    for expected in (
        "closed_without_verification",
        "missing_conclusion",
        "missing_limitation",
        "missing_owner",
        "invalid_status",
        "rollback_same_as_target",
        "due_exceeds_example_window",
    ):
        assert expected in t_reasons, expected
    checks += 1

    # 3) evidence：正常、unverified 记 skip、过度声称与缺环被拦
    e_ok = _load_json(FIXTURES / "evidence_ok.json")
    e1 = check_evidence(e_ok, _load_contract())
    assert e1["status"] == "ok", e1["failed"]
    assert e1 == check_evidence(e_ok, _load_contract())
    e_unv_claim = {
        "claim_id": "EC9001",
        "claim": "构造示例：两 seed 复测尚未完成",
        "evidence": [{"artifact": "benchmark_report.md", "locator": "table#eval_seed"}],
        "limitation": "构造夹具；未跑两 seed 复测",
        "can_say": "目前只有单次离线读数",
        "cannot_say": "两 seed 方向一致",
        "status": "unverified",
        "unverified_note": "构造示例：两 seed 复测未跑",
    }
    e_unv = {**e_ok, "claims": [*e_ok["claims"], e_unv_claim]}
    eu = check_evidence(e_unv, _load_contract())
    assert eu["status"] == "ok_with_skip" and eu["skipped"] and not eu["failed"]
    e_bad = check_evidence(_load_json(FIXTURES / "evidence_bad.json"), _load_contract())
    assert e_bad["status"] == "fail"
    e_reasons = {f["reason"].split(":")[0] for f in e_bad["failed"]}
    for expected in (
        "missing_artifact_or_locator",
        "missing_limitation",
        "overclaim_term",
        "unverified_without_note",
        "invalid_status",
        "duplicate_claim_id",
    ):
        assert expected in e_reasons, expected
    checks += 1

    # 4) portfolio：正常、缺入口/运行说明/故事段被拦、项目类别不得夹带读数与承诺
    p_ok = _load_json(FIXTURES / "portfolio_ok.json")
    p1 = check_portfolio(p_ok, _load_contract())
    assert p1["status"] == "ok", p1["failed"]
    assert p1 == check_portfolio(p_ok, _load_contract())
    p_bad = check_portfolio(_load_json(FIXTURES / "portfolio_bad.json"), _load_contract())
    assert p_bad["status"] == "fail"
    p_reasons = {f["reason"].split(":")[0] for f in p_bad["failed"]}
    for expected in (
        "missing_slot",
        "missing_local_run_steps",
        "missing_path",
        "unknown_slot",
        "missing_approach_tradeoff",
        "project_category_not_allowed",
        "overclaim_term",
    ):
        assert expected in p_reasons, expected
    checks += 1

    # 5) summary：四阶段合并规则
    ok_paths = {
        "readiness": FIXTURES / "readiness_ok.json",
        "retro": FIXTURES / "retro_ok.json",
        "evidence": FIXTURES / "evidence_ok.json",
        "portfolio": FIXTURES / "portfolio_ok.json",
    }
    s_ok = run_summary(ok_paths)
    assert s_ok["status"] == "ok" and s_ok["stages"] == {
        "readiness": "ok",
        "retro": "ok",
        "evidence": "ok",
        "portfolio": "ok",
    }
    s_fail = run_summary({**ok_paths, "readiness": FIXTURES / "readiness_bad.json"})
    assert s_fail["status"] == "fail"
    assert combine_status(["ok", "ok_with_skip", "ok", "ok"]) == "ok_with_skip"
    assert combine_status(["ok", "fail", "ok_with_skip", "ok"]) == "fail"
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
    parser = _Parser(description="C14 上线、复盘与作品集：CPU-only 离线构造夹具检查")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("readiness", "上线清单检查（六类接口行、状态、证据位置、release 块）"),
        ("retro", "上线复盘与行动项检查（结论/限制/下一步、行动项闭环）"),
        ("evidence", "结论与证据链检查（工件与字段位置、限定、过度声称）"),
        ("portfolio", "作品集四入口与项目故事检查"),
    ]:
        sub = subparsers.add_parser(name, help=desc)
        sub.add_argument("--fixture", required=True, help="JSON 夹具文件路径（显式传入，无默认）")
        sub.set_defaults(func=cmd_stage, stage_name=name)
    summary = subparsers.add_parser("summary", help="四阶段汇总（显式传入四个夹具路径）")
    for stage in STAGE_ORDER:
        summary.add_argument(f"--{stage}", required=True, help=f"{stage} 阶段夹具路径（显式传入，无默认）")
    summary.set_defaults(func=cmd_summary, stage_name="summary")
    cp = subparsers.add_parser("check", help="内置关键断言")
    cp.set_defaults(func=cmd_check)
    fp = subparsers.add_parser("figures", help="生成 2 对浅/深 SVG")
    fp.add_argument("--out", default=None, help="可选：输出目录（默认 book/track-c/assets/images/c14）")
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
