from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pytest

import main as cli
from ledger import bytes_per_param, compute_ledger
from model_config import ConfigError, config_from_dict, load_config
from parallel_math import bubble_fraction, check_layout, global_batch
from plan_check import compare_candidates, evaluate_plan, load_fixture

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"
FIXTURES = ROOT / "fixtures"


def _cfg(name: str):
    return load_config(CONFIGS / name)


def test_bytes_per_param_bf16_adam() -> None:
    bp = bytes_per_param(_cfg("7b_bf16_adam.json"))
    assert bp == {
        "params": 2,
        "grads": 2,
        "master": 4,
        "momentum": 4,
        "variance": 4,
        "optimizer_total": 8,
        "total": 16,
    }


def test_bytes_per_param_fp32_adam_same_total() -> None:
    bp = bytes_per_param(_cfg("7b_fp32_adam.json"))
    assert bp["total"] == 16
    assert bp["master"] == 0


def test_bytes_per_param_sgd_modes() -> None:
    cfg = _cfg("7b_bf16_adam.json")
    mom = bytes_per_param(replace(cfg, optimizer="sgd_momentum"))
    plain = bytes_per_param(replace(cfg, optimizer="sgd"))
    assert mom["total"] == 12
    assert plain["total"] == 8


def test_7b_model_state_112gb() -> None:
    res = compute_ledger(_cfg("7b_bf16_adam.json"), zero_stage=0)
    assert res["model_state_gb"] == 112.0
    assert res["gib_hint"]["model_state_gib"] == pytest.approx(104.31, abs=0.05)


def test_zero_stages_8_gpus() -> None:
    cfg = _cfg("7b_bf16_adam.json")
    got = [compute_ledger(cfg, zero_stage=z, dp=8)["model_state_gb"] for z in (1, 2, 3)]
    assert got == [38.5, 26.25, 14.0]


def test_activation_scales_with_micro_batch() -> None:
    cfg = _cfg("7b_bf16_adam.json")
    a1 = compute_ledger(replace(cfg, micro_batch=1))["activation_gb"]
    a2 = compute_ledger(replace(cfg, micro_batch=2))["activation_gb"]
    assert a2 == pytest.approx(2 * a1, abs=1e-3)
    assert a1 == pytest.approx(1.0737, abs=1e-3)


def test_lora_ledger_keeps_full_base_and_adds_adapter() -> None:
    res = compute_ledger(_cfg("7b_lora.json"), zero_stage=0, dp=1)
    # 基座仍是完整 7B：7e9 x 2 B = 14.0 GB；旁路 1% 是额外参数：7e7 x 16 B = 1.12 GB
    assert res["base_weights_gb"] == pytest.approx(14.0)
    assert res["trainable_state_gb"] == pytest.approx(1.12)
    assert res["model_state_gb"] == pytest.approx(15.12)
    assert res["total_gb"] <= 24.0


def test_lora_requires_ratio() -> None:
    raw = {
        "name": "bad_lora",
        "total_params": 7e9,
        "layers": 32,
        "hidden": 4096,
        "intermediate": 11008,
        "heads": 32,
        "precision": "bf16",
        "optimizer": "adam",
        "micro_batch": 1,
        "seq_len": 2048,
        "activation_factor": 2.0,
        "headroom_ratio": 0.1,
        "trainable": "lora",
        "trainable_ratio": 1.0,
    }
    with pytest.raises(ConfigError):
        config_from_dict(raw)


def test_missing_field_raises() -> None:
    with pytest.raises(ConfigError):
        config_from_dict({"name": "x"})


def test_parallel_layout_and_bubble() -> None:
    ok = check_layout(dp=4, tp=1, pp=2, world_size=8, layers=32, heads=32, intermediate=11008)
    assert (
        ok["world_size_ok"]
        and ok["pp_divisible"]
        and ok["tp_divisible"]
        and ok["tp_intermediate_divisible"]
    )
    bad = check_layout(dp=4, tp=1, pp=1, world_size=8, layers=32, heads=32, intermediate=11008)
    assert not bad["world_size_ok"]
    bad_pp = check_layout(dp=2, tp=1, pp=4, world_size=8, layers=30, heads=32, intermediate=11008)
    assert not bad_pp["pp_divisible"]
    bad_tp = check_layout(dp=2, tp=4, pp=1, world_size=8, layers=32, heads=30, intermediate=11008)
    assert not bad_tp["tp_divisible"]
    bad_inter = check_layout(dp=2, tp=2, pp=2, world_size=8, layers=32, heads=32, intermediate=101)
    assert bad_inter["tp_divisible"] and not bad_inter["tp_intermediate_divisible"]

    assert global_batch(2, 4, 8) == 64
    assert bubble_fraction(1, 4) == 0.0
    assert bubble_fraction(4, 4) == pytest.approx(3 / 7)
    assert bubble_fraction(4, 32) < bubble_fraction(4, 8)


