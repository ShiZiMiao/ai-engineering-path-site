"""b15 主测试：夹具声明/前缀、五子命令 status 与退出码、副本先红后绿、练习 skip。"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import launch_review

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"


def _run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, object] | None, str]:
    code = launch_review.main(argv)
    captured = capsys.readouterr()
    payload = None
    if captured.out.strip():
        payload = json.loads(captured.out)
    return code, payload, captured.err


def test_fixtures_have_notice_and_prefixes() -> None:
    for path in sorted(FIXTURES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "_notice" in data, path.name
    plan = json.loads((FIXTURES / "fixture_launch_plan.json").read_text(encoding="utf-8"))
    assert plan["items"] and all(item["item_id"].startswith("LP") for item in plan["items"])
    retro = json.loads((FIXTURES / "fixture_retro.json").read_text(encoding="utf-8"))
    assert retro["retro_id"].startswith("RT")
    assert all(action["action_id"].startswith("RT") for action in retro["action_items"])
    claims = json.loads((FIXTURES / "fixture_claims.json").read_text(encoding="utf-8"))
    assert claims["claims"] and all(c["claim_id"].startswith("CL") for c in claims["claims"])
    portfolio = json.loads((FIXTURES / "fixture_portfolio.json").read_text(encoding="utf-8"))
    assert [e["slot"] for e in portfolio["entries"]] == ["repo", "report", "article", "demo"]
    assert portfolio["entries"][0]["run_steps"]
    assert portfolio["entries"][3]["run_steps"]


def test_no_runtime_generation_or_seed() -> None:
    source = (BASE / "launch_review.py").read_text(encoding="utf-8")
    assert "GEN_SEED" not in source
    assert "random" not in source
    assert "random" not in (BASE / "practice.py").read_text(encoding="utf-8")


def test_checklist_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["checklist"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["passed"] == 7
    assert payload["failed"] == []


def test_checklist_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["checklist", "--fixture", str(FIXTURES / "fixture_launch_plan_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("LP9001", "done_without_evidence") in reasons
    assert ("LP9001", "missing_owner") in reasons
    assert ("LP9003", "pending_not_closed") in reasons
    assert ("LP9004", "na_without_reason") in reasons


def test_retro_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["retro"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["failed"] == []


def test_retro_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["retro", "--fixture", str(FIXTURES / "fixture_retro_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("RT9", "missing_limitation") in reasons
    assert ("RT9", "missing_next_step") in reasons
    assert ("RT9001", "missing_owner") in reasons
    assert ("RT9001", "missing_due") in reasons
    assert ("RT9002", "closed_without_verification") in reasons


def test_claims_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["claims"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["skipped"] and payload["skipped"][0]["id"] == "CL0003"


def test_claims_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["claims", "--fixture", str(FIXTURES / "fixture_claims_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("CL9001", "missing_evidence") in reasons
    assert ("CL9001", "missing_limitation") in reasons
    assert ("CL9002", "missing_artifact_or_locator") in reasons
    assert ("CL9003", "unverified_without_note") in reasons


def test_portfolio_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["portfolio"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["passed"] == 4
    assert payload["failed"] == []


def test_portfolio_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["portfolio", "--fixture", str(FIXTURES / "fixture_portfolio_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("article", "missing_slot") in reasons
    assert ("repo", "missing_path") in reasons
    assert ("repo", "missing_local_run_steps") in reasons
    assert ("demo", "missing_local_run_steps") in reasons
    assert ("project_story", "missing_approach_tradeoff") in reasons
    assert ("project_story", "missing_boundary_unverified") in reasons


def test_summary_normal(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_path = tmp_path / "summary.json"
    code, payload, err = _run(["summary", "--out", str(out_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"] == {
        "checklist": "ok",
        "retro": "ok",
        "claims": "ok_with_skip",
        "portfolio": "ok",
    }
    assert out_path.exists()


def test_summary_bad_copies_to_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for name in ("fixture_launch_plan.json", "fixture_retro.json", "fixture_claims.json", "fixture_portfolio.json"):
        bad = name.replace(".json", "_bad.json")
        shutil.copyfile(FIXTURES / bad, tmp_path / name)
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert set(payload["stages"].values()) == {"fail"}


def test_summary_red_green_copy(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    names = ("fixture_launch_plan.json", "fixture_retro.json", "fixture_claims.json", "fixture_portfolio.json")
    for name in names:
        shutil.copyfile(FIXTURES / name, tmp_path / name)
    plan = tmp_path / "fixture_launch_plan.json"
    original = plan.read_text(encoding="utf-8")
    broken = original.replace('"status": "done"', '"status": "pending"', 1)
    assert broken != original
    plan.write_text(broken, encoding="utf-8")
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert payload["stages"]["checklist"] == "fail"
    plan.write_text(original, encoding="utf-8")
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"]["checklist"] == "ok"


def test_checklist_unknown_and_missing_category(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data = json.loads((FIXTURES / "fixture_launch_plan.json").read_text(encoding="utf-8"))
    data["items"][0]["category"] = "unknown_cat"
    unknown = tmp_path / "unknown.json"
    unknown.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code, payload, err = _run(["checklist", "--fixture", str(unknown)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert {"id": "LP0001", "field": "category", "reason": "invalid_category"} in payload["failed"]
    assert any(f["reason"] == "missing_category_data" for f in payload["failed"])
    data2 = json.loads((FIXTURES / "fixture_launch_plan.json").read_text(encoding="utf-8"))
    data2["items"] = [item for item in data2["items"] if item["category"] != "monitoring"]
    missing = tmp_path / "missing.json"
    missing.write_text(json.dumps(data2, ensure_ascii=False), encoding="utf-8")
    code, payload, err = _run(["checklist", "--fixture", str(missing)], capsys)
    assert code == 1 and err == ""
    assert {"id": "categories", "field": "category", "reason": "missing_category_monitoring"} in payload["failed"]


def test_input_errors_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["checklist", "--fixture", str(tmp_path / "missing.json")], capsys)
    assert code == 2 and payload is None and err.startswith("error:")
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    code, payload, err = _run(["claims", "--fixture", str(bad)], capsys)
    assert code == 2 and payload is None and err.startswith("error:")
    with pytest.raises(SystemExit) as exc_info:
        launch_review.main(["claim"])
    assert exc_info.value.code == 2
    missing_notice = tmp_path / "no_notice.json"
    missing_notice.write_text('{"items": []}', encoding="utf-8")
    code, payload, err = _run(["checklist", "--fixture", str(missing_notice)], capsys)
    assert code == 2 and "error:" in err


def test_relative_path_by_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shutil.copyfile(FIXTURES / "fixture_retro_bad.json", tmp_path / "copy.json")
    monkeypatch.chdir(tmp_path)
    code, payload, err = _run(["retro", "--fixture", "copy.json"], capsys)
    assert code == 1 and payload["status"] == "fail"
    monkeypatch.chdir(BASE)
    code, payload, err = _run(["retro", "--fixture", "copy.json"], capsys)
    assert code == 2


def test_fixtures_unchanged_after_bad_runs() -> None:
    before = {p.name: p.read_text(encoding="utf-8") for p in FIXTURES.glob("*.json")}
    launch_review.main(["summary"])
    after = {p.name: p.read_text(encoding="utf-8") for p in FIXTURES.glob("*.json")}
    assert before == after
