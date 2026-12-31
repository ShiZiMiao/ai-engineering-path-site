"""b16 主测试：夹具声明/前缀、四子命令 status 与退出码、副本先红后绿、练习 skip。"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

import resume_story

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"


def _run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, dict[str, object] | None, str]:
    code = resume_story.main(argv)
    captured = capsys.readouterr()
    payload = None
    if captured.out.strip():
        payload = json.loads(captured.out)
    return code, payload, captured.err


def test_fixtures_have_notice_and_prefixes() -> None:
    for path in sorted(FIXTURES.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "_notice" in data, path.name
    bullets = json.loads((FIXTURES / "fixture_resume.json").read_text(encoding="utf-8"))
    assert bullets["bullets"] and all(b["bullet_id"].startswith("RB") for b in bullets["bullets"])
    stars = json.loads((FIXTURES / "fixture_star.json").read_text(encoding="utf-8"))
    assert stars["stars"] and all(s["star_id"].startswith("ST") for s in stars["stars"])
    followups = json.loads((FIXTURES / "fixture_followups.json").read_text(encoding="utf-8"))
    assert followups["followups"] and all(q["qa_id"].startswith("QA") for q in followups["followups"])


def test_no_runtime_generation_or_seed() -> None:
    source = (BASE / "resume_story.py").read_text(encoding="utf-8")
    assert "GEN_SEED" not in source
    assert "random" not in source
    assert "random" not in (BASE / "practice.py").read_text(encoding="utf-8")


def test_star_fixtures_have_no_learning_field() -> None:
    for name in ("fixture_star.json", "fixture_star_bad.json"):
        stars = json.loads((FIXTURES / name).read_text(encoding="utf-8"))["stars"]
        for entry in stars:
            assert "learning" not in entry


def test_contract_has_four_required_and_categories() -> None:
    contract = json.loads((FIXTURES / "contract.json").read_text(encoding="utf-8"))
    assert contract["bullets"]["four_required"] == ["baseline", "metric_definition", "window", "evidence"]
    assert contract["star"]["segments"] == ["situation", "task", "action", "result"]
    assert len(contract["followups"]["categories"]) == 9
    assert contract["example_params"]["window_days"] > 0


def test_bullets_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["bullets"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["skipped"] and payload["skipped"][0]["id"] == "RB0003"


def test_bullets_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["bullets", "--fixture", str(FIXTURES / "fixture_resume_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("RB9001", "missing_baseline") in reasons
    assert ("RB9001", "missing_metric_definition") in reasons
    assert ("RB9001", "missing_window") in reasons
    assert ("RB9001", "missing_evidence") in reasons
    assert ("RB9001", "missing_role") in reasons
    assert ("RB9001", "missing_scope") in reasons
    assert ("RB9001", "missing_limitation") in reasons
    assert ("RB9001", "overclaim_marker") in reasons
    assert ("RB9002", "role_overclaim") in reasons
    assert ("RB9002", "missing_artifact_or_locator") in reasons
    assert ("RB9002", "missing_scope") in reasons
    assert ("RB9002", "unverified_without_note") in reasons
    assert ("RB9003", "invalid_status") in reasons


def test_bullets_missing_interval_not_fail(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data = json.loads((FIXTURES / "fixture_resume.json").read_text(encoding="utf-8"))
    assert all("interval" not in b for b in data["bullets"])
    data["bullets"] = [b for b in data["bullets"] if b["status"] == "verified"]
    path = tmp_path / "resume_no_interval.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code, payload, err = _run(["bullets", "--fixture", str(path)], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["failed"] == []


def test_star_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["star"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["passed"] == 2
    assert payload["failed"] == []


def test_star_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["star", "--fixture", str(FIXTURES / "fixture_star_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("ST9001", "missing_situation") in reasons
    assert ("ST9001", "missing_evidence") in reasons
    assert ("ST9001", "missing_role") in reasons
    assert ("ST9001", "missing_cannot_say") in reasons
    assert ("ST9001", "short_version_inconsistent") in reasons
    assert ("ST9002", "missing_artifact_or_locator") in reasons
    assert ("ST9002", "invalid_status") in reasons
    assert all(f["field"] != "learning" for f in payload["failed"])


def test_star_short_long_mismatch(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    data = json.loads((FIXTURES / "fixture_star.json").read_text(encoding="utf-8"))
    data["stars"][0]["short_conclusion"] = "换了一种说法，结论变强"
    path = tmp_path / "star_mismatch.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    code, payload, err = _run(["star", "--fixture", str(path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert {"id": "ST0001", "field": "short_conclusion", "reason": "short_version_mismatch"} in payload["failed"]


def test_followups_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["followups"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["skipped"] and payload["skipped"][0]["id"] == "QA0003"


def test_followups_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["followups", "--fixture", str(FIXTURES / "fixture_followups_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("QA9001", "invalid_category") in reasons
    assert ("QA9001", "missing_evidence") in reasons
    assert ("QA9001", "missing_limitation") in reasons
    assert ("QA9001", "unverified_without_note") not in reasons
    assert ("QA9002", "missing_answer") in reasons
    assert ("QA9002", "missing_artifact_or_locator") in reasons
    assert ("QA9002", "unverified_without_note") in reasons


def test_summary_normal(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_path = tmp_path / "summary.json"
    code, payload, err = _run(["summary", "--out", str(out_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"] == {
        "bullets": "ok_with_skip",
        "star": "ok",
        "followups": "ok_with_skip",
    }
    assert out_path.exists()


def test_summary_bad_copies_to_out(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    for name in ("fixture_resume.json", "fixture_star.json", "fixture_followups.json"):
        bad = name.replace(".json", "_bad.json")
        shutil.copyfile(FIXTURES / bad, tmp_path / name)
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert set(payload["stages"].values()) == {"fail"}


def test_summary_red_green_copy(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    names = ("fixture_resume.json", "fixture_star.json", "fixture_followups.json")
    for name in names:
        shutil.copyfile(FIXTURES / name, tmp_path / name)
    resume = tmp_path / "fixture_resume.json"
    original = resume.read_text(encoding="utf-8")
    broken = original.replace('"baseline": "基线版本 A（同一时间切分与同一评测脚本）"', '"baseline": ""', 1)
    assert broken != original
    resume.write_text(broken, encoding="utf-8")
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    assert payload["stages"]["bullets"] == "fail"
    resume.write_text(original, encoding="utf-8")
    code, payload, err = _run(["summary", "--fixtures", str(tmp_path)], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"]["bullets"] == "ok_with_skip"


def test_input_errors_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["bullets", "--fixture", str(tmp_path / "missing.json")], capsys)
    assert code == 2 and payload is None and err.startswith("error:")
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    code, payload, err = _run(["star", "--fixture", str(bad)], capsys)
    assert code == 2 and payload is None and err.startswith("error:")
    with pytest.raises(SystemExit) as exc_info:
        resume_story.main(["bullet"])
    assert exc_info.value.code == 2
    missing_notice = tmp_path / "no_notice.json"
    missing_notice.write_text('{"bullets": []}', encoding="utf-8")
    code, payload, err = _run(["bullets", "--fixture", str(missing_notice)], capsys)
    assert code == 2 and "error:" in err


def test_relative_path_by_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    shutil.copyfile(FIXTURES / "fixture_star_bad.json", tmp_path / "copy.json")
    monkeypatch.chdir(tmp_path)
    code, payload, err = _run(["star", "--fixture", "copy.json"], capsys)
    assert code == 1 and payload["status"] == "fail"
    monkeypatch.chdir(BASE)
    code, payload, err = _run(["star", "--fixture", "copy.json"], capsys)
    assert code == 2


def test_fixtures_unchanged_after_bad_runs() -> None:
    before = {p.name: p.read_text(encoding="utf-8") for p in FIXTURES.glob("*.json")}
    resume_story.main(["summary"])
    after = {p.name: p.read_text(encoding="utf-8") for p in FIXTURES.glob("*.json")}
    assert before == after