def test_plan_ok_fixture() -> None:
    res = evaluate_plan(load_fixture(FIXTURES / "plan_ok.json"))
    assert res["status"] == "ok", res["failed"]
    assert res["failed"] == []
    assert res["unverified"]


def test_plan_defects_fixture() -> None:
    res = evaluate_plan(load_fixture(FIXTURES / "plan_defects.json"))
    assert res["status"] == "fail"
    failed = set(res["failed"])
    assert "c_oversize:capacity" in failed
    assert "c_bad_product:world_size_product" in failed
    assert "c_bad_pp:pp_divisible" in failed
    assert "c_bad_tp:tp_divisible" in failed
    assert "c_zero_shard:zero_shard_dim" in failed
    assert "c_missing:missing_field" in failed
    assert "c_bad_zero:zero_stage_valid" in failed
    assert "c_unknown_role:role_valid" in failed
    assert "c_unknown_strategy:strategy_valid" in failed
    assert not any(f.startswith("good_zero3:") for f in failed)
    # 每个缺陷候选只触发一条目标检查，便于“补回变绿”
    by_candidate: dict[str, list[str]] = {}
    for fid in failed:
        cand = fid.split(":", 1)[0]
        by_candidate.setdefault(cand, []).append(fid)
    for cand, ids in by_candidate.items():
        assert len(ids) == 1, (cand, ids)


def test_plan_defects_tp_intermediate_fixture() -> None:
    res = evaluate_plan(load_fixture(FIXTURES / "plan_defects_tp_intermediate.json"))
    assert res["status"] == "fail"
    assert res["failed"] == ["c_bad_tp_intermediate:tp_intermediate_divisible"]


def test_compare_candidates() -> None:
    cfg = _cfg("7b_bf16_adam.json")
    rows = compare_candidates(cfg, 8, 24.0)
    by_name = {r["name"]: r for r in rows}
    assert by_name["dp_zero0"]["fits"] is False
    assert by_name["dp_zero2"]["fits"] is False
    assert by_name["dp_zero3"]["fits"] is True
    assert by_name["tp8"]["model_state_gb"] == pytest.approx(14.0)


def test_cli_exit_codes(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["check"]) == 0
    assert cli.main(["plan", "--fixture", str(FIXTURES / "plan_ok.json")]) == 0
    assert cli.main(["plan", "--fixture", str(FIXTURES / "plan_defects.json")]) == 1
    assert cli.main(["ledger", "--config", str(CONFIGS / "does_not_exist.json")]) == 2
    assert cli.main(["parallel", "--gpus", "8", "--dp", "4"]) == 1
    assert cli.main(["parallel", "--gpus", "8", "--dp", "4", "--pp", "2", "--layers", "32"]) == 0
    out = capsys.readouterr().out
    assert '"status": "ok"' in out
    assert (
        cli.main(
            [
                "parallel",
                "--gpus",
                "8",
                "--dp",
                "2",
                "--tp",
                "2",
                "--pp",
                "2",
                "--intermediate",
                "101",
            ]
        )
        == 1
    )


def test_cli_ledger_json(capsys: pytest.CaptureFixture[str]) -> None:
    cfg_path = str(CONFIGS / "7b_bf16_adam.json")
    assert cli.main(["ledger", "--config", cfg_path]) == 0
    out = capsys.readouterr().out
    assert '"model_state_gb": 112.0' in out
    assert '"excluded"' in out
    assert cli.main(["ledger", "--config", cfg_path, "--zero", "3"]) == 2
    assert cli.main(["ledger", "--config", cfg_path, "--zero", "3", "--gpus", "8"]) == 0


def test_compare_cli(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["compare", "--config", str(CONFIGS / "7b_bf16_adam.json")]) == 0
    out = capsys.readouterr().out
    assert "dp_zero3" in out and "False" in out
