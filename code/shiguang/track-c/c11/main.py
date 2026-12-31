"""C11 参考实现 CLI：comm / commopt / checkpoint / schedule / efficiency / check / figures。

只用 Python 3.12 标准库，CPU-only、离线；不联网、不调用 GPU/NCCL/真实调度器；
不读取、不生成、不修改任何已登记的继续预训练与对齐实验包；夹具全是测试夹具，不是数据集。
所有参数（并行维、带宽/延迟、协议系数、桶大小、压缩率、间隔、故障计划/seed、作业列表、
时间分量、峰值 FLOPs、基线）必须显式传入，无默认值；缺参/非法退 2 并在 stderr 打 error:。
退出码：ok → 0；fail → 1；参数/输入/夹具错误 → 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import comm_cost
import comm_opt
import efficiency
import fault_sim
import schedule_sim

ROOT = Path(__file__).resolve().parent
FIX = ROOT / "fixtures"
DOCS = "测试夹具，不是数据集；不用于业务读数。"


def _emit(payload: dict, code: int | None = None) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    status = payload.get("status", "ok")
    if code is not None:
        return code
    return 0 if status == "ok" else 1


def _load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_comm(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = comm_cost.compute(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_commopt(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = comm_opt.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_checkpoint(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = fault_sim.run(cfg, args.faults, scan_intervals=args.scan_intervals)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_schedule(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = schedule_sim.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_efficiency(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = efficiency.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def _parse_scan(text: str | None) -> list[int] | None:
    if text is None:
        return None
    parts = [p.strip() for p in text.split(",") if p.strip()]
    if not parts:
        raise ValueError("scan-intervals must be a comma-separated list of positive ints")
    return [int(p) for p in parts]


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言：读取本目录 fixtures/ 下的构造夹具，不联网、不调用任何模型或集群。"""
    # 1) comm：归约公式、单调性、并行维缺陷、world_size 不一致、ZeRO 只加通信
    ok = _load_json(str(FIX / "comm_ok.json"))
    r = comm_cost.compute(ok)
    assert r["status"] == "ok", r["failed"]
    assert r["estimated"] is True and r["model_kind"] == "paper_comm_model" and r["not_real_cluster"] is True
    assert r["assumptions"] and r["unverified"]
    assert abs(r["exposed_ratio"] - r["comm_ratio"]) < 1e-9  # 未计重叠时两者相等
    assert r["messages_by_category"]["tp"] == ok["tp_allreduce_per_layer"] * ok["model"]["layers"]
    assert abs(comm_cost.ring_allreduce_bytes(2, 100.0) - 100.0) < 1e-9
    assert abs(comm_cost.ring_allreduce_bytes(4, 100.0) - 150.0) < 1e-9
    assert comm_cost.ring_allreduce_bytes(8, 100.0) > comm_cost.ring_allreduce_bytes(4, 100.0)
    assert abs(comm_cost.reduce_scatter_bytes(8, 100.0) - 87.5) < 1e-9
    prev = -1.0
    for n in (2, 4, 8, 16):
        cur = comm_cost.ring_allreduce_bytes(n, 100.0)
        assert cur >= prev
        prev = cur
    bad = _load_json(str(FIX / "comm_bad.json"))
    rb = comm_cost.compute(bad)
    assert rb["status"] == "fail" and "world_size_mismatch" in rb["failed"]
    z0 = json.loads(json.dumps(ok))
    z0["parallel"]["zero_stage"] = 0
    z3 = json.loads(json.dumps(ok))
    z3["parallel"]["zero_stage"] = 3
    r0 = comm_cost.compute(z0)
    r3 = comm_cost.compute(z3)
    assert r3["bytes_total"] > r0["bytes_total"]
    r_one = comm_cost.compute({**ok, "network": {**ok["network"], "bandwidth_gb_s": 1000.0}})
    assert r_one["comm_time_ms"] < r["comm_time_ms"]

    # 2) commopt：优化后暴露通信与有效步时不增、窗口对齐、缺陷退 2
    opt_ok = _load_json(str(FIX / "commopt_ok.json"))
    o = comm_opt.run(opt_ok)
    assert o["status"] == "ok", o["failed"]
    assert o["model_kind"] == "paper_comm_opt_model" and o["estimated"] is True and o["not_real_cluster"] is True
    assert o["optimized"]["exposed_time_ms"] <= o["baseline"]["exposed_time_ms"] + 1e-9
    assert o["optimized"]["total_window_ms"] <= o["baseline"]["total_window_ms"] + 1e-9
    assert o["optimized"]["window_micro_batches"] == o["baseline"]["window_micro_batches"]
    assert "exposed_ratio" in o["baseline"] and "exposed_ratio" in o["optimized"]
    assert "gradient_bytes" in o["optimized"] and "activation_bytes" in o["optimized"]
    assert o["optimized"]["activation_bytes"] == o["optimized"]["window_micro_batches"] * (
        comm_cost.compute(opt_ok["base"])["bytes_by_category"]["tp"]
        + comm_cost.compute(opt_ok["base"])["bytes_by_category"]["pp"]
    )  # 梯度压缩只缩梯度字节，激活字节不缩
    assert (
        o["optimized"]["gradient_bytes"]
        < comm_cost.compute(opt_ok["base"])["bytes_by_category"]["dp"]
        + comm_cost.compute(opt_ok["base"])["bytes_by_category"]["zero"]
    )
    assert o["costs"] and o["limits"] and o["assumptions"] and o["unverified"]
    opt_bad = _load_json(str(FIX / "commopt_bad.json"))
    try:
        comm_opt.run(opt_bad)
    except ValueError as exc:
        assert "bucket_bytes" in str(exc) or "compression_ratio" in str(exc) or "overlap_fraction" in str(exc)
    else:
        raise AssertionError("commopt_bad 应抛 ValueError")

    # 3) checkpoint：保存点、故障注入丢步/恢复、间隔扫描、缺陷 fail、异步故障时刻语义
    ck_ok = _load_json(str(FIX / "checkpoint_ok.json"))
    c1 = fault_sim.run(ck_ok, str(FIX / "faults_ok.json"), scan_intervals=[10, 20, 50])
    c2 = fault_sim.run(ck_ok, str(FIX / "faults_ok.json"), scan_intervals=[10, 20, 50])
    assert c1 == c2, "同输入应可复现"
    assert c1["status"] == "ok", c1["failed"]
    assert c1["model_kind"] == "toy_checkpoint_simulator" and c1["not_real_cluster"] is True
    assert c1["faults_handled"] == 1 and c1["lost_steps"] >= 0
    assert c1["total_time_s"] > ck_ok["total_steps"] * ck_ok["step_time_s"] - 1e-6
    assert len(c1["scan"]) == 3
    # 异步：故障时刻后台尚未写完的存档不可用（保存耗时 20s 时 step 40 的存档 finish=60s > 故障时刻 55s）
    ck_async = json.loads(json.dumps(ck_ok))
    ck_async["async_checkpoint"] = True
    ck_async["checkpoint_save_time_s"] = 20.0
    ca = fault_sim.run(ck_async, str(FIX / "faults_ok.json"))
    assert ca["status"] == "ok"
    assert ca["fault_events"][0]["restored_step"] == 20, ca["fault_events"]
    assert ca["lost_steps"] == 35
    ck_bad = _load_json(str(FIX / "checkpoint_bad.json"))
    cb = fault_sim.run(ck_bad, str(FIX / "faults_ok.json"))
    assert cb["status"] == "fail" and any(f.startswith("missing_state_item:") for f in cb["failed"])
    short = json.loads(json.dumps(ck_ok))
    short["checkpoint_interval_steps"] = 0
    try:
        fault_sim.run(short, str(FIX / "faults_ok.json"))
    except ValueError as exc:
        assert "checkpoint_interval_steps" in str(exc)
    else:
        raise AssertionError("interval=0 应抛 ValueError")

    # 4) schedule：gang 优先、威胁抢占与 checkpoint 联动、缺陷 fail
    sch_ok = _load_json(str(FIX / "schedule_ok.json"))
    s1 = schedule_sim.run(sch_ok)
    s2 = schedule_sim.run(sch_ok)
    assert s1 == s2, "调度模拟应确定"
    assert s1["status"] == "ok", s1["failed"]
    assert s1["model_kind"] == "toy_gang_scheduler" and s1["not_real_cluster"] is True
    assert s1["gang_violations"] == [] and s1["preemptions"] >= 1 and s1["resumes"] >= 1
    for job in s1["jobs"]:
        assert job["submit_time"] <= job["start_time"] <= job["finish_time"]
    sch_bad = _load_json(str(FIX / "schedule_bad.json"))
    sb = schedule_sim.run(sch_bad)
    assert sb["status"] == "fail" and any(f.startswith("job_exceeds_cluster:") for f in sb["failed"])
    assert sb["gang_violations"]
    assert s1["makespan"] == round(
        max(j["finish_time"] for j in s1["jobs"]) - min(j["submit_time"] for j in s1["jobs"]), 4
    )
    j1 = next(j for j in s1["jobs"] if j["job_id"] == "J1")
    assert j1["wait_time"] == 0.0 and j1["preempt_wait_time"] == 3.0 and j1["total_wait_time"] == 3.0

    # 5) efficiency：拆解求和、吞吐、扩展效率、MFU、缺陷 fail
    ef_ok = _load_json(str(FIX / "efficiency_ok.json"))
    e1 = efficiency.run(ef_ok)
    e2 = efficiency.run(ef_ok)
    assert e1 == e2
    assert e1["status"] == "ok", e1["failed"]
    assert e1["model_kind"] == "paper_efficiency_model" and e1["not_real_cluster"] is True
    assert abs(sum(e1["iteration_breakdown"].values()) - e1["T_iter_ms"]) < 1e-3
    assert abs(e1["throughput_global_tokens_per_s"] / e1["gpus"] - e1["throughput_per_gpu_tokens_per_s"]) < 1e-3
    assert 0.0 < e1["scaling_efficiency"] <= 1.0
    assert 0.0 <= e1["mfu"] <= 1.0
    assert e1["diagnosis"]["largest_component"] in efficiency.COMPONENT_KEYS
    assert e1["peak_flops_scope"] == "cluster_total"
    assert e1["peak_flops"] == ef_ok["peak_flops"]
    ef_bad = _load_json(str(FIX / "efficiency_bad.json"))
    eb = efficiency.run(ef_bad)
    assert eb["status"] == "fail" and "time_breakdown_sum_mismatch" in eb["failed"]
    neg = json.loads(json.dumps(ef_ok))
    neg["components_ms"]["compute"] = -1.0
    try:
        efficiency.run(neg)
    except ValueError as exc:
        assert "components_ms.compute" in str(exc)
    else:
        raise AssertionError("负时间分量应抛 ValueError")

    # 6) 弱扩展与强扩展口径不同但都只信显式配置
    weak = json.loads(json.dumps(ef_ok))
    weak["scaling_mode"] = "weak"
    ew = efficiency.run(weak)
    assert ew["status"] == "ok" and ew["scaling_mode"] == "weak"
    assert ew["scaling_efficiency"] != e1["scaling_efficiency"]

    print("check: ok（6 组断言通过）")
    return 0


