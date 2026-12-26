"""b02 软件测试：报告核对器 + 构造夹具（构造示例/测试夹具，不是数据集）。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from report_check import check_report, load_report  # noqa: E402


def test_complete_fixture_passes():
    report = load_report(BASE / "fixtures" / "constructed_eval_report_complete.json")
    result = check_report(report)
    assert result["status"] == "pass"
    assert result["missing_fields"] == []


def test_missing_fixture_fails_with_expected_fields():
    report = load_report(BASE / "fixtures" / "constructed_eval_report_missing.json")
    result = check_report(report)
    assert result["status"] == "fail"
    missing = set(result["missing_fields"])
    assert {"eval_set_version", "split", "baseline", "not_applicable", "risks"} <= missing
    assert any("ci" in item for item in missing)
    assert any("latency_p95_ms" in item for item in missing)


def test_banned_term_fails():
    report = load_report(BASE / "fixtures" / "constructed_eval_report_complete.json")
    report["risks"] = ["写了模型回归评测，应改用模型能力回归评测"]
    result = check_report(report)
    assert result["status"] == "fail"
    assert result["banned_terms"] == ["模型回归评测"]
    assert result["missing_fields"] == []
    assert any("禁用术语" in w for w in result["warnings"])


def test_fixture_has_construct_note_and_no_registered_prefix():
    raw = json.loads((BASE / "fixtures" / "constructed_eval_report_complete.json").read_text(encoding="utf-8"))
    assert "构造示例" in raw["_note"]
    for prefix in ("EV000", "SP00", "KB00", "RQ00", "PV00", "PR00"):
        assert prefix not in json.dumps(raw, ensure_ascii=False)


def test_check_report_writes_no_fields():
    report = load_report(BASE / "fixtures" / "constructed_eval_report_complete.json")
    before = json.dumps(report, sort_keys=True, ensure_ascii=False)
    _ = check_report(report)
    after = json.dumps(report, sort_keys=True, ensure_ascii=False)
    assert before == after
