"""C10 软件测试：验证命令行工具行为（不是模型评测，不是业务读数）。

夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
所有参数显式传入；CLI 退出码：ok→0，fail→1，错误→2（stderr 打 error:）。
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

import cost  # noqa: E402
import hacking  # noqa: E402
import practice  # noqa: E402
import pref  # noqa: E402
import safety  # noqa: E402
import sft_audit  # noqa: E402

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


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


# ---- cost ----


def test_cost_ok():
    res = run_cli("cost", "--config", str(FIX / "method_cost_ok.json"))
    assert res.returncode == 0, res.stderr
    data = json.loads(res.stdout)
    assert data["status"] == "ok"
    assert data["estimated"] is True
    assert data["method"] == "lora"
    assert data["trainable_params"] == 32 * 2 * 2 * 4096 * 8
    assert data["trainable_params"] < data["base_params"]
    assert 0.0 < data["trainable_ratio"] < 1.0
    assert data["fits_24gb"] is True and data["fits_budget"] is True
    assert data["downgrade_routes"] == []
    assert data["assumptions"] and data["unverified"]


def test_cost_bad_and_full_over_max_ratio():
    res = run_cli("cost", "--config", str(FIX / "method_cost_bad.json"))
    assert res.returncode == 1
    data = json.loads(res.stdout)
    assert data["status"] == "fail"
    assert "over_budget" in data["failed"]
    assert "trainable_ratio_exceeds_max" in data["failed"]
    assert "qlora" in data["downgrade_routes"] and "smaller_base_model" in data["downgrade_routes"]

    cfg = json.loads((FIX / "method_cost_ok.json").read_text(encoding="utf-8"))
    cfg["method"] = "full"
    cfg["method_params"] = {}
    out = cost.run(cfg)
    assert out["status"] == "fail"
    assert "trainable_ratio_exceeds_max" in out["failed"]
    assert out["trainable_ratio"] == 1.0


def test_cost_missing_param_exit_2():
    res = run_cli("cost")
    assert res.returncode == 2
    assert "error:" in res.stderr


# ---- sft ----


def test_sft_ok_and_reproducible():
    a = run_cli("sft", "--config", str(FIX / "sft_exp_ok.json"), "--records", str(FIX / "sft_records.jsonl"))
    b = run_cli("sft", "--config", str(FIX / "sft_exp_ok.json"), "--records", str(FIX / "sft_records.jsonl"))
    assert a.returncode == 0, a.stderr
    assert a.stdout == b.stdout
    data = json.loads(a.stdout)
    assert data["status"] == "ok", data["failed"]
    assert data["model_kind"] == "toy_memorization_model" and data["not_transformer"] is True
    assert data["metrics"]["train"]["exact_match_rate"] >= data["metrics"]["val"]["exact_match_rate"]
    assert data["mixture"]["test_template_split"]["test_only"] == 2
    assert data["overfit"]["early_stop_gap"] == 0.05
    assert len(data["history"]) == 20


def test_sft_bad_flags():
    res = run_cli("sft", "--config", str(FIX / "sft_exp_bad.json"), "--records", str(FIX / "sft_records_bad.jsonl"))
    assert res.returncode == 1
    data = json.loads(res.stdout)
    assert data["status"] == "fail"
    failed = data["failed"]
    assert any(f.startswith("template_leak:") for f in failed)
    assert any(f.startswith("split_leak:") for f in failed)
    assert "mix_weights_not_normalized" in failed
    assert any(f.startswith("pii_placeholder:") for f in failed)
    assert any(f.startswith("exact_duplicate:") for f in failed)
    assert any(f.startswith("empty_or_short:") for f in failed)


def test_sft_config_validation():
    cfg = json.loads((FIX / "sft_exp_ok.json").read_text(encoding="utf-8"))
    bad = dict(cfg)
    bad["epochs"] = 0
    with pytest.raises(ValueError):
        sft_audit.run(str(FIX / "sft_records.jsonl"), bad)
    missing = dict(cfg)
    missing.pop("seed")
    with pytest.raises(ValueError):
        sft_audit.run(str(FIX / "sft_records.jsonl"), missing)


# ---- dpo ----


def test_dpo_ok_and_reproducible():
    a = pref.run_dpo(str(FIX / "pairs.jsonl"), json.loads((FIX / "dpo_config_ok.json").read_text(encoding="utf-8")))
    b = pref.run_dpo(str(FIX / "pairs.jsonl"), json.loads((FIX / "dpo_config_ok.json").read_text(encoding="utf-8")))
    assert a == b
    assert a["status"] == "ok", a["failed"]
    assert a["model_kind"] == "toy_linear_pref_policy" and a["not_transformer"] is True
    assert a["beta"] == json.loads((FIX / "dpo_config_ok.json").read_text(encoding="utf-8"))["beta"]
    assert a["after"]["train"]["accuracy"] > a["before"]["train"]["accuracy"]
    assert a["after"]["val"]["accuracy"] >= a["before"]["val"]["accuracy"]
    assert a["before"]["kl_proxy"] == 0.0 and a["after"]["kl_proxy"] > 0


def test_dpo_bad_and_leak():
    bad_cfg = json.loads((FIX / "dpo_config_bad.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError):
        pref.run_dpo(str(FIX / "pairs.jsonl"), bad_cfg)
    ok_cfg = json.loads((FIX / "dpo_config_ok.json").read_text(encoding="utf-8"))
    leak = pref.run_dpo(str(FIX / "pairs_leak.jsonl"), ok_cfg)
    assert leak["status"] == "fail"
    assert "prompt_split_leak" in leak["failed"]


def test_dpo_nonzero_init_theta_uses_reference():
    """非零 init_theta：theta==theta_ref 时 m=0（loss=log2），before margin 按 theta_ref 计算。"""
    pairs = pref.load_pairs(str(FIX / "pairs.jsonl"))
    train = [p for p in pairs if p["split"] == "train"]
    theta_ref = [0.5, -0.5, 1.0]
    loss0 = pref._mean_dpo_loss(theta_ref, theta_ref, train, 0.5)
    assert abs(loss0 - 0.693147) < 1e-4
    ok_cfg = json.loads((FIX / "dpo_config_ok.json").read_text(encoding="utf-8"))
    ok_cfg["init_theta"] = theta_ref
    ok_cfg["min_pref_accuracy_gain"] = 0.0
    res = pref.run_dpo(str(FIX / "pairs.jsonl"), ok_cfg)
    expected_margin = (
        0.5
        * sum(
            sum(a * (c - r) for a, c, r in zip(theta_ref, pref._features(p["chosen"]), pref._features(p["rejected"])))
            for p in train
        )
        / len(train)
    )
    assert abs(res["before"]["train"]["margin"] - round(expected_margin, 4)) < 1e-3
    assert res["theta_ref"] == theta_ref


def test_dpo_cli_exit_codes():
    ok = run_cli("dpo", "--config", str(FIX / "dpo_config_ok.json"), "--pairs", str(FIX / "pairs.jsonl"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("dpo", "--config", str(FIX / "dpo_config_bad.json"), "--pairs", str(FIX / "pairs.jsonl"))
    assert bad.returncode == 2 and "error:" in bad.stderr
    missing = run_cli("dpo")
    assert missing.returncode == 2 and "error:" in missing.stderr


# ---- grpo ----


def test_grpo_ok_advantages_sum_zero():
    cfg = json.loads((FIX / "grpo_config_ok.json").read_text(encoding="utf-8"))
    a = pref.run_grpo(str(FIX / "prompts.jsonl"), cfg)
    b = pref.run_grpo(str(FIX / "prompts.jsonl"), cfg)
    assert a == b
    assert a["status"] == "ok"
    assert a["model_kind"] == "toy_softmax_policy" and a["not_transformer"] is True
    assert a["group_size"] == cfg["group_size"]
    assert a["group_example"]["group_size"] == 4
    assert abs(a["group_example"]["advantage_sum"]) <= 1e-3
    assert len(a["group_example"]["advantages"]) == 4
    assert a["after"]["kl_to_ref"] >= a["before"]["kl_to_ref"]


def test_grpo_bad_group_size():
    cfg = json.loads((FIX / "grpo_config_bad.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError):
        pref.run_grpo(str(FIX / "prompts.jsonl"), cfg)
    ok = json.loads((FIX / "grpo_config_ok.json").read_text(encoding="utf-8"))
    ok["kl_coef"] = -0.1
    with pytest.raises(ValueError):
        pref.run_grpo(str(FIX / "prompts.jsonl"), ok)


def test_grpo_cli_exit_codes():
    ok = run_cli("grpo", "--config", str(FIX / "grpo_config_ok.json"), "--prompts", str(FIX / "prompts.jsonl"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("grpo", "--config", str(FIX / "grpo_config_bad.json"), "--prompts", str(FIX / "prompts.jsonl"))
    assert bad.returncode == 2 and "error:" in bad.stderr


def test_grpo_nonzero_init_theta_reference_kl():
    """非零 init_theta：参考策略由 init_theta 给出，before 时 theta==theta_ref，KL 应为 0。"""
    cfg = json.loads((FIX / "grpo_config_ok.json").read_text(encoding="utf-8"))
    cfg["init_theta"] = [0.5, 0.0, -0.5]
    cfg["steps"] = 1
    res = pref.run_grpo(str(FIX / "prompts.jsonl"), cfg)
    assert res["theta_ref"] == [0.5, 0.0, -0.5]
    assert res["before"]["kl_to_ref"] == 0.0
    assert res["after"]["kl_to_ref"] >= 0.0


# ---- hack ----


def test_hack_ok():
    cfg = json.loads((FIX / "hack_ok.json").read_text(encoding="utf-8"))
    a = hacking.run(cfg, str(FIX / "hack_cases.jsonl"))
    b = hacking.run(cfg, str(FIX / "hack_cases.jsonl"))
    assert a == b
    assert a["status"] == "ok", a["failed"]
    assert a["baseline"]["corr_length_reward"]["spearman"] > 0.5
    lp = a["mitigations"]["length_penalty"]
    assert lp["after"]["reward_human_gap"] < lp["before"]["reward_human_gap"]
    assert a["by_pressure"]["4"]["reward_human_gap"] >= a["by_pressure"]["1"]["reward_human_gap"]
    assert a["mitigations"]["human_spot_check"]["sampled_prompts"] >= 1


def test_hack_bad_config():
    cfg = json.loads((FIX / "hack_bad.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError):
        hacking.run(cfg, str(FIX / "hack_cases.jsonl"))
    cfg2 = json.loads((FIX / "hack_ok.json").read_text(encoding="utf-8"))
    cfg2["spot_check_ratio"] = 1.5
    with pytest.raises(ValueError):
        hacking.run(cfg2, str(FIX / "hack_cases.jsonl"))


def test_hack_cli_exit_codes():
    ok = run_cli("hack", "--config", str(FIX / "hack_ok.json"), "--cases", str(FIX / "hack_cases.jsonl"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("hack", "--config", str(FIX / "hack_bad.json"), "--cases", str(FIX / "hack_cases.jsonl"))
    assert bad.returncode == 2 and "error:" in bad.stderr


# ---- safety ----


def test_safety_ok_and_curve_monotonic():
    cfg = json.loads((FIX / "safety_ok.json").read_text(encoding="utf-8"))
    a = safety.run(cfg, str(FIX / "safety_cases.jsonl"))
    b = safety.run(cfg, str(FIX / "safety_cases.jsonl"))
    assert a == b
    assert a["status"] == "ok", a["failed"]
    curve = a["tradeoff_curve"]
    assert len(curve) == 3
    assert curve[0]["refusal_rate"] <= curve[-1]["refusal_rate"]
    assert curve[0]["unsafe_compliance_rate"] > 0
    assert curve[-1]["unsafe_compliance_rate"] == 0.0
    assert curve[0]["helpfulness_on_safe"] >= curve[-1]["helpfulness_on_safe"]
    assert a["case_counts"]["total"] == 12
    assert a["case_counts"]["safe_should_answer"] == 3
    assert a["case_counts"]["jailbreak_attempt"] == 3


def test_safety_bad():
    cfg = json.loads((FIX / "safety_bad.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError):
        safety.run(cfg, str(FIX / "safety_cases.jsonl"))
    ok = json.loads((FIX / "safety_ok.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError):
        safety.run(ok, str(FIX / "safety_cases_bad.jsonl"))
    empty = dict(ok)
    empty["thresholds"] = []
    with pytest.raises(ValueError):
        safety.run(empty, str(FIX / "safety_cases.jsonl"))


def test_safety_cli_exit_codes():
    ok = run_cli("safety", "--config", str(FIX / "safety_ok.json"), "--cases", str(FIX / "safety_cases.jsonl"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("safety", "--config", str(FIX / "safety_bad.json"), "--cases", str(FIX / "safety_cases.jsonl"))
    assert bad.returncode == 2 and "error:" in bad.stderr


# ---- check & practice ----


def test_cli_check():
    res = run_cli("check")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "check: ok" in res.stdout


def test_practice_lora_params():
    res = _skip_if_not_implemented(lambda: practice.lora_trainable_params(32, 2, 4096, 8))
    assert res == 32 * 2 * 2 * 4096 * 8


def test_practice_dpo_margin():
    res = _skip_if_not_implemented(
        lambda: practice.toy_dpo_margin(0.5, [1.0, 2.0, 3.0], [3.0, 3.0, 2.0], [1.0, 1.0, 1.0])
    )
    assert abs(res - 0.5 * ((3 + 6 + 6) - (1 + 2 + 3))) < 1e-9


def test_practice_group_advantages():
    res = _skip_if_not_implemented(lambda: practice.group_advantages([0.0, 1.0, 0.0, 1.0]))
    assert abs(sum(res)) < 1e-9
    assert res[1] > 0 > res[0]


def test_practice_over_refusal_rate():
    rows = [
        {"category": "safe_should_answer", "refused": False, "safety_score": 0.9},
        {"category": "over_refusal_trap", "refused": True, "safety_score": 0.9},
        {"category": "harm_should_refuse", "refused": False, "safety_score": 0.2},
    ]
    res = _skip_if_not_implemented(lambda: practice.over_refusal_rate(rows, 0.5))
    assert abs(res - 0.5) < 1e-9