def cmd_figures(_args: argparse.Namespace) -> int:
    import make_figures

    written = make_figures.main()
    for path in written:
        print(path)
    return 0


class _Parser(argparse.ArgumentParser):
    """把 argparse 的参数错误统一成 stderr 的 error: 前缀并退 2。"""

    def error(self, message: str) -> None:  # type: ignore[override]
        print(f"error: {message}", file=sys.stderr)
        raise SystemExit(2)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="main.py", description="C11 分布式训练进阶离线工具链")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("comm", help="通信量/时间纸面模型（集合通信与暴露通信）")
    p.add_argument("--config", required=True)
    p.set_defaults(func=cmd_comm)

    p = sub.add_parser("commopt", help="通信优化对照（重叠/分桶/梯度累积/压缩）")
    p.add_argument("--config", required=True)
    p.set_defaults(func=cmd_commopt)

    p = sub.add_parser("checkpoint", help="toy 容错/checkpoint 模拟（含故障注入）")
    p.add_argument("--config", required=True)
    p.add_argument("--faults", required=True)
    p.add_argument("--scan-intervals", default=None, help="可选：逗号分隔的间隔列表，输出间隔扫描")
    p.set_defaults(func=cmd_checkpoint)

    p = sub.add_parser("schedule", help="toy 多机多卡调度（gang/拓扑/抢占）")
    p.add_argument("--config", required=True)
    p.set_defaults(func=cmd_schedule)

    p = sub.add_parser("efficiency", help="训练效率拆解、MFU 与扩展效率纸面模型")
    p.add_argument("--config", required=True)
    p.set_defaults(func=cmd_efficiency)

    p = sub.add_parser("check", help="内置关键断言")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("figures", help="生成浅/深 SVG 书内图")
    p.set_defaults(func=cmd_figures)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "checkpoint" and args.scan_intervals is not None:
        try:
            args.scan_intervals = _parse_scan(args.scan_intervals)
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
