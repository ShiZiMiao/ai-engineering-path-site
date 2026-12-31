"""A12 协议自检与夹具的软件测试/数据测试（构造示例，不是数据集）。

本文件只测 protocol_check.py 的字段核对与术语边界、夹具标注；不计算指标，
也不是模型能力评测。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"
COMPLETE = FIXTURES / "constructed_protocol_complete.json"
MISSING = FIXTURES / "constructed_protocol_missing.json"
PAIR_CHECKS = FIXTURES / "constructed_pair_checks.csv"

if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from protocol_check import check_protocol, load_protocol  # noqa: E402


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(BASE / "protocol_check.py"), *args],
        capture_output=True,
        text=True,
        cwd=str(BASE),
    )


def test_complete_protocol_passes():
    result = check_protocol(load_protocol(COMPLETE))
    assert result["status"] == "pass"
    assert result["missing_fields"] == []
    assert result["banned_terms"] == []


def test_missing_protocol_fails_with_fields():
    result = check_protocol(load_protocol(MISSING))
    assert result["status"] == "fail"
    missing = set(result["missing_fields"])
    for field in (
        "eval_set_version",
        "split",
        "seed",
        "guardrail_metrics",
        "interval",
        "cost_latency",
        "rerun_command",
    ):
        assert field in missing


def test_seed_zero_is_valid():
    protocol = load_protocol(COMPLETE)
    protocol["seed"] = 0
    assert check_protocol(protocol)["status"] == "pass"


def test_banned_term_is_flagged():
    protocol = load_protocol(COMPLETE)
    protocol["main_metric"] = "模型回归评测"
    result = check_protocol(protocol)
    assert result["status"] == "fail"
    assert "模型回归评测" in result["banned_terms"]


def test_legit_regression_task_passes():
    protocol = load_protocol(COMPLETE)
    protocol["not_applicable"].append("回归任务（regression task）是预测连续值，不是回归测试")
    result = check_protocol(protocol)
    assert result["status"] == "pass"
    assert "回归任务" not in result["banned_terms"]


def test_mixed_phrase_regression_task_eval_is_flagged():
    protocol = load_protocol(COMPLETE)
    protocol["main_metric"] = "回归任务评测"
    result = check_protocol(protocol)
    assert result["status"] == "fail"
    assert "回归任务评测" in result["banned_terms"]


def test_missing_interval_seed_fails():
    protocol = load_protocol(COMPLETE)
    protocol["interval"].pop("seed", None)
    result = check_protocol(protocol)
    assert "interval.seed" in result["missing_fields"]


def test_slice_sample_sizes_require_all():
    protocol = load_protocol(COMPLETE)
    protocol["slice_sample_sizes"] = {"slice_faq": 7}
    result = check_protocol(protocol)
    assert "slice_sample_sizes.all" in result["missing_fields"]


def test_cli_exit_codes():
    assert _run("--protocol", str(COMPLETE)).returncode == 0
    assert _run("--protocol", str(MISSING)).returncode == 1
    assert _run("--protocol", str(FIXTURES / "no_such_file.json")).returncode == 2


def test_not_a_gate_or_metric():
    text = (BASE / "protocol_check.py").read_text(encoding="utf-8")
    assert "不是模型能力门禁" in text
    assert "不计算任何指标" in text


def test_fixtures_declare_constructed_example():
    for path in (COMPLETE, MISSING):
        data = json.loads(path.read_text(encoding="utf-8"))
        assert "构造示例" in data["_note"]
        assert "不是数据集" in data["_note"]


def test_pair_checks_shape():
    lines = PAIR_CHECKS.read_text(encoding="utf-8").strip().splitlines()
    assert lines[0] == "row,sys_v1,sys_v2"
    assert len(lines) == 13  # 表头 + 12 行构造示例
