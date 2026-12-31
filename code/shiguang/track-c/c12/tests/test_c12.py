"""C12 软件测试：验证命令行工具行为（不是模型评测，不是引擎性能结论）。

夹具是测试夹具，不是数据集；不用于业务读数。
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

import engine_sim  # noqa: E402
import kv_pool  # noqa: E402
import metrics  # noqa: E402
import practice  # noqa: E402
import quant_err  # noqa: E402
import spec_decode  # noqa: E402
import tp_scale  # noqa: E402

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


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


# ---- kvpool ----


def test_kvpool_ok_and_formula():
    cfg = _load("kvpool_ok.json")
    res = kv_pool.run(cfg)
    assert res == kv_pool.run(cfg)
    assert res["status"] == "ok", res["failed"]
    assert res["estimated"] is True and res["model_kind"] == "toy_paged_kv_pool" and res["not_real_engine"] is True
    assert res["assumptions"] and res["unverified"]
    assert kv_pool.blocks_needed(128, 16) == 8
    assert kv_pool.blocks_needed(129, 16) == 9
    assert res["blocks_used"] == sum(r["blocks"] for r in res["requests"])
    assert res["max_concurrency_paged"] >= res["max_concurrency_contiguous"]


def test_kvpool_bad_and_invalid_args():
    bad = kv_pool.run(_load("kvpool_bad.json"))
    assert bad["status"] == "fail"
    assert any(f.startswith("invalid_request_length:") for f in bad["failed"])
    with pytest.raises(ValueError):
        kv_pool.blocks_needed(0, 16)
    with pytest.raises(ValueError):
        kv_pool.blocks_needed(10, 0)
    cfg = _load("kvpool_ok.json")
    cfg.pop("block_size")
    with pytest.raises(ValueError):
        kv_pool.run(cfg)


def test_kvpool_cli_exit_codes():
    ok = run_cli("kvpool", "--config", str(FIX / "kvpool_ok.json"))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "ok"
    bad = run_cli("kvpool", "--config", str(FIX / "kvpool_bad.json"))
    assert bad.returncode == 1
    err = run_cli("kvpool")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- engine ----


def test_engine_continuous_beats_static():
    base = _load("engine_ok.json")
    cont = engine_sim.run({**base, "mode": "continuous", "chunked_prefill": False, "prefix_cache": False})
    static = engine_sim.run({**base, "mode": "static", "chunked_prefill": False, "prefix_cache": False})
    assert cont["status"] == "ok" and static["status"] == "ok"
    assert cont == engine_sim.run({**base, "mode": "continuous", "chunked_prefill": False, "prefix_cache": False})
    assert (
        cont["estimated"] is True and cont["model_kind"] == "toy_engine_simulator" and cont["not_real_engine"] is True
    )
    assert cont["makespan_ms"] <= static["makespan_ms"] + 1e-6
    assert cont["ttft_ms"]["p95"] <= static["ttft_ms"]["p95"] + 1e-6
    assert cont["ttft_ms"]["p50"] <= cont["ttft_ms"]["p95"] <= cont["ttft_ms"]["p99"] + 1e-9


def test_engine_chunked_and_prefix_cache():
    base = _load("engine_ok.json")
    chunked = engine_sim.run({**base, "mode": "continuous", "chunked_prefill": True, "prefix_cache": False})
    cont = engine_sim.run({**base, "mode": "continuous", "chunked_prefill": False, "prefix_cache": False})
    cached = engine_sim.run({**base, "mode": "continuous", "chunked_prefill": False, "prefix_cache": True})
    assert chunked["status"] == "ok"
    assert any(r["prefill_steps"] > 1 for r in chunked["requests"])
    assert cached["prefix_cache_saved_prefill_tokens"] > 0
    assert cached["makespan_ms"] <= cont["makespan_ms"] + 1e-6
    assert any(r["prefill_cache_hit"] for r in cached["requests"])


def test_engine_bad_and_missing_key():
    bad = engine_sim.run(_load("engine_bad.json"))
    assert bad["status"] == "fail"
    assert any(f.startswith("duplicate_request_id:") for f in bad["failed"])
    assert any(f.startswith("prompt_exceeds_max_batch_tokens:") for f in bad["failed"])
    cfg = _load("engine_ok.json")
    cfg.pop("decode_step_ms")
    with pytest.raises(ValueError):
        engine_sim.run(cfg)
    with pytest.raises(ValueError):
        engine_sim.run({**_load("engine_ok.json"), "mode": "bad"})


def test_engine_cli_exit_codes():
    ok = run_cli("engine", "--config", str(FIX / "engine_ok.json"))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "ok"
    bad = run_cli("engine", "--config", str(FIX / "engine_bad.json"))
    assert bad.returncode == 1
    err = run_cli("engine")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- quant ----


def test_quant_ok_and_bits():
    qok = _load("quant_ok.json")
    q8 = quant_err.run(
        {**qok, "method": "rtn", "bits": 8, "scheme": "symmetric", "scope": "per_channel", "variants": []}
    )
    q4 = quant_err.run(
        {**qok, "method": "rtn", "bits": 4, "scheme": "symmetric", "scope": "per_channel", "variants": []}
    )
    assert q8["status"] == "ok" and q4["status"] == "ok"
    assert q8 == quant_err.run(
        {**qok, "method": "rtn", "bits": 8, "scheme": "symmetric", "scope": "per_channel", "variants": []}
    )
    assert q8["estimated"] is True and q8["model_kind"] == "toy_quant_simulator" and q8["not_real_engine"] is True
    assert q8["assumptions"] and q8["unverified"]
    assert q8["bytes_per_param"] == 1.0 and q4["bytes_per_param"] == 0.5
    assert q4["weight_rel_error"] > q8["weight_rel_error"]
    assert q8["effective_bytes_per_param"] > q8["bytes_per_param"]
    assert -1.0 <= q4["output_cosine"] <= 1.0


def test_quant_variants_and_fp8():
    res = quant_err.run(_load("quant_ok.json"))
    assert res["status"] == "ok", res["failed"]
    names = [v["name"] for v in res["variants"]]
    assert names == [
        "int4_per_tensor",
        "int4_per_channel",
        "int4_group4",
        "int8_group4",
        "fp8_e4m3",
        "gptq_toy_int4",
        "awq_toy_int4",
    ]
    by_name = {v["name"]: v for v in res["variants"]}
    assert by_name["int8_group4"]["weight_rel_error"] < by_name["int4_group4"]["weight_rel_error"]
    assert by_name["fp8_e4m3"]["bytes_per_param"] == 1.0
    assert by_name["int4_per_channel"]["weight_rel_error"] < by_name["int4_per_tensor"]["weight_rel_error"]
    assert by_name["gptq_toy_int4"]["method"] == "gptq_toy"
    assert by_name["awq_toy_int4"]["method"] == "awq_toy"
    for v in res["variants"]:
        assert -1.0 <= v["output_cosine"] <= 1.0


def test_quant_bad_and_cli():
    bad = quant_err.run(_load("quant_bad.json"))
    assert bad["status"] == "fail"
    assert "group_size_not_dividing_cols" in bad["failed"]
    assert "gptq_toy_requires_per_channel" in bad["failed"]
    ok = run_cli("quant", "--config", str(FIX / "quant_ok.json"))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "ok"
    bad_cli = run_cli("quant", "--config", str(FIX / "quant_bad.json"))
    assert bad_cli.returncode == 1
    err = run_cli("quant")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- spec ----


def test_spec_formula_and_ok():
    assert spec_decode.expected_tokens_per_step(4, 0.0) == pytest.approx(1.0)
    assert spec_decode.expected_tokens_per_step(4, 1.0) == pytest.approx(5.0)
    assert spec_decode.expected_tokens_per_step(4, 0.7) < 5.0
    res = spec_decode.run(_load("spec_ok.json"))
    assert res["status"] == "ok" and res["estimated"] is True
    assert res["model_kind"] == "paper_speculative_model" and res["not_real_engine"] is True
    assert res["expected_tokens_per_step"] <= res["gamma"] + 1 + 1e-9
    assert res["is_profitable"] is True
    be = spec_decode.break_even_accept_rate(4, 0.15)
    assert spec_decode.speedup(4, be, 0.15) == pytest.approx(1.0, abs=1e-4)
    assert spec_decode.speedup(4, 0.3, 0.5) < 1.0
    with pytest.raises(ValueError):
        spec_decode.expected_tokens_per_step(0, 0.5)
    with pytest.raises(ValueError):
        spec_decode.expected_tokens_per_step(4, 1.2)


def test_spec_bad_and_cli():
    bad = spec_decode.run(_load("spec_bad.json"))
    assert bad["status"] == "fail" and "accept_rate_non_positive" in bad["failed"]
    ok = run_cli("spec", "--config", str(FIX / "spec_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad_cli = run_cli("spec", "--config", str(FIX / "spec_bad.json"))
    assert bad_cli.returncode == 1
    err = run_cli("spec")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- tp ----


def test_tp_scaling_and_memory():
    cfg = _load("tp_ok.json")
    t1 = tp_scale.run({**cfg, "tp_size": 1})
    t2 = tp_scale.run({**cfg, "tp_size": 2})
    t4 = tp_scale.run({**cfg, "tp_size": 4})
    assert t1["status"] == "ok" and t2["status"] == "ok" and t4["status"] == "ok"
    assert t1["comm_per_step_ms"] == 0.0 and t1["comm_ratio"] == 0.0
    assert t1["estimated"] is True and t1["model_kind"] == "paper_tp_model" and t1["not_real_engine"] is True
    assert t2["weight_bytes_per_gpu"] == pytest.approx(t1["weight_bytes_per_gpu"] / 2)
    assert t4["kv_bytes_per_gpu"] < t2["kv_bytes_per_gpu"]
    assert t2["scaling_vs_tp1"] <= 2.0 + 1e-6 and t4["scaling_vs_tp1"] <= 4.0 + 1e-6
    assert t2["comm_ratio"] > t1["comm_ratio"] and t4["comm_ratio"] > t2["comm_ratio"]


def test_tp_bad_and_cli():
    bad = tp_scale.run(_load("tp_bad.json"))
    assert bad["status"] == "fail"
    assert "tp_size_not_power_of_two" in bad["failed"]
    assert "kv_heads_not_divisible_by_tp" in bad["failed"]
    with pytest.raises(ValueError):
        tp_scale.ring_factor(0)
    ok = run_cli("tp", "--config", str(FIX / "tp_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad_cli = run_cli("tp", "--config", str(FIX / "tp_bad.json"))
    assert bad_cli.returncode == 1
    err = run_cli("tp")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- metrics ----


def test_metrics_ok_and_slo():
    res = metrics.run(_load("metrics_ok.json"))
    assert res["status"] == "ok" and res["estimated"] is True
    assert res["model_kind"] == "benchmark_summary" and res["not_real_engine"] is True
    assert res["assumptions"] and res["unverified"]
    assert res["n"] == res["n_success"] + res["n_fail"] + res["n_timeout"] + res["n_invalid"]
    assert res["n_invalid"] == 0 and res["n_fail"] >= 0
    assert res["ttft_p50_s"] <= res["ttft_p95_s"] <= res["ttft_p99_s"] + 1e-9
    assert res["latency_p95_s"] <= res["latency_p99_s"] + 1e-9
    assert res["slo_pass"] is True and res["slo_violations"] == []
    slo_fail = metrics.run(_load("metrics_slo_fail.json"))
    assert slo_fail["status"] == "ok" and slo_fail["slo_pass"] is False
    assert slo_fail["slo_violations"]


def test_metrics_bad_and_cli():
    bad = metrics.run(_load("metrics_bad.json"))
    assert bad["status"] == "fail" and bad["failed"]
    assert any(f.startswith("success_and_timeout_both_true:") for f in bad["failed"])
    assert bad["n_fail"] >= 0 and bad["n_invalid"] >= 0
    with pytest.raises(ValueError):
        metrics.run({**_load("metrics_ok.json"), "slo": {"unknown_key": 1}})
    ok = run_cli("metrics", "--config", str(FIX / "metrics_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad_cli = run_cli("metrics", "--config", str(FIX / "metrics_bad.json"))
    assert bad_cli.returncode == 1
    err = run_cli("metrics")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- check 与练习 ----


def test_check_command():
    res = run_cli("check")
    assert res.returncode == 0, res.stderr
    assert "check: ok" in res.stdout


def test_practice_todos():
    _skip_if_not_implemented(lambda: practice.blocks_needed(129, 16))
    assert practice.blocks_needed(129, 16) == 9
    _skip_if_not_implemented(lambda: practice.expected_tokens_per_step(4, 0.5))
    assert practice.expected_tokens_per_step(4, 0.0) == pytest.approx(1.0)
    _skip_if_not_implemented(lambda: practice.nearest_rank([1, 2, 3, 4, 5], 50))
    assert practice.nearest_rank([1, 2, 3, 4, 5], 50) == 3
    _skip_if_not_implemented(lambda: practice.ring_factor(2))
    assert practice.ring_factor(2) == pytest.approx(1.0)
