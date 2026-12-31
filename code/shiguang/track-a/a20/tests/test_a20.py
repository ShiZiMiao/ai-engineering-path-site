"""A20 软件测试：夹具声明/前缀、子命令 status 与退出码、副本先红后绿、练习 skip。

所有数据为静态 JSON 测试夹具/构造示例，不是数据集、不是招聘材料/面试记录；不联网、
不调用任何平台 API，不使用 GPU。这些是软件测试与静态校验，不是模型评测、招聘结论、
面试结果或录用结论。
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
    resume = json.loads((FIXTURES / "resume_ok.json").read_text(encoding="utf-8"))
    assert resume["bullets"] and all(b["bullet_id"].startswith("RB") for b in resume["bullets"])
    star = json.loads((FIXTURES / "star_ok.json").read_text(encoding="utf-8"))
    assert star["stars"] and all(s["star_id"].startswith("ST") for s in star["stars"])
    followups = json.loads((FIXTURES / "followups_ok.json").read_text(encoding="utf-8"))
    assert followups["followups"] and all(f["followup_id"].startswith("FQ") for f in followups["followups"])
    contract = json.loads((FIXTURES / "contract.json").read_text(encoding="utf-8"))
    categories = contract["followups"]["categories"]
    assert len(categories) == 9
    assert all(f["category"] in categories for f in followups["followups"])


def test_no_runtime_generation_or_seed() -> None:
    source = (BASE / "resume_story.py").read_text(encoding="utf-8")
    assert "GEN_SEED" not in source
    assert "random" not in source
    assert "random" not in (BASE / "practice.py").read_text(encoding="utf-8")


def test_bullets_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["bullets"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["failed"] == []
    assert payload["skipped"] and payload["skipped"][0]["id"] == "RB0003"


def test_bullets_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["bullets", "--fixture", str(FIXTURES / "resume_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("RB9001", "missing_baseline") in reasons
    assert ("RB9001", "overclaim_marker") in reasons
    assert ("RB9002", "role_overclaim") in reasons
    assert ("RB9002", "missing_scope") in reasons
    assert ("RB9002", "overclaim_marker") in reasons
    assert ("RB9002", "missing_evidence") in reasons
    assert ("RB9002", "missing_limitation") in reasons
    assert ("RB9003", "missing_metric_definition") in reasons
    assert ("RB9003", "missing_window") in reasons
    assert ("RB9003", "artifact_not_found") in reasons
    assert ("RB9003", "unverified_without_note") in reasons


def test_star_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["star"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["passed"] == 1
    assert payload["failed"] == []


def test_star_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["star", "--fixture", str(FIXTURES / "star_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("ST9001", "missing_situation") in reasons
    assert ("ST9001", "missing_result") in reasons
    assert ("ST9001", "missing_role") in reasons
    assert ("ST9001", "missing_evidence") in reasons
    assert ("ST9001", "missing_cannot_say") in reasons
    assert ("ST9001", "short_version_mismatch") in reasons
    assert ("ST9002", "role_overclaim") in reasons
    assert ("ST9002", "overclaim_marker") in reasons
    assert ("ST9002", "artifact_not_found") in reasons


def test_followups_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["followups"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 4
    assert payload["skipped"] and payload["skipped"][0]["id"] == "FQ0002"


def test_followups_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["followups", "--fixture", str(FIXTURES / "followups_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("FQ9001", "missing_bullet_ref") in reasons
    assert ("FQ9001", "missing_answer") in reasons
    assert ("FQ9002", "invalid_category") in reasons
    assert ("FQ9002", "invalid_question_topic") in reasons
    assert ("FQ9003", "unverified_without_note") in reasons
    assert ("FQ9004", "topic_mismatch") in reasons
    assert ("FQ9004", "artifact_not_found") in reasons


def test_summary(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["summary"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"] == {"bullets": "ok_with_skip", "star": "ok", "followups": "ok_with_skip"}


def test_input_errors_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["bullets", "--fixture", str(FIXTURES / "does_not_exist.json")], capsys)
    assert code == 2 and payload is None and "error:" in err
    tmp = tmp_path / "bad_notice.json"
    tmp.write_text(json.dumps({"bullets": []}), encoding="utf-8")
    code, payload, err = _run(["bullets", "--fixture", str(tmp)], capsys)
    assert code == 2 and payload is None and "_notice" in err


def test_copy_red_then_green(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    copy_dir = tmp_path / "copy"
    copy_dir.mkdir()
    for name in ("resume_ok.json", "star_ok.json", "followups_ok.json", "contract.json"):
        shutil.copy(FIXTURES / name, copy_dir / name)
    code, payload, _ = _run(["summary", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "ok_with_skip"
    resume_path = copy_dir / "resume_ok.json"
    resume = json.loads(resume_path.read_text(encoding="utf-8"))
    resume["bullets"][0]["baseline"] = ""
    resume_path.write_text(json.dumps(resume, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["bullets", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "fail"
    assert any(f["reason"] == "missing_baseline" for f in payload["failed"])
    resume["bullets"][0]["baseline"] = "基线版本 A（同一时间切分与同一评测脚本）"
    resume_path.write_text(json.dumps(resume, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["bullets", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "ok_with_skip"
    # 夹具源未被改动
    assert json.loads((FIXTURES / "resume_ok.json").read_text(encoding="utf-8"))["bullets"][0]["baseline"] != ""


def test_out_writes_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_path = tmp_path / "nested" / "summary.json"
    code, payload, err = _run(["summary", "--out", str(out_path)], capsys)
    assert code == 1 and err == ""
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written == payload


def test_evidence_files_missing_or_anchor_missing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    copy_dir = tmp_path / "copy"
    copy_dir.mkdir()
    for name in ("resume_ok.json", "star_ok.json", "followups_ok.json", "contract.json"):
        shutil.copy(FIXTURES / name, copy_dir / name)
    resume_path = copy_dir / "resume_ok.json"
    resume = json.loads(resume_path.read_text(encoding="utf-8"))
    resume["bullets"][0]["evidence"][0]["artifact"] = "artifacts/no_such_file.md"
    resume["bullets"][1]["evidence"][0]["locator"] = "#no_such_anchor"
    resume_path.write_text(json.dumps(resume, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["bullets", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("RB0001", "artifact_not_found") in reasons
    assert ("RB0002", "locator_not_found") in reasons


def test_check(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["check"])
    out = capsys.readouterr().out
    assert code == 0
    assert "[FAIL]" not in out
    assert "check 汇总：" in out
