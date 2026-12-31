"""A21 软件测试：夹具声明/前缀、子命令 status 与退出码、副本先红后绿、练习 skip。

所有数据为静态 JSON 测试夹具/构造示例，不是数据集、不是题库、不是公司面经；不联网、
不调用任何平台 API，不使用 GPU。这些是软件测试与静态校验，不是模型评测、面试结果、
招聘结论或录用结论。
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import main as cli

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"


def _run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, object] | None, str]:
    code = cli.main(argv)
    captured = capsys.readouterr()
    payload = None
    if captured.out.strip() and captured.out.strip().startswith("{"):
        payload = json.loads(captured.out)
    return code, payload, captured.err


def test_fixtures_have_notice_and_prefixes() -> None:
    for path in sorted(FIXTURES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "_notice" in data, path.name
    concepts = json.loads((FIXTURES / "concepts_ok.json").read_text(encoding="utf-8"))
    assert concepts["concepts"] and all(c["question_id"].startswith("CQ") for c in concepts["concepts"])
    scenarios = json.loads((FIXTURES / "scenarios_ok.json").read_text(encoding="utf-8"))
    assert scenarios["scenarios"] and all(s["scenario_id"].startswith("SQ") for s in scenarios["scenarios"])
    answers = json.loads((FIXTURES / "expression_ok.json").read_text(encoding="utf-8"))
    assert answers["answers"] and all(a["answer_id"].startswith("EQ") for a in answers["answers"])
    contract = json.loads((FIXTURES / "contract.json").read_text(encoding="utf-8"))
    topics = contract["concepts"]["topics"]
    types = contract["scenarios"]["scenario_types"]
    assert len(topics) == 7
    assert len(types) == 6
    assert all(c["topic"] in topics for c in concepts["concepts"])
    assert all(s["scenario_type"] in types for s in scenarios["scenarios"])
    allowed = contract["expression"]["allowed_steps"]
    required = contract["expression"]["required_steps"]
    assert allowed == ["clarify", "conclusion", "mechanism", "business_landing", "boundary"]
    assert required == ["conclusion", "mechanism", "boundary"]
    assert set(required).issubset(set(allowed))
    assert contract["expression"]["min_steps"] == 4


def test_no_runtime_generation_or_seed() -> None:
    source = (BASE / "interview_a.py").read_text(encoding="utf-8")
    assert "GEN_SEED" not in source
    assert "random" not in source
    assert "random" not in (BASE / "practice.py").read_text(encoding="utf-8")


def test_concepts_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["concepts"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["failed"] == []
    assert payload["skipped"] and payload["skipped"][0]["id"] == "CQ0003"
    assert payload["stage"] == "concepts"


def test_concepts_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["concepts", "--fixture", str(FIXTURES / "concepts_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("CQ9001", "invalid_topic") in reasons
    assert ("CQ9001", "missing_one_line_conclusion") in reasons
    assert ("CQ9001", "missing_mechanism") in reasons
    assert ("CQ9001", "missing_source_ref") in reasons
    assert ("CQ9002", "overclaim_marker") in reasons
    assert ("CQ9003", "unverified_without_note") in reasons


def test_scenarios_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["scenarios"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["passed"] == 2
    assert payload["failed"] == []
    assert payload["stage"] == "scenarios"


def test_scenarios_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["scenarios", "--fixture", str(FIXTURES / "scenarios_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("SQ9001", "invalid_scenario_type") in reasons
    assert ("SQ9001", "missing_goal") in reasons
    assert ("SQ9001", "missing_guardrail") in reasons
    assert ("SQ9002", "overclaim_marker") in reasons
    assert ("SQ9003", "unverified_without_note") in reasons


def test_expression_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["expression"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["skipped"] and payload["skipped"][0]["id"] == "EQ0003"
    assert payload["stage"] == "expression"


def test_expression_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["expression", "--fixture", str(FIXTURES / "expression_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("EQ9001", "missing_ref") in reasons
    assert ("EQ9001", "too_few_steps") in reasons
    assert ("EQ9001", "missing_conclusion") in reasons
    assert ("EQ9002", "unknown_step") in reasons
    assert ("EQ9002", "redline_marker") in reasons
    assert ("EQ9003", "unverified_without_note") in reasons
    assert not any(f["reason"] == "ref_not_found" for f in payload["failed"])


def test_summary(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["summary"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"] == {"concepts": "ok_with_skip", "scenarios": "ok", "expression": "ok_with_skip"}


def test_input_errors_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["concepts", "--fixture", str(FIXTURES / "does_not_exist.json")], capsys)
    assert code == 2 and payload is None and "error:" in err
    tmp = tmp_path / "bad_notice.json"
    tmp.write_text(json.dumps({"concepts": []}), encoding="utf-8")
    code, payload, err = _run(["concepts", "--fixture", str(tmp)], capsys)
    assert code == 2 and payload is None and "_notice" in err


def test_copy_red_then_green(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    copy_dir = tmp_path / "copy"
    copy_dir.mkdir()
    for name in ("concepts_ok.json", "scenarios_ok.json", "expression_ok.json", "contract.json"):
        shutil.copy(FIXTURES / name, copy_dir / name)
    code, payload, _ = _run(["summary", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "ok_with_skip"
    concepts_path = copy_dir / "concepts_ok.json"
    concepts = json.loads(concepts_path.read_text(encoding="utf-8"))
    original = concepts["concepts"][0]["one_line_conclusion"]
    concepts["concepts"][0]["one_line_conclusion"] = ""
    concepts_path.write_text(json.dumps(concepts, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["concepts", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "fail"
    assert any(f["reason"] == "missing_one_line_conclusion" for f in payload["failed"])
    concepts["concepts"][0]["one_line_conclusion"] = original
    concepts_path.write_text(json.dumps(concepts, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["concepts", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "ok_with_skip"
    # 夹具源未被改动
    assert (
        json.loads((FIXTURES / "concepts_ok.json").read_text(encoding="utf-8"))["concepts"][0]["one_line_conclusion"]
        != ""
    )


def test_out_writes_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_path = tmp_path / "nested" / "summary.json"
    code, payload, err = _run(["summary", "--out", str(out_path)], capsys)
    assert code == 1 and err == ""
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written == payload


def test_relative_path_resolved_from_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    copy_dir = tmp_path / "fixtures_copy"
    copy_dir.mkdir()
    for name in ("concepts_ok.json", "scenarios_ok.json", "expression_ok.json"):
        shutil.copy(FIXTURES / name, copy_dir / name)
    monkeypatch.chdir(tmp_path)
    code, payload, err = _run(["concepts", "--fixtures", "fixtures_copy"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    code, payload, err = _run(["concepts", "--fixture", "fixtures_copy/concepts_ok.json"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"


def test_check(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["check"])
    out = capsys.readouterr().out
    assert code == 0
    assert "[FAIL]" not in out
    assert "check 汇总：" in out
