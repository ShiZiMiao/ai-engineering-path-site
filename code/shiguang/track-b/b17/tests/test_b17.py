"""b17 主测试：夹具声明/前缀、四子命令 status 与退出码、副本先红后绿、练习 skip。"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import interview_prep

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"


def _run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, object] | None, str]:
    code = interview_prep.main(argv)
    captured = capsys.readouterr()
    payload = None
    if captured.out.strip():
        payload = json.loads(captured.out)
    return code, payload, captured.err


def test_fixtures_have_notice_and_prefixes() -> None:
    for path in sorted(FIXTURES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "_notice" in data, path.name
    concepts = json.loads((FIXTURES / "fixture_concepts.json").read_text(encoding="utf-8"))
    assert concepts["concepts"] and all(c["question_id"].startswith("IQ") for c in concepts["concepts"])
    scenarios = json.loads((FIXTURES / "fixture_scenarios.json").read_text(encoding="utf-8"))
    assert scenarios["scenarios"] and all(s["scenario_id"].startswith("BS") for s in scenarios["scenarios"])
    answers = json.loads((FIXTURES / "fixture_expression.json").read_text(encoding="utf-8"))
    assert answers["answers"] and all(a["answer_id"].startswith("EX") for a in answers["answers"])


def test_no_runtime_generation_or_seed() -> None:
    source = (BASE / "interview_prep.py").read_text(encoding="utf-8")
    assert "GEN_SEED" not in source
    assert "random" not in source
    assert "random" not in (BASE / "practice.py").read_text(encoding="utf-8")


def test_contract_enums() -> None:
    contract = json.loads((FIXTURES / "contract.json").read_text(encoding="utf-8"))
    assert contract["concepts"]["topics"] == [
        "recsys_ranking",
        "feature_sample",
        "evaluation_experiment",
        "search_ranking",
        "advertising_calibration",
        "risk_drift",
        "deploy_monitoring_compliance",
    ]
    assert contract["scenarios"]["scenario_types"] == [
        "metric_drop",
        "cold_start",
        "imbalance_threshold",
        "offline_online_gap",
        "experiment_inconclusive",
        "cost_latency",
    ]
    allowed = contract["expression"]["allowed_steps"]
    required = contract["expression"]["required_steps"]
    assert allowed == ["clarify", "conclusion", "mechanism", "business_landing", "boundary"]
    assert required == ["conclusion", "mechanism", "boundary"]
    assert set(required).issubset(set(allowed))
    assert contract["expression"]["min_steps"] == 4
    assert contract["example_params"]["max_answer_seconds"] > 0


def test_concepts_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["concepts"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["skipped"] and payload["skipped"][0]["id"] == "IQ0003"


def test_concepts_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["concepts", "--fixture", str(FIXTURES / "fixture_concepts_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("IQ9001", "invalid_topic") in reasons
    assert ("IQ9001", "missing_one_line_conclusion") in reasons
    assert ("IQ9001", "missing_mechanism") in reasons
    assert ("IQ9001", "missing_business_landing") in reasons
    assert ("IQ9001", "missing_pitfall") in reasons
    assert ("IQ9001", "missing_boundary") in reasons
    assert ("IQ9001", "missing_source_ref") in reasons
    assert ("IQ9002", "overclaim_marker") in reasons
    assert ("IQ9003", "unverified_without_note") in reasons


def test_scenarios_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["scenarios"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["passed"] == 2
    assert payload["failed"] == []


def test_scenarios_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["scenarios", "--fixture", str(FIXTURES / "fixture_scenarios_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("BS9001", "invalid_scenario_type") in reasons
    assert ("BS9001", "missing_goal") in reasons
    assert ("BS9001", "missing_constraints") in reasons
    assert ("BS9001", "missing_metric_definition") in reasons
    assert ("BS9001", "missing_baseline") in reasons
    assert ("BS9001", "missing_guardrail") in reasons
    assert ("BS9001", "missing_boundary") in reasons
    assert ("BS9002", "overclaim_marker") in reasons
    assert ("BS9003", "unverified_without_note") in reasons


def test_expression_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["expression"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["skipped"] and payload["skipped"][0]["id"] == "EX0003"


def test_expression_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["expression", "--fixture", str(FIXTURES / "fixture_expression_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("EX9001", "missing_ref") in reasons
    assert ("EX9001", "too_few_steps") in reasons
    assert ("EX9001", "missing_required_step") in reasons
    assert ("EX9001", "missing_conclusion") in reasons
    assert ("EX9001", "missing_evidence_or_mechanism") in reasons
    assert ("EX9001", "missing_limitation") in reasons
    assert ("EX9002", "redline_marker") in reasons
    assert ("EX9002", "unknown_step") in reasons
    assert ("EX9004", "invalid_status") in reasons


def test_expression_ref_not_found_not_fail_by_default(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["expression", "--fixture", str(FIXTURES / "fixture_expression_bad.json")], capsys)
    assert code == 1 and err == ""
    assert all(f["id"] != "EX9003" for f in payload["failed"])
    assert {"id": "EX9003", "reason": "待补特征一致性核对。"} in payload["skipped"]


def test_summary_normal(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_path = tmp_path / "summary.json"
    code, payload, err = _run(["summary", "--out", str(out_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"] == {
        "concepts": "ok_with_skip",
        "scenarios": "ok",
        "expression": "ok_with_skip",
    }
    assert out_path.exists()


def test_summary_bad_copies_to_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for name in ("fixture_concepts.json", "fixture_scenarios.json", "fixture_expression.json"):
        bad = name.replace(".json", "_bad.json")
        shutil.copyfile(FIXTURES / bad, tmp_path / name)
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert set(payload["stages"].values()) == {"fail"}


def test_summary_red_green_copy(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    names = ("fixture_concepts.json", "fixture_scenarios.json", "fixture_expression.json")
    for name in names:
        shutil.copyfile(FIXTURES / name, tmp_path / name)
    concepts = tmp_path / "fixture_concepts.json"
    original = concepts.read_text(encoding="utf-8")
    broken = original.replace(
        '"one_line_conclusion": "AUC 衡量排序能力，不等于概率校准，也不等于线上收益。"', '"one_line_conclusion": ""', 1
    )
    assert broken != original
    concepts.write_text(broken, encoding="utf-8")
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert payload["stages"]["concepts"] == "fail"
    concepts.write_text(original, encoding="utf-8")
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"]["concepts"] == "ok_with_skip"


def test_input_errors_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["concepts", "--fixture", str(tmp_path / "missing.json")], capsys)
    assert code == 2 and payload is None and err.startswith("error:")
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    code, payload, err = _run(["scenarios", "--fixture", str(bad)], capsys)
    assert code == 2 and payload is None and err.startswith("error:")
    with pytest.raises(SystemExit) as exc_info:
        interview_prep.main(["concept"])
    assert exc_info.value.code == 2
    missing_notice = tmp_path / "no_notice.json"
    missing_notice.write_text('{"concepts": []}', encoding="utf-8")
    code, payload, err = _run(["concepts", "--fixture", str(missing_notice)], capsys)
    assert code == 2 and "error:" in err


def test_relative_path_by_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shutil.copyfile(FIXTURES / "fixture_scenarios_bad.json", tmp_path / "copy.json")
    monkeypatch.chdir(tmp_path)
    code, payload, err = _run(["scenarios", "--fixture", "copy.json"], capsys)
    assert code == 1 and payload["status"] == "fail"
    monkeypatch.chdir(BASE)
    code, payload, err = _run(["scenarios", "--fixture", "copy.json"], capsys)
    assert code == 2


def test_fixtures_unchanged_after_bad_runs() -> None:
    before = {p.name: p.read_text(encoding="utf-8") for p in FIXTURES.glob("*.json")}
    interview_prep.main(["summary"])
    after = {p.name: p.read_text(encoding="utf-8") for p in FIXTURES.glob("*.json")}
    assert before == after
