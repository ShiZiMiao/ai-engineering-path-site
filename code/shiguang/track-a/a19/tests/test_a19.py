"""A19 软件测试：夹具声明/前缀、子命令 status 与退出码、副本先红后绿、练习 skip。

所有数据为静态 JSON 测试夹具/构造示例，不是平台上线记录/用户反馈/招聘材料；不联网、
不调用任何平台 API，不使用 GPU。这些是软件测试与静态校验，不是模型评测、上线结论、
招聘结论或合规审计。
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
    plan = json.loads((FIXTURES / "launch_plan_ok.json").read_text(encoding="utf-8"))
    assert plan["items"] and all(item["item_id"].startswith("LK") for item in plan["items"])
    retro = json.loads((FIXTURES / "retro_ok.json").read_text(encoding="utf-8"))
    assert retro["retro_id"].startswith("RR")
    assert all(action["action_id"].startswith("RR") for action in retro["action_items"])
    claims = json.loads((FIXTURES / "claims_ok.json").read_text(encoding="utf-8"))
    assert claims["claims"] and all(c["claim_id"].startswith("EC") for c in claims["claims"])
    portfolio = json.loads((FIXTURES / "portfolio_ok.json").read_text(encoding="utf-8"))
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
    code, payload, err = _run(["checklist", "--fixture", str(FIXTURES / "launch_plan_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("LK9001", "done_without_evidence") in reasons
    assert ("LK9001", "missing_owner") in reasons
    assert ("LK9002", "invalid_category") in reasons
    assert ("LK9003", "pending_not_closed") in reasons
    assert ("LK9004", "na_without_reason") in reasons
    assert any(f["id"] == "categories" and f["reason"].startswith("missing_category_") for f in payload["failed"])


def test_retro_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["retro"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["failed"] == []


def test_retro_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["retro", "--fixture", str(FIXTURES / "retro_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("RR9", "missing_limitation") in reasons
    assert ("RR9", "missing_next_step") in reasons
    assert ("RR9001", "missing_owner") in reasons
    assert ("RR9001", "missing_due") in reasons
    assert ("RR9002", "closed_without_verification") in reasons


def test_claims_normal_has_skip(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["claims"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["passed"] == 2
    assert payload["skipped"] and payload["skipped"][0]["id"] == "EC0003"


def test_claims_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["claims", "--fixture", str(FIXTURES / "claims_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("EC9001", "missing_evidence") in reasons
    assert ("EC9001", "missing_limitation") in reasons
    assert ("EC9002", "missing_artifact_or_locator") in reasons
    assert ("EC9003", "unverified_without_note") in reasons


def test_portfolio_normal(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["portfolio"], capsys)
    assert code == 0 and err == ""
    assert payload["status"] == "ok"
    assert payload["passed"] == 4
    assert payload["failed"] == []


def test_portfolio_bad(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["portfolio", "--fixture", str(FIXTURES / "portfolio_bad.json")], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("article", "missing_slot") in reasons
    assert ("repo", "missing_local_run_steps") in reasons
    assert ("report", "missing_evidence") in reasons
    assert ("project_story", "missing_approach_tradeoff") in reasons
    assert ("project_story", "missing_unverified") in reasons


def test_summary(capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["summary"], capsys)
    assert code == 1 and err == ""
    assert payload["status"] == "ok_with_skip"
    assert payload["stages"] == {"checklist": "ok", "retro": "ok", "claims": "ok_with_skip", "portfolio": "ok"}


def test_input_errors_exit_2(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload, err = _run(["checklist", "--fixture", str(FIXTURES / "does_not_exist.json")], capsys)
    assert code == 2 and payload is None and "error:" in err
    tmp = tmp_path / "bad_notice.json"
    tmp.write_text(json.dumps({"items": []}), encoding="utf-8")
    code, payload, err = _run(["checklist", "--fixture", str(tmp)], capsys)
    assert code == 2 and payload is None and "_notice" in err


def test_copy_red_then_green(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    copy_dir = tmp_path / "copy"
    copy_dir.mkdir()
    for name in ("launch_plan_ok.json", "retro_ok.json", "claims_ok.json", "portfolio_ok.json", "contract.json"):
        shutil.copy(FIXTURES / name, copy_dir / name)
    code, payload, _ = _run(["summary", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "ok_with_skip"
    plan_path = copy_dir / "launch_plan_ok.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["items"][0]["status"] = "pending"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["checklist", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "fail"
    plan["items"][0]["status"] = "done"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["checklist", "--fixtures", str(copy_dir)], capsys)
    assert code == 0 and payload["status"] == "ok"
    # 夹具源未被改动
    assert json.loads((FIXTURES / "launch_plan_ok.json").read_text(encoding="utf-8"))["items"][0]["status"] == "done"


def test_out_writes_json(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out_path = tmp_path / "nested" / "summary.json"
    code, payload, err = _run(["summary", "--out", str(out_path)], capsys)
    assert code == 1 and err == ""
    written = json.loads(out_path.read_text(encoding="utf-8"))
    assert written == payload


def test_evidence_files_missing_or_anchor_missing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    copy_dir = tmp_path / "copy"
    copy_dir.mkdir()
    for name in ("launch_plan_ok.json", "retro_ok.json", "claims_ok.json", "portfolio_ok.json", "contract.json"):
        shutil.copy(FIXTURES / name, copy_dir / name)
    plan_path = copy_dir / "launch_plan_ok.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    plan["items"][0]["evidence"] = "artifacts/no_such_file.md#columns"
    plan["items"][1]["evidence"] = "artifacts/eval_report.md#no_such_anchor"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    code, payload, _ = _run(["checklist", "--fixtures", str(copy_dir)], capsys)
    assert code == 1 and payload["status"] == "fail"
    reasons = {(f["id"], f["reason"]) for f in payload["failed"]}
    assert ("LK0001", "artifact_not_found") in reasons
    assert ("LK0002", "locator_not_found") in reasons


def test_check(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["check"])
    out = capsys.readouterr().out
    assert code == 0
    assert "[FAIL]" not in out
    assert "check 汇总：" in out
