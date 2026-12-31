"""C14 软件测试：验证命令行工具行为（不是模型评测、不是上线结论、不是招聘结论）。

夹具是测试夹具/构造示例，不是数据集；不用于业务读数。
所有参数显式传入；CLI 退出码：ok→0，ok_with_skip/fail→1，错误→2（stderr 打 error:）。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import launch_review  # noqa: E402

FIX = ROOT / "fixtures"


def run_cli(*args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONUTF8": "1"}
    return subprocess.run(
        [sys.executable, str(ROOT / "main.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )


def _load(name: str) -> dict:
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def _contract() -> dict:
    return json.loads((FIX / "contract.json").read_text(encoding="utf-8"))


# ---- helpers ----


def test_locator_ok():
    assert launch_review._locator_ok("eval_protocol.md#frozen")
    assert launch_review._locator_ok("a.md#x; b.json#y")
    assert launch_review._locator_ok("a.md#x, b.json#y")
    assert launch_review._locator_ok("a.md#x；b.json#y")
    assert launch_review._locator_ok("a.md#x，b.json#y")
    assert not launch_review._locator_ok("a.md#x；b.json")
    assert not launch_review._locator_ok("")
    assert not launch_review._locator_ok("eval_protocol.md")
    assert not launch_review._locator_ok("a.md#")
    assert not launch_review._locator_ok("#x")
    assert not launch_review._locator_ok("a.md#x; ")


# ---- readiness ----


def test_readiness_ok_and_deterministic():
    data = _load("readiness_ok.json")
    res = launch_review.check_readiness(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == launch_review.check_readiness(data, _contract())
    assert res["not_real_launch"] is True and res["assumptions"] and res["unverified"]
    assert res["passed"] == len(data["items"])
    assert res["skipped"] == [] and res["failed"] == []


def test_readiness_skip_and_fail_rules():
    data = _load("readiness_ok.json")
    items = [*data["items"][:-1], {**data["items"][-1], "status": "na", "reason": "构造示例：本轮不适用"}]
    res = launch_review.check_readiness({**data, "items": items}, _contract())
    assert res["status"] == "ok_with_skip"
    assert res["skipped"] == [{"id": "LR0006", "reason": "构造示例：本轮不适用"}]
    assert res["failed"] == []
    bad = launch_review.check_readiness(_load("readiness_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"] for f in bad["failed"]}
    assert "done_without_evidence" in reasons
    assert "na_without_reason" in reasons
    assert "pending_not_closed" in reasons
    assert "evidence_without_locator" in reasons
    assert "missing_category_compliance" in reasons
    assert "release_missing:previous_checkpoint" in reasons
    assert "release_invalid_seed" in reasons


def test_readiness_compliance_kind_and_structure_errors():
    data = _load("readiness_ok.json")
    items = [{**it, "kind": "legal_advice"} if it.get("category") == "compliance" else it for it in data["items"]]
    res = launch_review.check_readiness({**data, "items": items}, _contract())
    assert res["status"] == "fail"
    assert any(f["reason"] == "compliance_not_process_check" for f in res["failed"])
    with pytest.raises(launch_review.InputError):
        launch_review.check_readiness({**data, "items": []}, _contract())
    broken = _load("readiness_ok.json")
    broken.pop("release")
    with pytest.raises(launch_review.InputError):
        launch_review.check_readiness(broken, _contract())


# ---- retro ----


def test_retro_ok_and_bad():
    data = _load("retro_ok.json")
    res = launch_review.check_retro(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == launch_review.check_retro(data, _contract())
    bad = launch_review.check_retro(_load("retro_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"] for f in bad["failed"]}
    assert "closed_without_verification" in reasons
    assert "missing_conclusion" in reasons
    assert "missing_limitation" in reasons
    assert "missing_owner" in reasons
    assert "invalid_status" in reasons
    assert "rollback_same_as_target" in reasons
    assert "due_exceeds_example_window" in reasons


def test_retro_action_rules_and_invalid_date():
    data = _load("retro_ok.json")
    actions = data["action_items"]
    assert all(a["due"] <= "2027-01-03" for a in actions)
    broken = {**data, "retro_date": "2026/12/20"}
    with pytest.raises(launch_review.InputError):
        launch_review.check_retro(broken, _contract())
    no_action = {**data, "action_items": []}
    res = launch_review.check_retro(no_action, _contract())
    assert res["status"] == "fail" and any(f["reason"] == "missing_action_items" for f in res["failed"])


# ---- evidence ----


def test_evidence_ok_skip_and_bad():
    data = _load("evidence_ok.json")
    res = launch_review.check_evidence(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == launch_review.check_evidence(data, _contract())
    unv = {
        "claim_id": "EC0003",
        "claim": "构造示例：尚未复测",
        "evidence": [{"artifact": "eval_protocol.md", "locator": "frozen"}],
        "limitation": "构造夹具；未跑复测。",
        "can_say": "目前只有单次读数。",
        "cannot_say": "复测方向一致。",
        "status": "unverified",
        "unverified_note": "构造示例：复测未跑",
    }
    res2 = launch_review.check_evidence({**data, "claims": [*data["claims"], unv]}, _contract())
    assert res2["status"] == "ok_with_skip"
    assert res2["skipped"] == [{"id": "EC0003", "reason": "构造示例：复测未跑"}]
    bad = launch_review.check_evidence(_load("evidence_bad.json"), _contract())
    assert bad["status"] == "fail"
    base_reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
    assert "missing_artifact_or_locator" in base_reasons
    assert "missing_limitation" in base_reasons
    assert "overclaim_term" in base_reasons
    assert "unverified_without_note" in base_reasons
    assert "invalid_status" in base_reasons
    assert "duplicate_claim_id" in base_reasons


def test_evidence_overclaim_terms():
    data = _load("evidence_ok.json")
    bad_claim = {**data["claims"][0], "can_say": "构造示例：全面领先"}
    res = launch_review.check_evidence({**data, "claims": [bad_claim]}, _contract())
    assert res["status"] == "fail"
    assert any(f["reason"] == "overclaim_term:全面领先" for f in res["failed"])


# ---- portfolio ----


def test_portfolio_ok_and_bad():
    data = _load("portfolio_ok.json")
    res = launch_review.check_portfolio(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == launch_review.check_portfolio(data, _contract())
    bad = launch_review.check_portfolio(_load("portfolio_bad.json"), _contract())
    assert bad["status"] == "fail"
    base_reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
    assert "missing_slot" in base_reasons
    assert "missing_local_run_steps" in base_reasons
    assert "missing_path" in base_reasons
    assert "unknown_slot" in base_reasons
    assert "missing_approach_tradeoff" in base_reasons
    assert "project_category_not_allowed" in base_reasons
    assert "overclaim_term" in base_reasons


def test_portfolio_story_boundary_required():
    data = _load("portfolio_ok.json")
    broken = {**data, "project_story": {**data["project_story"], "unverified": ""}}
    res = launch_review.check_portfolio(broken, _contract())
    assert res["status"] == "fail"
    assert any(f["reason"] == "missing_unverified" for f in res["failed"])


# ---- summary ----


def test_summary_and_combine_status():
    paths = {
        "readiness": FIX / "readiness_ok.json",
        "retro": FIX / "retro_ok.json",
        "evidence": FIX / "evidence_ok.json",
        "portfolio": FIX / "portfolio_ok.json",
    }
    res = launch_review.run_summary(paths)
    assert res["status"] == "ok"
    assert res["stages"] == {"readiness": "ok", "retro": "ok", "evidence": "ok", "portfolio": "ok"}
    assert launch_review.combine_status(["ok", "ok_with_skip", "ok", "ok"]) == "ok_with_skip"
    assert launch_review.combine_status(["ok", "fail", "ok_with_skip", "ok"]) == "fail"
    assert launch_review.combine_status(["ok", "ok"]) == "ok"


# ---- CLI ----


def test_cli_exit_codes():
    ok = run_cli("readiness", "--fixture", str(FIX / "readiness_ok.json"))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "ok"
    bad = run_cli("readiness", "--fixture", str(FIX / "readiness_bad.json"))
    assert bad.returncode == 1
    assert json.loads(bad.stdout)["status"] == "fail"
    err = run_cli("readiness")
    assert err.returncode == 2 and "error:" in err.stderr
    missing = run_cli("retro", "--fixture", str(FIX / "no_such_file.json"))
    assert missing.returncode == 2 and "error:" in missing.stderr
    summary_ok = run_cli(
        "summary",
        "--readiness",
        str(FIX / "readiness_ok.json"),
        "--retro",
        str(FIX / "retro_ok.json"),
        "--evidence",
        str(FIX / "evidence_ok.json"),
        "--portfolio",
        str(FIX / "portfolio_ok.json"),
    )
    assert summary_ok.returncode == 0, summary_ok.stderr
    assert json.loads(summary_ok.stdout)["stage"] == "summary"
    summary_bad = run_cli(
        "summary",
        "--readiness",
        str(FIX / "readiness_bad.json"),
        "--retro",
        str(FIX / "retro_ok.json"),
        "--evidence",
        str(FIX / "evidence_ok.json"),
        "--portfolio",
        str(FIX / "portfolio_ok.json"),
    )
    assert summary_bad.returncode == 1
    summary_missing = run_cli("summary", "--readiness", str(FIX / "readiness_ok.json"))
    assert summary_missing.returncode == 2 and "error:" in summary_missing.stderr


def test_fixture_without_notice_rejected(tmp_path):
    data = _load("readiness_ok.json")
    data.pop("_notice")
    p = tmp_path / "no_notice.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    res = run_cli("readiness", "--fixture", str(p))
    assert res.returncode == 2 and "error:" in res.stderr


def test_check_cli():
    res = run_cli("check")
    assert res.returncode == 0, res.stderr
    assert "check: ok" in res.stdout


def test_out_copy_not_polluting_fixtures(tmp_path):
    src = FIX / "readiness_ok.json"
    before = src.read_text(encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    copy = out / "readiness_ok_copy.json"
    copy.write_text(before, encoding="utf-8")
    cfg = _load("readiness_ok.json")
    cfg["items"][0]["evidence"] = ""
    copy.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    res = run_cli("readiness", "--fixture", str(copy))
    assert res.returncode == 1
    assert src.read_text(encoding="utf-8") == before


def test_figures_generation(tmp_path):
    import make_figures

    paths = make_figures.main(str(tmp_path / "figs"))
    assert len(paths) == 4
    for p in paths:
        assert p.exists() and p.stat().st_size > 500
        assert "<svg" in p.read_text(encoding="utf-8")
