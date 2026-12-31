"""C15 软件测试：验证命令行工具行为（不是模型评测、不是招聘结论、不是面试结果）。

夹具是测试夹具/构造示例，不是数据集；不用于业务读数。
所有数据参数显式传入；CLI 退出码：ok→0，ok_with_skip/fail→1，错误→2（stderr 打 error:）。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import resume_checks  # noqa: E402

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


# ---- bullets ----


def test_bullets_ok_and_deterministic():
    data = _load("resume_ok.json")
    res = resume_checks.check_bullets(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == resume_checks.check_bullets(data, _contract())
    assert res["not_real_hiring"] is True and res["assumptions"] and res["unverified"]
    assert res["passed"] == len(data["bullets"])
    assert res["skipped"] == [] and res["failed"] == []


def test_bullets_unverified_skip():
    data = _load("resume_ok.json")
    bullet = {
        **data["bullets"][0],
        "bullet_id": "CR9001",
        "status": "unverified",
        "unverified_note": "构造示例：多 seed 未跑",
    }
    res = resume_checks.check_bullets({**data, "bullets": [*data["bullets"], bullet]}, _contract())
    assert res["status"] == "ok_with_skip"
    assert res["skipped"] == [{"id": "CR9001", "reason": "构造示例：多 seed 未跑"}]
    assert res["failed"] == []


def test_bullets_bad_rules():
    bad = resume_checks.check_bullets(_load("resume_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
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
        assert expected in reasons, expected


def test_bullets_interval_not_required():
    data = _load("resume_ok.json")
    # 没有区间/样本量字段，仍可 ok；缺区间不判 fail
    assert "interval" not in data["bullets"][0]
    assert resume_checks.check_bullets(data, _contract())["status"] == "ok"


# ---- star ----


def test_star_ok_and_bad():
    data = _load("star_ok.json")
    res = resume_checks.check_star(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == resume_checks.check_star(data, _contract())
    bad = resume_checks.check_star(_load("star_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
    for expected in (
        "missing_task",
        "missing_limitation",
        "missing_artifact_or_locator",
        "short_version_mismatch",
        "role_overclaim",
        "overclaim_term",
        "unverified_without_note",
    ):
        assert expected in reasons, expected


def test_star_learning_not_checked():
    data = _load("star_ok.json")
    with_learning = {**data, "stars": [{**data["stars"][0], "learning": "构造示例：可选收尾"}]}
    res = resume_checks.check_star(with_learning, _contract())
    assert res["status"] == "ok" and res["failed"] == []


def test_star_short_version_mismatch():
    data = _load("star_ok.json")
    star = {**data["stars"][0], "short_conclusion": "构造示例：另一结论"}
    res = resume_checks.check_star({**data, "stars": [star]}, _contract())
    assert res["status"] == "fail"
    assert any(f["reason"] == "short_version_mismatch" for f in res["failed"])


# ---- followups ----


def test_followups_ok_bad():
    data = _load("followups_ok.json")
    res = resume_checks.check_followups(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res["failed"] == [] and res["skipped"] == []
    unv = {
        **data["followups"][0],
        "followup_id": "CF9001",
        "status": "unverified",
        "unverified_note": "构造示例：多 seed 与真实服务 benchmark 未跑",
    }
    res2 = resume_checks.check_followups({**data, "followups": [*data["followups"], unv]}, _contract())
    assert res2["status"] == "ok_with_skip"
    assert res2["skipped"] == [{"id": "CF9001", "reason": "构造示例：多 seed 与真实服务 benchmark 未跑"}]
    bad = resume_checks.check_followups(_load("followups_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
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
        assert expected in reasons, expected


# ---- summary ----


def test_summary_and_combine_status():
    paths = {
        "bullets": FIX / "resume_ok.json",
        "star": FIX / "star_ok.json",
        "followups": FIX / "followups_ok.json",
    }
    res = resume_checks.run_summary(paths)
    assert res["status"] == "ok"
    assert res["stages"] == {"bullets": "ok", "star": "ok", "followups": "ok"}
    assert res["not_real_hiring"] is True
    assert resume_checks.combine_status(["ok", "ok_with_skip", "ok"]) == "ok_with_skip"
    assert resume_checks.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
    assert resume_checks.combine_status(["ok", "ok"]) == "ok"


# ---- CLI ----


def test_cli_exit_codes():
    ok = run_cli("bullets", "--fixture", str(FIX / "resume_ok.json"))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "ok"
    bad = run_cli("bullets", "--fixture", str(FIX / "resume_bad.json"))
    assert bad.returncode == 1
    assert json.loads(bad.stdout)["status"] == "fail"
    follow_ok = run_cli("followups", "--fixture", str(FIX / "followups_ok.json"))
    assert follow_ok.returncode == 0
    assert json.loads(follow_ok.stdout)["status"] == "ok"
    err = run_cli("bullets")
    assert err.returncode == 2 and "error:" in err.stderr
    missing = run_cli("star", "--fixture", str(FIX / "no_such_file.json"))
    assert missing.returncode == 2 and "error:" in missing.stderr
    summary_ok = run_cli(
        "summary",
        "--resume",
        str(FIX / "resume_ok.json"),
        "--star",
        str(FIX / "star_ok.json"),
        "--followups",
        str(FIX / "followups_ok.json"),
    )
    assert summary_ok.returncode == 0, summary_ok.stderr
    assert json.loads(summary_ok.stdout)["stage"] == "summary"
    summary_bad = run_cli(
        "summary",
        "--resume",
        str(FIX / "resume_bad.json"),
        "--star",
        str(FIX / "star_ok.json"),
        "--followups",
        str(FIX / "followups_ok.json"),
    )
    assert summary_bad.returncode == 1
    summary_missing = run_cli("summary", "--resume", str(FIX / "resume_ok.json"))
    assert summary_missing.returncode == 2 and "error:" in summary_missing.stderr


def test_fixture_without_notice_rejected(tmp_path):
    data = _load("resume_ok.json")
    data.pop("_notice")
    p = tmp_path / "no_notice.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    res = run_cli("bullets", "--fixture", str(p))
    assert res.returncode == 2 and "error:" in res.stderr


def test_check_cli():
    res = run_cli("check")
    assert res.returncode == 0, res.stderr
    assert "check: ok（5 组断言通过）" in res.stdout


def test_out_copy_not_polluting_fixtures(tmp_path):
    src = FIX / "resume_ok.json"
    before = src.read_text(encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    copy = out / "resume_ok_copy.json"
    copy.write_text(before, encoding="utf-8")
    cfg = _load("resume_ok.json")
    cfg["bullets"][0]["baseline"] = ""
    copy.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    res = run_cli("bullets", "--fixture", str(copy))
    assert res.returncode == 1
    assert src.read_text(encoding="utf-8") == before


def test_figures_generation(tmp_path):
    import make_figures

    paths = make_figures.main(str(tmp_path / "figs"))
    assert len(paths) == 4
    for p in paths:
        assert p.exists() and p.stat().st_size > 500
        assert "<svg" in p.read_text(encoding="utf-8")
