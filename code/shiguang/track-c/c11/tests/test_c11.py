"""C11 软件测试：验证命令行工具行为（不是模型评测，不是集群性能结论）。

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

import comm_cost  # noqa: E402
import comm_opt  # noqa: E402
import efficiency  # noqa: E402
import fault_sim  # noqa: E402
import practice  # noqa: E402
import schedule_sim  # noqa: E402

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


# ---- comm ----


def test_comm_ok_and_reproducible():
    cfg = json.loads((FIX / "comm_ok.json").read_text(encoding="utf-8"))
    a = comm_cost.compute(cfg)
    b = comm_cost.compute(cfg)
    assert a == b
    assert a["status"] == "ok", a["failed"]
    assert a["estimated"] is True
    assert a["model_kind"] == "paper_comm_model"
    assert a["not_real_cluster"] is True
    assert a["assumptions"] and a["unverified"]
    # 并行维：dp=4,tp=2,pp=1 => world_size=8
    assert a["parallel"] == {"dp": 4, "tp": 2, "pp": 1, "zero_stage": 2, "world_size": 8}
    assert a["bytes_by_category"]["dp"] > 0
    assert a["bytes_by_category"]["tp"] > 0
    assert a["messages_by_category"]["tp"] == 4 * 32  # tp_allreduce_per_layer=4 × layers=32
    assert a["bytes_by_category"]["pp"] == 0  # pp=1 无层间通信
    assert a["comm_ratio"] > 0 and a["exposed_comm_ms"] > 0
    assert abs(a["exposed_ratio"] - a["comm_ratio"]) < 1e-9  # 未计重叠时两者相等


def test_comm_formulas():
    assert comm_cost.ring_allreduce_bytes(2, 100.0) == pytest.approx(100.0)
    assert comm_cost.ring_allreduce_bytes(4, 100.0) == pytest.approx(150.0)
    assert comm_cost.ring_allreduce_bytes(8, 100.0) == pytest.approx(175.0)
    assert comm_cost.ring_allreduce_bytes(16, 100.0) > comm_cost.ring_allreduce_bytes(8, 100.0)
    assert comm_cost.ring_allreduce_bytes(8, 100.0) > comm_cost.ring_allreduce_bytes(4, 100.0)
    assert comm_cost.reduce_scatter_bytes(8, 100.0) == pytest.approx(87.5)
    assert comm_cost.ring_allreduce_bytes(1, 100.0) == 0.0
    assert comm_cost.message_time_ms(0.0, 100.0, 0.02) == pytest.approx(0.02)
    assert comm_cost.message_time_ms(1e9, 100.0, 0.0) == pytest.approx(10.0)


def test_comm_bad_and_zero_stage():
    bad = json.loads((FIX / "comm_bad.json").read_text(encoding="utf-8"))
    res = comm_cost.compute(bad)
    assert res["status"] == "fail" and "world_size_mismatch" in res["failed"]
    assert "zero_without_dp" in res["failed"]
    ok = json.loads((FIX / "comm_ok.json").read_text(encoding="utf-8"))
    z0 = json.loads(json.dumps(ok))
    z0["parallel"]["zero_stage"] = 0
    z3 = json.loads(json.dumps(ok))
    z3["parallel"]["zero_stage"] = 3
    assert comm_cost.compute(z3)["bytes_total"] > comm_cost.compute(z0)["bytes_total"]


def test_comm_missing_key_exit_2():
    res = run_cli("comm")
    assert res.returncode == 2 and "error:" in res.stderr
    cfg = json.loads((FIX / "comm_ok.json").read_text(encoding="utf-8"))
    cfg.pop("network")
    with pytest.raises(ValueError):
        comm_cost.compute(cfg)


def test_comm_cli():
    ok = run_cli("comm", "--config", str(FIX / "comm_ok.json"))
    assert ok.returncode == 0, ok.stderr
    data = json.loads(ok.stdout)
    assert data["status"] == "ok"
    assert data["estimated"] is True
    bad = run_cli("comm", "--config", str(FIX / "comm_bad.json"))
    assert bad.returncode == 1


# ---- commopt ----


def test_commopt_ok_and_monotonic():
    cfg = json.loads((FIX / "commopt_ok.json").read_text(encoding="utf-8"))
    a = comm_opt.run(cfg)
    b = comm_opt.run(cfg)
    assert a == b
    assert a["status"] == "ok", a["failed"]
    assert a["model_kind"] == "paper_comm_opt_model" and a["not_real_cluster"] is True
    assert a["optimized"]["window_micro_batches"] == a["baseline"]["window_micro_batches"] == 4
    assert a["optimized"]["exposed_time_ms"] <= a["baseline"]["exposed_time_ms"] + 1e-9
    assert a["optimized"]["total_window_ms"] <= a["baseline"]["total_window_ms"] + 1e-9
    assert "exposed_ratio" in a["baseline"] and "exposed_ratio" in a["optimized"]
    assert 0.0 <= a["optimized"]["exposed_ratio"] <= a["baseline"]["exposed_ratio"] <= 1.0
    base_res = comm_cost.compute(cfg["base"])
    raw_activation = base_res["bytes_by_category"]["tp"] + base_res["bytes_by_category"]["pp"]
    assert a["optimized"]["activation_bytes"] == pytest.approx(4 * raw_activation)  # 压缩不缩激活
    raw_grad = base_res["bytes_by_category"]["dp"] + base_res["bytes_by_category"]["zero"]
    assert a["optimized"]["gradient_bytes"] == pytest.approx(raw_grad * 0.5)
    assert a["costs"] and a["limits"] and a["assumptions"] and a["unverified"]


def test_commopt_bad_config():
    bad = json.loads((FIX / "commopt_bad.json").read_text(encoding="utf-8"))
    with pytest.raises(ValueError):
        comm_opt.run(bad)
    ok = json.loads((FIX / "commopt_ok.json").read_text(encoding="utf-8"))
    ok["optimizations"]["compression_ratio"] = 0.0
    with pytest.raises(ValueError):
        comm_opt.run(ok)


def test_commopt_cli():
    ok = run_cli("commopt", "--config", str(FIX / "commopt_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("commopt", "--config", str(FIX / "commopt_bad.json"))
    assert bad.returncode == 2 and "error:" in bad.stderr
    missing = run_cli("commopt")
    assert missing.returncode == 2 and "error:" in missing.stderr


# ---- checkpoint ----


def test_checkpoint_ok_reproducible():
    cfg = json.loads((FIX / "checkpoint_ok.json").read_text(encoding="utf-8"))
    a = fault_sim.run(cfg, str(FIX / "faults_ok.json"), scan_intervals=[10, 20, 50])
    b = fault_sim.run(cfg, str(FIX / "faults_ok.json"), scan_intervals=[10, 20, 50])
    assert a == b
    assert a["status"] == "ok", a["failed"]
    assert a["model_kind"] == "toy_checkpoint_simulator" and a["not_real_cluster"] is True
    assert a["faults_handled"] == 1
    assert a["resume_events"] == 1
    assert a["lost_steps"] == 15
    assert a["recompute_steps"] == 15
    assert a["total_time_s"] > cfg["total_steps"] * cfg["step_time_s"]
    assert len(a["scan"]) == 3
    assert [row["interval"] for row in a["scan"]] == [10, 20, 50]


def test_checkpoint_async_vs_sync():
    cfg = json.loads((FIX / "checkpoint_ok.json").read_text(encoding="utf-8"))
    sync = fault_sim.run(cfg, str(FIX / "faults_ok.json"))
    async_cfg = json.loads(json.dumps(cfg))
    async_cfg["async_checkpoint"] = True
    async_res = fault_sim.run(async_cfg, str(FIX / "faults_ok.json"))
    assert async_res["save_overhead_s"] == 0.0
    assert async_res["background_io_s"] > 0.0
    assert async_res["total_time_s"] <= sync["total_time_s"]


def test_checkpoint_async_unfinished_backup_not_restored():
    """故障时刻后台尚未写完的存档不可用：保存 20s、故障步 55 时 step 40 的 finish=60s > 55s。"""
    cfg = json.loads((FIX / "checkpoint_ok.json").read_text(encoding="utf-8"))
    cfg["async_checkpoint"] = True
    cfg["checkpoint_save_time_s"] = 20.0
    res = fault_sim.run(cfg, str(FIX / "faults_ok.json"))
    assert res["status"] == "ok"
    assert res["fault_events"][0]["restored_step"] == 20, res["fault_events"]
    assert res["lost_steps"] == 35 and res["recompute_steps"] == 35


def test_checkpoint_bad_config():
    bad = json.loads((FIX / "checkpoint_bad.json").read_text(encoding="utf-8"))
    res = fault_sim.run(bad, str(FIX / "faults_ok.json"))
    assert res["status"] == "fail" and "missing_state_item:rng" in res["failed"]
    ok = json.loads((FIX / "checkpoint_ok.json").read_text(encoding="utf-8"))
    ok["checkpoint_interval_steps"] = 0
    with pytest.raises(ValueError):
        fault_sim.run(ok, str(FIX / "faults_ok.json"))


def test_checkpoint_cli():
    ok = run_cli(
        "checkpoint",
        "--config",
        str(FIX / "checkpoint_ok.json"),
        "--faults",
        str(FIX / "faults_ok.json"),
        "--scan-intervals",
        "10,20,40,80",
    )
    assert ok.returncode == 0, ok.stderr
    data = json.loads(ok.stdout)
    assert data["status"] == "ok" and len(data["scan"]) == 4
    bad = run_cli("checkpoint", "--config", str(FIX / "checkpoint_bad.json"), "--faults", str(FIX / "faults_ok.json"))
    assert bad.returncode == 1
    missing = run_cli("checkpoint", "--config", str(FIX / "checkpoint_ok.json"))
    assert missing.returncode == 2 and "error:" in missing.stderr


# ---- schedule ----


def test_schedule_ok():
    cfg = json.loads((FIX / "schedule_ok.json").read_text(encoding="utf-8"))
    a = schedule_sim.run(cfg)
    b = schedule_sim.run(cfg)
    assert a == b
    assert a["status"] == "ok", a["failed"]
    assert a["model_kind"] == "toy_gang_scheduler" and a["not_real_cluster"] is True
    assert a["gang_violations"] == []
    assert a["preemptions"] >= 1 and a["resumes"] >= 1
    for job in a["jobs"]:
        assert job["submit_time"] <= job["start_time"] <= job["finish_time"]
    assert a["makespan"] == pytest.approx(
        max(j["finish_time"] for j in a["jobs"]) - min(j["submit_time"] for j in a["jobs"])
    )
    assert a["makespan"] == pytest.approx(7.5)
    j1 = next(j for j in a["jobs"] if j["job_id"] == "J1")
    assert j1["wait_time"] == 0.0
    assert j1["preempt_wait_time"] == 3.0
    assert j1["total_wait_time"] == 3.0


def test_schedule_bad():
    bad = json.loads((FIX / "schedule_bad.json").read_text(encoding="utf-8"))
    res = schedule_sim.run(bad)
    assert res["status"] == "fail"
    assert any(f.startswith("job_exceeds_cluster:") for f in res["failed"])
    assert any(v.startswith("non_gang_multinode_job:") for v in res["gang_violations"])


def test_schedule_cli():
    ok = run_cli("schedule", "--config", str(FIX / "schedule_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("schedule", "--config", str(FIX / "schedule_bad.json"))
    assert bad.returncode == 1
    missing = run_cli("schedule")
    assert missing.returncode == 2 and "error:" in missing.stderr


# ---- efficiency ----


def test_efficiency_ok():
    cfg = json.loads((FIX / "efficiency_ok.json").read_text(encoding="utf-8"))
    a = efficiency.run(cfg)
    b = efficiency.run(cfg)
    assert a == b
    assert a["status"] == "ok", a["failed"]
    assert a["model_kind"] == "paper_efficiency_model" and a["not_real_cluster"] is True
    assert a["T_iter_ms"] == pytest.approx(1000.0)
    assert a["throughput_global_tokens_per_s"] == pytest.approx(16384 / (1000.0 / 1000.0))
    assert a["throughput_per_gpu_tokens_per_s"] == pytest.approx(a["throughput_global_tokens_per_s"] / 8)
    assert a["diagnosis"]["largest_component"] == "compute"
    assert a["diagnosis"]["second_component"] == "exposed_comm"
    assert 0 < a["mfu"] < 1
    assert a["peak_flops_scope"] == "cluster_total"


def test_efficiency_scaling_modes():
    cfg = json.loads((FIX / "efficiency_ok.json").read_text(encoding="utf-8"))
    strong = efficiency.run(cfg)
    weak_cfg = json.loads(json.dumps(cfg))
    weak_cfg["scaling_mode"] = "weak"
    weak = efficiency.run(weak_cfg)
    assert strong["scaling_efficiency"] == pytest.approx((1000.0 / 1000.0) / 8)
    assert weak["scaling_efficiency"] == pytest.approx(1000.0 / 1000.0)
    assert strong["speedup"] != weak["speedup"]


def test_efficiency_bad():
    bad = json.loads((FIX / "efficiency_bad.json").read_text(encoding="utf-8"))
    res = efficiency.run(bad)
    assert res["status"] == "fail" and "time_breakdown_sum_mismatch" in res["failed"]
    ok = json.loads((FIX / "efficiency_ok.json").read_text(encoding="utf-8"))
    ok["peak_flops"] = 0
    with pytest.raises(ValueError):
        efficiency.run(ok)
    ok2 = json.loads((FIX / "efficiency_ok.json").read_text(encoding="utf-8"))
    ok2["components_ms"]["bubble"] = -1.0
    with pytest.raises(ValueError):
        efficiency.run(ok2)


def test_efficiency_cli():
    ok = run_cli("efficiency", "--config", str(FIX / "efficiency_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("efficiency", "--config", str(FIX / "efficiency_bad.json"))
    assert bad.returncode == 1
    missing = run_cli("efficiency")
    assert missing.returncode == 2 and "error:" in missing.stderr


# ---- check & practice ----


def test_cli_check():
    res = run_cli("check")
    assert res.returncode == 0, res.stdout + res.stderr
    assert "check: ok" in res.stdout


def test_practice_ring_allreduce_bytes():
    res = _skip_if_not_implemented(lambda: practice.ring_allreduce_bytes(4, 100.0))
    assert res == pytest.approx(150.0)


def test_practice_message_time_ms():
    res = _skip_if_not_implemented(lambda: practice.message_time_ms(1e9, 100.0, 0.5))
    assert res == pytest.approx(0.5 + 10.0)


def test_practice_checkpoint_total_time_s():
    res = _skip_if_not_implemented(lambda: practice.checkpoint_total_time_s(200, 1.0, 20, 3.0, 1, 5.0))
    # save count = (200-1)//20 = 9 ; save = 27 ; fault = 5 + 10 steps avg
    assert res == pytest.approx(200.0 + 9 * 3.0 + 5.0 + 10.0)


def test_practice_scaling_efficiency():
    res = _skip_if_not_implemented(lambda: practice.scaling_efficiency("strong", 1000.0, 1000.0, 8))
    assert res == pytest.approx(0.125)
    weak = _skip_if_not_implemented(lambda: practice.scaling_efficiency("weak", 1000.0, 1000.0, 8))
    assert weak == pytest.approx(1.0)
