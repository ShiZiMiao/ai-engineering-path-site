"""C16 软件测试：验证命令行工具行为（不是模型评测、不是面试结果、不是招聘结论）。

夹具是测试夹具/构造示例，不是数据集、不是题库、不是公司面经；不用于业务读数。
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

import interview_c  # noqa: E402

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


# ---- concepts ----


def test_concepts_ok_and_deterministic():
    data = _load("concepts_ok.json")
    res = interview_c.check_concepts(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == interview_c.check_concepts(data, _contract())
    assert res["not_real_interview"] is True and res["assumptions"] and res["unverified"]
    assert res["passed"] == len(data["concepts"])
    assert res["skipped"] == [] and res["failed"] == []


def test_concepts_unverified_skip():
    data = _load("concepts_ok.json")
    concept = {
        **data["concepts"][0],
        "question_id": "TQ9001",
        "status": "unverified",
        "unverified_note": "构造示例：真机显存峰值未测",
    }
    res = interview_c.check_concepts({**data, "concepts": [*data["concepts"], concept]}, _contract())
    assert res["status"] == "ok_with_skip"
    assert res["skipped"] == [{"id": "TQ9001", "reason": "构造示例：真机显存峰值未测"}]
    assert res["failed"] == []


def test_concepts_bad_rules():
    bad = interview_c.check_concepts(_load("concepts_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
    for expected in (
        "invalid_topic",
        "missing_one_line_conclusion",
        "missing_mechanism_example",
        "missing_source_ref",
        "overclaim_marker",
        "unverified_without_note",
        "invalid_status",
        "prefix_not_TQ",
    ):
        assert expected in reasons, expected


# ---- scenarios ----


def test_scenarios_ok_and_bad():
    data = _load("scenarios_ok.json")
    res = interview_c.check_scenarios(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res == interview_c.check_scenarios(data, _contract())
    unv = {
        **data["scenarios"][0],
        "scenario_id": "SC9001",
        "status": "unverified",
        "unverified_note": "构造示例：多 seed 复跑未做",
    }
    res2 = interview_c.check_scenarios({**data, "scenarios": [*data["scenarios"], unv]}, _contract())
    assert res2["status"] == "ok_with_skip"
    assert res2["skipped"] == [{"id": "SC9001", "reason": "构造示例：多 seed 复跑未做"}]
    bad = interview_c.check_scenarios(_load("scenarios_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
    for expected in (
        "invalid_scenario_type",
        "missing_goal",
        "missing_constraints",
        "missing_metric_definition",
        "missing_baseline",
        "missing_guardrail",
        "missing_boundary",
        "overclaim_marker",
        "unverified_without_note",
        "invalid_status",
    ):
        assert expected in reasons, expected


# ---- expression ----


def test_expression_ok_bad():
    data = _load("expression_ok.json")
    res = interview_c.check_expression(data, _contract())
    assert res["status"] == "ok", res["failed"]
    assert res["failed"] == [] and res["skipped"] == []
    unv = {
        **data["answers"][0],
        "answer_id": "AN9001",
        "status": "unverified",
        "unverified_note": "构造示例：真实评测未做",
    }
    res2 = interview_c.check_expression({**data, "answers": [*data["answers"], unv]}, _contract())
    assert res2["status"] == "ok_with_skip"
    assert res2["skipped"] == [{"id": "AN9001", "reason": "构造示例：真实评测未做"}]
    bad = interview_c.check_expression(_load("expression_bad.json"), _contract())
    assert bad["status"] == "fail"
    reasons = {f["reason"].split(":")[0] for f in bad["failed"]}
    for expected in (
        "missing_ref",
        "too_few_steps",
        "unknown_step",
        "missing_required_step",
        "redline_marker",
        "overclaim_marker",
        "missing_conclusion",
        "missing_limitation",
        "unverified_without_note",
        "invalid_status",
    ):
        assert expected in reasons, expected


# ---- summary ----


def test_summary_and_combine_status():
    paths = {
        "concepts": FIX / "concepts_ok.json",
        "scenarios": FIX / "scenarios_ok.json",
        "expression": FIX / "expression_ok.json",
    }
    res = interview_c.run_summary(paths)
    assert res["status"] == "ok"
    assert res["stages"] == {"concepts": "ok", "scenarios": "ok", "expression": "ok"}
    assert res["not_real_interview"] is True
    assert interview_c.combine_status(["ok", "ok_with_skip", "ok"]) == "ok_with_skip"
    assert interview_c.combine_status(["ok", "fail", "ok_with_skip"]) == "fail"
    assert interview_c.combine_status(["ok", "ok"]) == "ok"


# ---- CLI ----


def test_cli_exit_codes():
    ok = run_cli("concepts", "--fixture", str(FIX / "concepts_ok.json"))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "ok"
    bad = run_cli("concepts", "--fixture", str(FIX / "concepts_bad.json"))
    assert bad.returncode == 1
    assert json.loads(bad.stdout)["status"] == "fail"
    expr_ok = run_cli("expression", "--fixture", str(FIX / "expression_ok.json"))
    assert expr_ok.returncode == 0
    assert json.loads(expr_ok.stdout)["status"] == "ok"
    err = run_cli("concepts")
    assert err.returncode == 2 and "error:" in err.stderr
    missing = run_cli("scenarios", "--fixture", str(FIX / "no_such_file.json"))
    assert missing.returncode == 2 and "error:" in missing.stderr
    summary_ok = run_cli(
        "summary",
        "--concepts",
        str(FIX / "concepts_ok.json"),
        "--scenarios",
        str(FIX / "scenarios_ok.json"),
        "--expression",
        str(FIX / "expression_ok.json"),
    )
    assert summary_ok.returncode == 0, summary_ok.stderr
    assert json.loads(summary_ok.stdout)["stage"] == "summary"
    summary_bad = run_cli(
        "summary",
        "--concepts",
        str(FIX / "concepts_bad.json"),
        "--scenarios",
        str(FIX / "scenarios_ok.json"),
        "--expression",
        str(FIX / "expression_ok.json"),
    )
    assert summary_bad.returncode == 1
    summary_missing = run_cli("summary", "--concepts", str(FIX / "concepts_ok.json"))
    assert summary_missing.returncode == 2 and "error:" in summary_missing.stderr


def test_fixture_without_notice_rejected(tmp_path):
    data = _load("concepts_ok.json")
    data.pop("_notice")
    p = tmp_path / "no_notice.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    res = run_cli("concepts", "--fixture", str(p))
    assert res.returncode == 2 and "error:" in res.stderr


def test_check_cli():
    res = run_cli("check")
    assert res.returncode == 0, res.stderr
    assert "check: ok（5 组断言通过）" in res.stdout


def test_out_copy_not_polluting_fixtures(tmp_path):
    src = FIX / "concepts_ok.json"
    before = src.read_text(encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    copy = out / "concepts_ok_copy.json"
    copy.write_text(before, encoding="utf-8")
    cfg = _load("concepts_ok.json")
    cfg["concepts"][0]["one_line_conclusion"] = ""
    copy.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    res = run_cli("concepts", "--fixture", str(copy))
    assert res.returncode == 1
    assert src.read_text(encoding="utf-8") == before


def test_figures_generation(tmp_path):
    import make_figures

    paths = make_figures.main(str(tmp_path / "figs"))
    assert len(paths) == 4
    for p in paths:
        assert p.exists() and p.stat().st_size > 500
        assert "<svg" in p.read_text(encoding="utf-8")
