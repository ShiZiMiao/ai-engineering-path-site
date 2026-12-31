"""c15 简历与项目讲述检查（静态 JSON 夹具）。

本脚本只做构造夹具上的规则检查：简历项目条目与量化四件套（bullets）、
STAR 项目讲述（star）、常见追问与证据对齐（followups）与三阶段汇总（summary）。
夹具是**测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经**；
阈值、时间窗与状态是**示例参数，不是招聘标准或公司流程**；不联网、不调用招聘/面试/ATS 平台 API、
不使用 GPU、不需要 API key，不访问服务器，不调用外部模型。
夹具只读；手工改动请复制到 out/ 副本后再传 --fixture。

退出码：0 仅当 status="ok"；1 当 status="ok_with_skip" 或 status="fail"；
2 参数/输入/夹具/规则文件错误（stderr 打 error:）。
输出 JSON 字段：stage、status、passed、failed（id/field/reason）、skipped（id/reason）、
assumptions、unverified、fixture_note、not_real_hiring；summary 另有 stages（各阶段 status）。
检查规则读取 fixtures/contract.json（必填字段、四件套、句子类别、示例参数与过度声称词表）。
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
DATA_NOTE = "测试夹具/构造示例，不是数据集；不用于业务读数；不进入案例圣经"
NOT_REAL_NOTE = "构造夹具与记录校验器，不是真实简历、招聘材料、面试记录或录用结论；示例参数不是招聘标准或公司流程"

ASSUMPTIONS = [
    "夹具是静态构造记录，不是真实简历、招聘材料、面试记录或真实模型读数",
    "简历项目条目六要素：项目定位、场景与约束、角色与范围、动作、可核对结果、证据入口；条目以 CR 前缀编号",
    "量化四件套（baseline、metric_definition、window、evidence）必填；区间/样本量只在有评测协议时补，不因缺区间判 fail",
    "STAR 四段为 situation、task、action、result，四段必填；不检查 Learning；1 分钟版与完整版结论须一致",
    "常见追问按九类组织；回答三步为结论 → 证据位置 → 限定/未验证；unverified 须写 unverified_note 并记 skip",
    "C 侧工件（checkpoint 与版本、训练配置与 seed、benchmark、复现记录与等级、模型卡、对齐安全评测、合规台账）只作证据位置类别，按名称回链前置章节",
    "项目类别只按名称作类别名（P2 小 GPT、P3 图片理解、P5-C 继续预训练与推理 benchmark、P6 毕业项目），不附读数、不写已上线、不写就业承诺",
    "过度声称词表与示例参数（window_days、star_minutes、short_version_minutes）来自 fixtures/contract.json；示例参数不是招聘标准或公司流程",
    "校验器只检查字段格式与状态规则，不校验工件文件是否存在，也不做语义判断；分析类判断由读者按证据链自检",
]
UNVERIFIED = [
    "真实招聘、面试与录用结论（本章只校验构造记录）",
    "真实简历筛选/ATS 解析、在线投递、笔试/在线评测与面试流程（只入 L3 地图并标未验证）",
    "真实模型训练、上线与 benchmark 读数（本章不写也不验证）",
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
    for key in ("window_days", "star_minutes", "short_version_minutes"):
        value = example_params.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise InputError(f"规则文件 example_params.{key} 必须是正整数（示例参数）")
    for key in ("bullets", "star", "followups"):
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
        "not_real_hiring": True,
    }


def _fail(failed: list[dict[str, str]], entry_id: str, field: str, reason: str) -> None:
    failed.append({"id": entry_id, "field": field, "reason": reason})


def _evidence_items_ok(evidence: Any, required: list[str]) -> bool:
    if not isinstance(evidence, list) or not evidence:
        return False
    for item in evidence:
        if not isinstance(item, dict):
            return False
        for key in required:
            if not _nonempty(item.get(key)):
                return False
    return True


def _overclaim_hit(text: str, terms: list[str]) -> str | None:
    for term in terms:
        if term and term in text:
            return term
    return None


def _role_overclaim(role: str, markers: list[str]) -> bool:
    return any(marker and marker in role for marker in markers)


def _check_evidence_field(
    entry: dict[str, Any],
    entry_id: str,
    evidence_required: list[str],
    failed: list[dict[str, str]],
) -> None:
    evidence = entry.get("evidence")
    if not isinstance(evidence, list) or not evidence:
        _fail(failed, entry_id, "evidence", "missing_evidence")
        return
    for idx, item in enumerate(evidence):
        if not _evidence_items_ok([item], evidence_required):
            _fail(failed, entry_id, f"evidence[{idx}]", "missing_artifact_or_locator")


def check_bullets(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["bullets"]
    bullets = data.get("bullets")
    if not isinstance(bullets, list) or not bullets:
        raise InputError("简历项目条目夹具缺少非空 `bullets` 列表")
    required = list(rule.get("required_fields", []))
    evidence_required = list(rule.get("evidence_required", ["artifact", "locator"]))
    terms = [str(t) for t in rule.get("overclaim_terms", [])]
    role_markers = [str(m) for m in rule.get("role_overclaim_markers", [])]
    role_bases = [str(r) for r in rule.get("role_bases", [])]
    repro_levels = [str(r) for r in rule.get("repro_levels", [])]
    statuses = list(rule.get("statuses", ["verified", "unverified"]))
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in bullets:
        if not isinstance(entry, dict):
            raise InputError("简历项目条目必须是对象")
        bullet_id = str(entry.get("bullet_id") or "?")
        before = len(failed)
        if not bullet_id.startswith("CR"):
            _fail(failed, bullet_id, "bullet_id", "prefix_not_CR")
        if bullet_id in seen:
            _fail(failed, bullet_id, "bullet_id", "duplicate_bullet_id")
        seen.add(bullet_id)
        for field in required:
            if field == "evidence":
                continue
            if not _nonempty(entry.get(field)):
                _fail(failed, bullet_id, field, f"missing_{field}")
        _check_evidence_field(entry, bullet_id, evidence_required, failed)
        status = entry.get("status")
        if _nonempty(status) and status not in statuses:
            _fail(failed, bullet_id, "status", "invalid_status")
        if status == "unverified" and not _nonempty(entry.get("unverified_note")):
            _fail(failed, bullet_id, "unverified_note", "unverified_without_note")
        role_basis = entry.get("role_basis")
        if role_bases and _nonempty(role_basis) and role_basis not in role_bases:
            _fail(failed, bullet_id, "role_basis", "invalid_role_basis")
        repro_level = entry.get("repro_level")
        if repro_levels and _nonempty(repro_level) and repro_level not in repro_levels:
            _fail(failed, bullet_id, "repro_level", "invalid_repro_level")
        role = entry.get("role")
        if isinstance(role, str) and _role_overclaim(role, role_markers):
            _fail(failed, bullet_id, "role", "role_overclaim")
        for field in ("project", "action", "result", "scope", "limitation"):
            value = entry.get(field)
            if isinstance(value, str):
                hit = _overclaim_hit(value, terms)
                if hit:
                    _fail(failed, bullet_id, field, f"overclaim_term:{hit}")
                    break
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": bullet_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("bullets", failed, skipped, passed)


def check_star(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["star"]
    stars = data.get("stars")
    if not isinstance(stars, list) or not stars:
        raise InputError("STAR 讲述夹具缺少非空 `stars` 列表")
    evidence_required = list(rule.get("evidence_required", ["artifact", "locator"]))
    terms = [str(t) for t in rule.get("overclaim_terms", [])]
    role_markers = [str(m) for m in rule.get("role_overclaim_markers", [])]
    statuses = list(rule.get("statuses", ["verified", "unverified"]))
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in stars:
        if not isinstance(entry, dict):
            raise InputError("STAR 讲述必须是对象")
        star_id = str(entry.get("star_id") or "?")
        before = len(failed)
        if not star_id.startswith("CS"):
            _fail(failed, star_id, "star_id", "prefix_not_CS")
        if star_id in seen:
            _fail(failed, star_id, "star_id", "duplicate_star_id")
        seen.add(star_id)
        for field in ("situation", "task", "action", "result", "limitation"):
            if not _nonempty(entry.get(field)):
                _fail(failed, star_id, field, f"missing_{field}")
        for field in (
            "role",
            "can_say",
            "cannot_say",
            "unverified",
            "short_conclusion",
            "long_conclusion",
            "project_ref",
        ):
            if not _nonempty(entry.get(field)):
                _fail(failed, star_id, field, f"missing_{field}")
        _check_evidence_field(entry, star_id, evidence_required, failed)
        status = entry.get("status")
        if _nonempty(status) and status not in statuses:
            _fail(failed, star_id, "status", "invalid_status")
        if status == "unverified" and not _nonempty(entry.get("unverified_note")):
            _fail(failed, star_id, "unverified_note", "unverified_without_note")
        short_conclusion = entry.get("short_conclusion")
        long_conclusion = entry.get("long_conclusion")
        if entry.get("short_version_consistent") is not True or (
            _nonempty(short_conclusion) and _nonempty(long_conclusion) and short_conclusion != long_conclusion
        ):
            _fail(failed, star_id, "short_version_consistent", "short_version_mismatch")
        role = entry.get("role")
        if isinstance(role, str) and _role_overclaim(role, role_markers):
            _fail(failed, star_id, "role", "role_overclaim")
        for field in (
            "situation",
            "task",
            "action",
            "result",
            "can_say",
            "limitation",
            "short_conclusion",
            "long_conclusion",
        ):
            value = entry.get(field)
            if isinstance(value, str):
                hit = _overclaim_hit(value, terms)
                if hit:
                    _fail(failed, star_id, field, f"overclaim_term:{hit}")
                    break
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": star_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("star", failed, skipped, passed)


def check_followups(data: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    rule = contract["followups"]
    items = data.get("followups")
    if not isinstance(items, list) or not items:
        raise InputError("常见追问夹具缺少非空 `followups` 列表")
    required = list(rule.get("required_fields", []))
    evidence_required = list(rule.get("evidence_required", ["artifact", "locator"]))
    categories = [str(c) for c in rule.get("categories", [])]
    terms = [str(t) for t in rule.get("overclaim_terms", [])]
    statuses = list(rule.get("statuses", ["answered", "partial", "unverified"]))
    failed: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    passed = 0
    seen: set[str] = set()
    for entry in items:
        if not isinstance(entry, dict):
            raise InputError("常见追问必须是对象")
        followup_id = str(entry.get("followup_id") or "?")
        before = len(failed)
        if not followup_id.startswith("CF"):
            _fail(failed, followup_id, "followup_id", "prefix_not_CF")
        if followup_id in seen:
            _fail(failed, followup_id, "followup_id", "duplicate_followup_id")
        seen.add(followup_id)
        for field in required:
            if field == "evidence":
                continue
            if not _nonempty(entry.get(field)):
                _fail(failed, followup_id, field, f"missing_{field}")
        bullet_ref = entry.get("bullet_ref")
        if _nonempty(bullet_ref) and not str(bullet_ref).startswith("CR"):
            _fail(failed, followup_id, "bullet_ref", "invalid_bullet_ref")
        category = entry.get("category")
        if _nonempty(category) and categories and str(category) not in categories:
            _fail(failed, followup_id, "category", "invalid_category")
        _check_evidence_field(entry, followup_id, evidence_required, failed)
        status = entry.get("status")
        if _nonempty(status) and status not in statuses:
            _fail(failed, followup_id, "status", "invalid_status")
        if status == "unverified" and not _nonempty(entry.get("unverified_note")):
            _fail(failed, followup_id, "unverified_note", "unverified_without_note")
        for field in ("question", "answer"):
            value = entry.get(field)
            if isinstance(value, str):
                hit = _overclaim_hit(value, terms)
                if hit:
                    _fail(failed, followup_id, field, f"overclaim_term:{hit}")
                    break
        if len(failed) != before:
            continue
        if status == "unverified":
            skipped.append({"id": followup_id, "reason": str(entry.get("unverified_note"))})
        else:
            passed += 1
    return _stage_result("followups", failed, skipped, passed)


STAGE_ORDER = ["bullets", "star", "followups"]
STAGE_HANDLERS = {
    "bullets": check_bullets,
    "star": check_star,
    "followups": check_followups,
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
        "not_real_hiring": True,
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
    mapping = {"bullets": args.resume, "star": args.star, "followups": args.followups}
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

    # 1) bullets：正常、unverified 记 skip、缺陷夹具、四件套与角色/过度声称
    b_ok = _load_json(FIXTURES / "resume_ok.json")
    b1 = check_bullets(b_ok, contract)
    assert b1["status"] == "ok", b1["failed"]
    assert b1["not_real_hiring"] is True and b1["assumptions"] and b1["unverified"]
    assert b1 == check_bullets(b_ok, contract)
    assert b1["passed"] == len(b_ok["bullets"])
    unv_bullet = {
        **b_ok["bullets"][0],
        "bullet_id": "CR9001",
        "status": "unverified",
        "unverified_note": "构造示例：多 seed 复跑未做",
    }
    bu = check_bullets({**b_ok, "bullets": [*b_ok["bullets"], unv_bullet]}, contract)
    assert bu["status"] == "ok_with_skip" and bu["skipped"] and not bu["failed"]
    b_bad = check_bullets(_load_json(FIXTURES / "resume_bad.json"), contract)
    assert b_bad["status"] == "fail" and b_bad["failed"]
    b_reasons = {f["reason"].split(":")[0] for f in b_bad["failed"]}
    for expected in (
        "missing_baseline",
        "missing_metric_definition",
        "missing_window",
        "missing_evidence",
        "missing_artifact_or_locator",
        "role_overclaim",
        "overclaim_term",
        "unverified_without_note",
        "invalid_status",
    ):
        assert expected in b_reasons, expected
    checks += 1

    # 2) star：正常、两版一致、Learning 不检查、缺陷夹具
    s_ok = _load_json(FIXTURES / "star_ok.json")
    s1 = check_star(s_ok, contract)
    assert s1["status"] == "ok", s1["failed"]
    assert s1 == check_star(s_ok, contract)
    with_learning = {**s_ok, "stars": [{**s_ok["stars"][0], "learning": "构造示例：可选收尾"}]}
    assert check_star(with_learning, contract)["status"] == "ok"
    mismatch_star = {**s_ok["stars"][0], "short_conclusion": "构造示例：两版结论不一致"}
    sm = check_star({**s_ok, "stars": [mismatch_star]}, contract)
    assert sm["status"] == "fail" and any(f["reason"] == "short_version_mismatch" for f in sm["failed"])
    s_bad = check_star(_load_json(FIXTURES / "star_bad.json"), contract)
    assert s_bad["status"] == "fail"
    s_reasons = {f["reason"].split(":")[0] for f in s_bad["failed"]}
    for expected in (
        "missing_task",
        "missing_limitation",
        "missing_evidence",
        "missing_artifact_or_locator",
        "short_version_mismatch",
        "overclaim_term",
        "unverified_without_note",
    ):
        assert expected in s_reasons, expected
    checks += 1

    # 3) followups：正常、unverified 记 skip、缺陷夹具
    f_ok = _load_json(FIXTURES / "followups_ok.json")
    f1 = check_followups(f_ok, contract)
    assert f1["status"] == "ok", f1["failed"]
    assert f1 == check_followups(f_ok, contract)
    unv_followup = {
        **f_ok["followups"][0],
        "followup_id": "CF9001",
        "status": "unverified",
        "unverified_note": "构造示例：多 seed 复跑未做",
    }
    fu = check_followups({**f_ok, "followups": [*f_ok["followups"], unv_followup]}, contract)
    assert fu["status"] == "ok_with_skip" and fu["skipped"] and not fu["failed"]
    f_bad = check_followups(_load_json(FIXTURES / "followups_bad.json"), contract)
    assert f_bad["status"] == "fail"
    f_reasons = {f["reason"].split(":")[0] for f in f_bad["failed"]}
    for expected in (
        "invalid_category",
        "invalid_bullet_ref",
        "missing_question",
        "missing_answer",
        "missing_limitation",
        "missing_artifact_or_locator",
        "overclaim_term",
        "unverified_without_note",
        "invalid_status",
    ):
        assert expected in f_reasons, expected
    checks += 1

    # 4) summary：三阶段合并规则
    ok_paths = {
        "bullets": FIXTURES / "resume_ok.json",
        "star": FIXTURES / "star_ok.json",
        "followups": FIXTURES / "followups_ok.json",
    }
    s_ok_summary = run_summary(ok_paths)
    assert s_ok_summary["status"] == "ok" and s_ok_summary["stages"] == {
        "bullets": "ok",
        "star": "ok",
        "followups": "ok",
    }
    s_fail = run_summary({**ok_paths, "bullets": FIXTURES / "resume_bad.json"})
    assert s_fail["status"] == "fail"
    assert combine_status(["ok", "ok_with_skip", "ok"]) == "ok_with_skip"
    assert combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
    checks += 1

    # 5) 规则文件与夹具声明：示例参数、词表、_notice
    example_params = contract["example_params"]
    assert example_params["window_days"] > 0 and example_params["star_minutes"] > 0
    for rule_name in ("bullets", "star", "followups"):
        assert contract[rule_name].get("overclaim_terms")
        assert contract[rule_name].get("evidence_required") == ["artifact", "locator"]
    assert len(contract["followups"]["categories"]) == 9
    for name in (
        "resume_ok.json",
        "resume_bad.json",
        "star_ok.json",
        "star_bad.json",
        "followups_ok.json",
        "followups_bad.json",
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
    parser = _Parser(description="C15 简历与项目讲述：CPU-only 离线构造夹具检查")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, desc in [
        ("bullets", "简历项目条目与量化四件套检查（六要素、四件套、角色边界、过度声称）"),
        ("star", "STAR 项目讲述检查（S/T/A/R 四段、证据、1 分钟版与完整版一致）"),
        ("followups", "常见追问与证据对齐检查（九类、证据、限定、未验证说明）"),
    ]:
        sub = subparsers.add_parser(name, help=desc)
        sub.add_argument("--fixture", required=True, help="JSON 夹具文件路径（显式传入，无默认）")
        sub.set_defaults(func=cmd_stage, stage_name=name)
    summary = subparsers.add_parser("summary", help="三阶段汇总（显式传入三个夹具路径）")
    summary.add_argument("--resume", required=True, help="简历项目条目夹具路径（显式传入，无默认）")
    summary.add_argument("--star", required=True, help="STAR 讲述夹具路径（显式传入，无默认）")
    summary.add_argument("--followups", required=True, help="常见追问夹具路径（显式传入，无默认）")
    summary.set_defaults(func=cmd_summary, stage_name="summary")
    cp = subparsers.add_parser("check", help="内置关键断言")
    cp.set_defaults(func=cmd_check)
    fp = subparsers.add_parser("figures", help="生成 2 对浅/深 SVG")
    fp.add_argument("--out", default=None, help="可选：输出目录（默认 book/track-c/assets/images/c15）")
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
