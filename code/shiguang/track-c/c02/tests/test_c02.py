"""C2 软件测试：smoke test、复现清单核对器、公共模块 gate 薄封装与练习断言。

夹具与构造数据只用于验证函数行为，不是数据集；不使用已登记 ID 前缀，不调用真实模型/API。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import contamination_check  # noqa: E402
import judge_bias  # noqa: E402
import practice  # noqa: E402
import repro_check  # noqa: E402
import smoke_and_regression as sr  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_smoke_config_passes_and_is_reproducible():
    config = json.loads((BASE / "fixtures" / "smoke_config.json").read_text(encoding="utf-8"))
    first = sr.run_smoke(config)
    second = sr.run_smoke(config)
    assert first["status"] == "pass"
    assert all(value == "pass" for value in first["checks"].values())
    assert first["state_sha256"] == second["state_sha256"]
    assert first["loss_decreased"] is True
    assert "smoke test" in first["note"]


def test_smoke_broken_config_fails_with_reasons():
    config = json.loads((BASE / "fixtures" / "smoke_config_broken.json").read_text(encoding="utf-8"))
    result = sr.run_smoke(config)
    assert result["status"] == "fail"
    assert result["checks"]["config"] == "fail"
    assert any("seed" in reason for reason in result["reasons"])
    assert any("steps" in reason for reason in result["reasons"])
    assert any("x2" in reason or "data_contract" in reason for reason in result["reasons"])


def test_smoke_cli_exit_codes(tmp_path):
    good = sr.main(
        ["smoke", "--config", str(BASE / "fixtures" / "smoke_config.json"), "--out", str(tmp_path / "s.json")]
    )
    assert good == 0
    bad = sr.main(["smoke", "--config", str(BASE / "fixtures" / "smoke_config_broken.json")])
    assert bad == 1
    missing = sr.main(["smoke", "--config", str(tmp_path / "no-such.json")])
    assert missing == 2


def test_repro_complete_passes():
    manifest = repro_check.load_manifest(BASE / "fixtures" / "constructed_repro_complete.json")
    result = repro_check.check_manifest(manifest)
    assert result["status"] == "pass"
    assert result["missing_fields"] == []
    assert result["warnings"] == []


def test_repro_missing_fails_with_expected_fields():
    manifest = repro_check.load_manifest(BASE / "fixtures" / "constructed_repro_missing.json")
    result = repro_check.check_manifest(manifest)
    assert result["status"] == "fail"
    missing = set(result["missing_fields"])
    assert {"model_card", "seed", "environment", "command"} <= missing
    assert "result_record.metric_summary" in missing
    assert any("reason" in item for item in missing)


def test_repro_banned_term_warned():
    manifest = repro_check.load_manifest(BASE / "fixtures" / "constructed_repro_complete.json")
    manifest["not_applicable"] = ["写了模型回归评测，应统一为模型能力回归评测"]
    result = repro_check.check_manifest(manifest)
    assert any("禁用术语" in warning for warning in result["warnings"])


def test_fixture_has_construct_note_and_no_registered_prefix():
    raw = json.loads((BASE / "fixtures" / "constructed_repro_complete.json").read_text(encoding="utf-8"))
    assert "构造示例" in raw["_note"]
    for prefix in ("EV000", "SP00", "KB00", "RQ00", "PV00", "PR00"):
        assert prefix not in json.dumps(raw, ensure_ascii=False)


def test_gate_pass_and_degraded_fail():
    report, code = sr.run_gate(
        sr._common_dir() / "fixtures" / "fixture_baseline.json",
        sr._common_dir() / "fixtures" / "fixture_candidate.json",
        sr._common_dir() / "fixtures" / "contract.json",
    )
    assert code == 0
    assert report["status"] == "pass"
    degraded, code_bad = sr.run_gate(
        sr._common_dir() / "fixtures" / "fixture_baseline.json",
        sr._common_dir() / "fixtures" / "fixture_candidate_degraded.json",
        sr._common_dir() / "fixtures" / "contract.json",
    )
    assert code_bad == 1
    assert degraded["status"] == "fail"
    assert any(item["metric"] == "f1" for item in degraded["degraded"])


def test_gate_cli_input_error(tmp_path):
    assert sr.main(["gate", "--baseline", str(tmp_path / "none.json")]) == 2


def test_judge_bias_demo_runs_both_modes():
    data = json.loads((BASE / "fixtures" / "constructed_judge_pairs.json").read_text(encoding="utf-8"))
    out = judge_bias.run_bias(data)
    assert out["status"] == "ok"
    assert out["n"] == 2
    assert out["position_bias_first_ab"] == 2
    assert out["position_bias_first_ba"] == 2
    assert out["length_bias_longer_ab"] == 2
    assert "构造桩" in out["note"]


def test_judge_bias_cli_input_error(tmp_path):
    assert judge_bias.main(["--input", str(tmp_path / "missing.json")]) == 2


def test_contamination_pass_fail_skip():
    eval_texts = json.loads((BASE / "fixtures" / "constructed_eval_texts.json").read_text(encoding="utf-8"))
    eval_texts = {k: v for k, v in eval_texts.items() if not k.startswith("_")}
    clean = json.loads((BASE / "fixtures" / "constructed_train_clean.json").read_text(encoding="utf-8"))
    overlap = json.loads((BASE / "fixtures" / "constructed_train_overlap.json").read_text(encoding="utf-8"))
    ok = contamination_check.check_contamination(eval_texts, clean)
    assert ok["status"] == "pass" and ok["hits"] == []
    bad = contamination_check.check_contamination(eval_texts, overlap)
    assert bad["status"] == "fail"
    assert [hit["eval_id"] for hit in bad["hits"]] == ["FXE01"]
    assert bad["hits"][0]["exact"] is True
    skipped = contamination_check.check_contamination(eval_texts, None)
    assert skipped["status"] == "skip"
    assert "跳过" in skipped["reason"] or "skip" in skipped["reason"].lower()
    with pytest.raises(ValueError):
        contamination_check.check_contamination(eval_texts, clean, threshold=1.5)


def test_contamination_cli_exit_codes():
    eval_path = str(BASE / "fixtures" / "constructed_eval_texts.json")
    clean = str(BASE / "fixtures" / "constructed_train_clean.json")
    overlap = str(BASE / "fixtures" / "constructed_train_overlap.json")
    assert contamination_check.main(["--eval", eval_path, "--train", clean]) == 0
    assert contamination_check.main(["--eval", eval_path, "--train", overlap]) == 1
    assert contamination_check.main(["--eval", eval_path]) == 0
    assert contamination_check.main(["--eval", eval_path, "--train", "missing.json"]) == 2


def test_practice_assertions() -> None:
    """四个 TODO 的输入输出约定；未实现时自动 skip，实现后按断言校验。"""

    def check_pick() -> None:
        result = practice.pick_checks("model_eval")
        assert set(result) == {"verifies", "where_to_fix"}
        with pytest.raises(ValueError):
            practice.pick_checks("unknown")

    def check_decision() -> None:
        assert practice.eta_supports_decision(0.05, 0.01, 0.09, False) == "ship"
        assert practice.eta_supports_decision(0.05, -0.01, 0.09, False) == "hold"
        assert practice.eta_supports_decision(0.05, 0.01, 0.09, True) == "rollback"
        with pytest.raises(ValueError):
            practice.eta_supports_decision(0.0, 0.9, 0.1, False)

    def check_polluted() -> None:
        base = "甲乙丙丁戊己庚辛壬癸子丑寅卯辰"
        got = practice.polluted_items({"X1": base, "X2": "完全无关的新文本内容"}, [base + "巳"], threshold=0.7)
        assert got == ["X1"]
        assert practice.polluted_items({}, []) == []
        with pytest.raises(ValueError):
            practice.polluted_items({}, [], threshold=1.5)

    def check_repro() -> None:
        missing = practice.repro_missing({})
        assert len(missing) == 8
        manifest = repro_check.load_manifest(BASE / "fixtures" / "constructed_repro_complete.json")
        assert practice.repro_missing(manifest) == []

    _skip_if_not_implemented(check_pick)
    _skip_if_not_implemented(check_decision)
    _skip_if_not_implemented(check_polluted)
    _skip_if_not_implemented(check_repro)
