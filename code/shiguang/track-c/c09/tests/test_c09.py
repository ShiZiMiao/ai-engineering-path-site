"""C9 软件测试：验证命令行工具行为（不是模型评测，不是业务读数）。

夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
所有参数显式传入；CLI 退出码：ok→0，fail→1，错误→2（stderr 打 error:）。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import cpt  # noqa: E402
import longctx  # noqa: E402
import mixture  # noqa: E402
import practice  # noqa: E402

FIX = ROOT / "fixtures"


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "main.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


# ---- mix ----


def test_mix_ok():
    res = run_cli(
        "mix",
        "--spec",
        str(FIX / "mix_ok.json"),
        "--tokens",
        "1000000",
        "--temperature",
        "0.5",
        "--max-epochs",
        "1.0",
        "--seed",
        "7",
    )
    assert res.returncode == 0, res.stderr
    data = json.loads(res.stdout)
    assert data["status"] == "ok"
    assert abs(sum(d["expected_tokens"] for d in data["domains"]) - 1_000_000) < 1.0
    assert abs(sum(d["temperature_weight"] for d in data["domains"]) - 1.0) < 1e-4
    assert all(d["effective_epochs"] > 0 for d in data["domains"])
    assert abs(sum(s["tokens"] for s in data["stages"]) - 1_000_000) < 1.0
    assert data["assumptions"] and data["unverified"]


def test_mix_bad_fails():
    res = run_cli(
        "mix",
        "--spec",
        str(FIX / "mix_bad.json"),
        "--tokens",
        "1000000",
        "--temperature",
        "0.5",
        "--max-epochs",
        "1.0",
        "--seed",
        "7",
    )
    assert res.returncode == 1
    data = json.loads(res.stdout)
    assert data["status"] == "fail"
    assert "weights_not_normalized" in data["failed"]
    assert "stage_shares_not_normalized" in data["failed"]
    assert any(f.startswith("oversampling:") for f in data["failed"])


def test_mix_stage_alignment_failures(tmp_path: Path):
    """阶段份额修到 1 后触发 stage_weights_align_domains；domains 与阶段汇总不一致也判 fail。"""
    bad = json.loads((FIX / "mix_bad.json").read_text(encoding="utf-8"))
    bad["stages"][1]["share"] = 0.3
    fixed_shares = tmp_path / "bad_shares_fixed.json"
    fixed_shares.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    res = run_cli(
        "mix",
        "--spec",
        str(fixed_shares),
        "--tokens",
        "1000000",
        "--temperature",
        "0.5",
        "--max-epochs",
        "1.0",
        "--seed",
        "7",
    )
    assert res.returncode == 1
    data = json.loads(res.stdout)
    assert "stage_weights_align_domains" in data["failed"]
    assert "stage_shares_not_normalized" not in data["failed"]

    misaligned = json.loads((FIX / "mix_ok.json").read_text(encoding="utf-8"))
    misaligned["domains"] = [
        {"name": "general", "weight": 0.4, "unique_tokens": 600000},
        {"name": "domain_a", "weight": 0.3, "unique_tokens": 400000},
        {"name": "domain_b", "weight": 0.2, "unique_tokens": 300000},
        {"name": "domain_c", "weight": 0.1, "unique_tokens": 250000},
    ]
    mis_path = tmp_path / "misaligned.json"
    mis_path.write_text(json.dumps(misaligned, ensure_ascii=False), encoding="utf-8")
    res2 = run_cli(
        "mix",
        "--spec",
        str(mis_path),
        "--tokens",
        "1000000",
        "--temperature",
        "0.5",
        "--max-epochs",
        "1.0",
        "--seed",
        "7",
    )
    assert res2.returncode == 1
    data2 = json.loads(res2.stdout)
    assert "stage_weights_align_domains" in data2["failed"]


def test_mix_missing_param_exit_2():
    res = run_cli("mix", "--spec", str(FIX / "mix_ok.json"), "--tokens", "1000000")
    assert res.returncode == 2
    assert "error:" in res.stderr


def test_temperature_weights_monotonic():
    sharp = mixture.temperature_weights({"a": 0.9, "b": 0.1}, 2.0)
    flat = mixture.temperature_weights({"a": 0.9, "b": 0.1}, 0.5)
    assert sharp["a"] > sharp["b"]
    assert flat["b"] > 0.1
    assert abs(sum(flat.values()) - 1.0) < 1e-9


# ---- cpt ----


def _run_cpt(name: str) -> dict:
    cfg = json.loads((FIX / name).read_text(encoding="utf-8"))
    return cpt.run(FIX / "domains.jsonl", cfg)


def test_cpt_labels_reproducible_and_forgetting():
    a = _run_cpt("cpt_config.json")
    b = _run_cpt("cpt_config.json")
    assert a == b
    assert a["model_kind"] == "toy_counting_model"
    assert a["not_transformer"] is True
    assert a["probe_degraded"] is True
    assert a["target_improved"] is True
    assert a["forgetting_delta"] > 0
    assert a["before"] and a["after"]


def test_cpt_replay_reduces_forgetting():
    no_replay = _run_cpt("cpt_config.json")
    replay = _run_cpt("cpt_config_replay.json")
    assert replay["forgetting_delta"] < no_replay["forgetting_delta"]


def test_cpt_cli_and_bad_config():
    ok = run_cli("cpt", "--config", str(FIX / "cpt_config.json"), "--corpus", str(FIX / "domains.jsonl"))
    assert ok.returncode == 0, ok.stderr
    payload = json.loads(ok.stdout)
    assert payload["model_kind"] == "toy_counting_model"
    bad = run_cli("cpt", "--config", str(FIX / "cpt_config_bad.json"), "--corpus", str(FIX / "domains.jsonl"))
    assert bad.returncode == 2
    assert "error:" in bad.stderr


def test_cpt_overlap_corpus_exit_2():
    res = run_cli(
        "cpt",
        "--config",
        str(FIX / "cpt_config.json"),
        "--corpus",
        str(FIX / "domains_overlap.jsonl"),
    )
    assert res.returncode == 2
    assert "error:" in res.stderr
    assert "重叠" in res.stderr


# ---- longctx ----


def test_longctx_ok_estimated_and_monotonic():
    cfg = json.loads((FIX / "longctx_ok.json").read_text(encoding="utf-8"))
    res = longctx.run(cfg)
    assert res["status"] == "ok", res["failed"]
    assert res["estimated"] is True
    assert res["attention_pairs"]["target_len"] > res["attention_pairs"]["train_len"]
    assert res["attention_pairs"]["ratio"] > 1
    assert res["selected"]["method"] == "rope_scaling"
    assert res["est_kv_memory_gb"] > 0
    assert res["assumptions"] and res["unverified"]


def test_longctx_bad_fails():
    cfg = json.loads((FIX / "longctx_bad.json").read_text(encoding="utf-8"))
    res = longctx.run(cfg)
    assert res["status"] == "fail"
    assert "target_not_longer_than_train" in res["failed"]
    assert "buckets_not_conserved" in res["failed"]
    assert "long_share_exceeds_max" in res["failed"]


def test_longctx_cli_exit_codes():
    ok = run_cli("longctx", "--config", str(FIX / "longctx_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("longctx", "--config", str(FIX / "longctx_bad.json"))
    assert bad.returncode == 1
    missing = run_cli("longctx")
    assert missing.returncode == 2
    assert "error:" in missing.stderr


# ---- check & practice ----


def test_cli_check():
    res = run_cli("check")
    assert res.returncode == 0, res.stdout + res.stderr


def test_practice_temperature_weights():
    res = _skip_if_not_implemented(lambda: practice.temperature_weights({"a": 0.9, "b": 0.1}, 0.5))
    assert abs(sum(res.values()) - 1.0) < 1e-9 and res["b"] > 0.1


def test_practice_effective_epochs():
    res = _skip_if_not_implemented(lambda: practice.effective_epochs(250000, 100000))
    assert abs(res - 2.5) < 1e-9


def test_practice_scale_params():
    res = _skip_if_not_implemented(lambda: practice.scale_params(4096, 32768, 10000.0, 64))
    assert abs(res["pi_scale"] - 0.125) < 1e-9
    assert abs(res["linear_factor"] - 8.0) < 1e-9
    assert res["ntk_theta"] > 80000


def test_practice_attention_pairs():
    res = _skip_if_not_implemented(lambda: practice.attention_pairs(32, 32, 4096))
    assert res == 32 * 32 * 4096 * 4097 // 2
