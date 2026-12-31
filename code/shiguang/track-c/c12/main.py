"""C12 参考实现 CLI：kvpool / engine / quant / spec / tp / metrics / check / figures。

只用 Python 3.12 标准库，CPU-only、离线；不联网、不调用 GPU、不调用真实推理引擎或外部模型；
不读取、不生成、不修改任何已登记的继续预训练与对齐实验包；夹具全是测试夹具，不是数据集。
所有参数（块大小/块数/请求、调度开关与批量/并发约束、量化方案/位数/分组/seed、接受率/草稿长度/草稿成本、
TP 度/带宽/延迟/模型形状、指标样本/SLO 阈值）必须显式传入，无默认值；缺参/非法退 2 并在 stderr 打 error:。
退出码：ok → 0；fail → 1；参数/输入/夹具错误 → 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import engine_sim
import kv_pool
import metrics
import quant_err
import spec_decode
import tp_scale
from stats_util import nearest_rank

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


def cmd_kvpool(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = kv_pool.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_engine(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = engine_sim.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_quant(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = quant_err.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_spec(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = spec_decode.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_tp(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = tp_scale.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_metrics(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = metrics.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言：读取本目录 fixtures/ 下的构造夹具，不联网、不调用任何引擎或模型。"""
    checks = 0

    # 1) kvpool：块数公式、分页并发 ≥ 连续预留、缺陷夹具
    ok = _load_json(str(FIX / "kvpool_ok.json"))
    r = kv_pool.run(ok)
    assert r["status"] == "ok", r["failed"]
    assert r["estimated"] is True and r["model_kind"] == "toy_paged_kv_pool" and r["not_real_engine"] is True
    assert r["assumptions"] and r["unverified"]
    assert kv_pool.blocks_needed(129, 16) == 9
    assert kv_pool.blocks_needed(128, 16) == 8
    assert r["max_concurrency_paged"] >= r["max_concurrency_contiguous"]
    assert r["internal_waste_tokens"] >= 0 and 0.0 <= r["fragmentation_ratio"] < 1.0
    bad = kv_pool.run(_load_json(str(FIX / "kvpool_bad.json")))
    assert bad["status"] == "fail" and any(
        f.startswith("invalid_request_length:") or f == "insufficient_blocks" for f in bad["failed"]
    )
    checks += 1

    # 2) engine：连续批吞吐 ≥ 静态批、前缀复用省 prefill、分块预填充降低队头阻塞
    eok = _load_json(str(FIX / "engine_ok.json"))
    cont = engine_sim.run({**eok, "mode": "continuous", "chunked_prefill": False, "prefix_cache": False})
    static = engine_sim.run({**eok, "mode": "static", "chunked_prefill": False, "prefix_cache": False})
    chunked = engine_sim.run({**eok, "mode": "continuous", "chunked_prefill": True, "prefix_cache": False})
    cached = engine_sim.run({**eok, "mode": "continuous", "chunked_prefill": False, "prefix_cache": True})
    assert cont["status"] == "ok" and static["status"] == "ok"
    assert (
        cont["estimated"] is True and cont["model_kind"] == "toy_engine_simulator" and cont["not_real_engine"] is True
    )
    assert cont["makespan_ms"] <= static["makespan_ms"] + 1e-6
    assert cont["ttft_ms"]["p95"] <= static["ttft_ms"]["p95"] + 1e-6
    assert chunked["status"] == "ok"
    assert cached["prefix_cache_saved_prefill_tokens"] > 0
    assert cached["makespan_ms"] <= cont["makespan_ms"] + 1e-6
    ebad = engine_sim.run(_load_json(str(FIX / "engine_bad.json")))
    assert ebad["status"] == "fail" and ebad["failed"]
    checks += 1

    # 3) quant：位数越低字节越少、分组/离群与误差关系、缺陷夹具
    qok = _load_json(str(FIX / "quant_ok.json"))
    q8 = quant_err.run(
        {**qok, "method": "rtn", "bits": 8, "scheme": "symmetric", "scope": "per_channel", "variants": []}
    )
    q4 = quant_err.run(
        {**qok, "method": "rtn", "bits": 4, "scheme": "symmetric", "scope": "per_channel", "variants": []}
    )
    assert q8["status"] == "ok" and q4["status"] == "ok"
    assert q8["estimated"] is True and q8["model_kind"] == "toy_quant_simulator" and q8["not_real_engine"] is True
    assert q8["bytes_per_param"] == 1.0 and q4["bytes_per_param"] == 0.5
    assert q4["weight_rel_error"] > q8["weight_rel_error"]
    assert q8["effective_bytes_per_param"] > q8["bytes_per_param"]
    qtable = quant_err.run(
        {
            **qok,
            "method": "rtn",
            "bits": 4,
            "scheme": "symmetric",
            "scope": "per_tensor",
            "variants": [
                {"name": "per_channel", "scope": "per_channel"},
                {"name": "group", "scope": "group", "group_size": 4},
                {"name": "awq_toy", "method": "awq_toy", "scope": "group", "group_size": 4, "awq_alpha": 0.5},
            ],
        }
    )
    assert qtable["status"] == "ok" and len(qtable["variants"]) == 3
    errs = {v["name"]: v["weight_rel_error"] for v in qtable["variants"]}
    assert errs["per_channel"] <= qtable["weight_rel_error"] + 1e-9
    assert all(-1.0 <= v["output_cosine"] <= 1.0 + 1e-9 for v in qtable["variants"])
    assert -1.0 <= qtable["output_cosine"] <= 1.0 + 1e-9
    qfp8 = quant_err.run({**qok, "method": "fp8", "fp8_format": "E4M3", "variants": []})
    assert qfp8["status"] == "ok" and qfp8["bytes_per_param"] == 1.0
    qbad = quant_err.run(_load_json(str(FIX / "quant_bad.json")))
    assert qbad["status"] == "fail" and qbad["failed"]
    checks += 1

    # 4) spec：期望 token 上界 γ+1、加速单调、盈亏平衡
    sok = _load_json(str(FIX / "spec_ok.json"))
    s = spec_decode.run(sok)
    assert s["status"] == "ok" and s["estimated"] is True and s["model_kind"] == "paper_speculative_model"
    assert s["not_real_engine"] is True
    assert abs(spec_decode.expected_tokens_per_step(4, 0.0) - 1.0) < 1e-9
    assert abs(spec_decode.expected_tokens_per_step(4, 1.0) - 5.0) < 1e-9
    assert spec_decode.expected_tokens_per_step(4, 0.9) <= 5.0 + 1e-9
    assert spec_decode.speedup(4, 0.9, 0.2) > spec_decode.speedup(2, 0.9, 0.2) - 1e-9
    assert spec_decode.speedup(4, 0.3, 0.5) < spec_decode.speedup(4, 0.9, 0.5)
    be = spec_decode.break_even_accept_rate(4, 0.2)
    assert abs(spec_decode.speedup(4, be, 0.2) - 1.0) < 1e-4
    sbad = spec_decode.run(_load_json(str(FIX / "spec_bad.json")))
    assert sbad["status"] == "fail"
    checks += 1

    # 5) tp：tp=1 时通信为 0、单卡权重/KV 随 TP 降、扩展 ≤ TP、通信占比上升
    tok = _load_json(str(FIX / "tp_ok.json"))
    t1 = tp_scale.run({**tok, "tp_size": 1})
    t2 = tp_scale.run({**tok, "tp_size": 2})
    t4 = tp_scale.run({**tok, "tp_size": 4})
    assert t1["status"] == "ok" and t2["status"] == "ok" and t4["status"] == "ok"
    assert t1["comm_per_step_ms"] == 0.0 and t1["comm_ratio"] == 0.0
    assert t1["estimated"] is True and t1["model_kind"] == "paper_tp_model" and t1["not_real_engine"] is True
    assert t2["weight_bytes_per_gpu"] <= t1["weight_bytes_per_gpu"] / 2 + 1e-6
    assert t4["kv_bytes_per_gpu"] <= t2["kv_bytes_per_gpu"] + 1e-9
    for t in (t2, t4):
        assert t["scaling_vs_tp1"] <= t["tp_size"] + 1e-6
        assert t["comm_ratio"] > t1["comm_ratio"]
    assert t4["comm_ratio"] >= t2["comm_ratio"]
    assert abs(tp_scale.ring_factor(1)) < 1e-12
    assert abs(tp_scale.ring_factor(2) - 1.0) < 1e-12
    tbad = tp_scale.run(_load_json(str(FIX / "tp_bad.json")))
    assert tbad["status"] == "fail" and tbad["failed"]
    checks += 1

    # 6) metrics：分位数单调、失败/超时计数与剔除、SLO 判定、缺陷夹具
    mok = _load_json(str(FIX / "metrics_ok.json"))
    m = metrics.run(mok)
    assert m["status"] == "ok" and m["estimated"] is True and m["model_kind"] == "benchmark_summary"
    assert m["not_real_engine"] is True
    assert m["n"] == m["n_success"] + m["n_fail"] + m["n_timeout"] + m["n_invalid"]
    assert m["n_invalid"] == 0
    assert m["ttft_p50_s"] <= m["ttft_p95_s"] <= m["ttft_p99_s"] + 1e-9
    assert m["tpot_p50_s"] <= m["tpot_p95_s"] <= m["tpot_p99_s"] + 1e-9
    assert m["latency_p50_s"] <= m["latency_p95_s"] <= m["latency_p99_s"] + 1e-9
    assert abs(nearest_rank([1, 2, 3, 4, 5], 50) - 3) < 1e-9
    assert abs(nearest_rank([1, 2, 3, 4, 5], 95) - 5) < 1e-9
    mslo = metrics.run(_load_json(str(FIX / "metrics_slo_fail.json")))
    assert mslo["status"] == "ok" and mslo["slo_pass"] is False and mslo["slo_violations"]
    mbad = metrics.run(_load_json(str(FIX / "metrics_bad.json")))
    assert mbad["status"] == "fail" and mbad["failed"]
    assert mbad["n_fail"] >= 0 and mbad["n_invalid"] >= 0
    checks += 1

    print(f"check: ok（{checks} 组断言通过）")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="C12 推理引擎与量化：CPU-only 离线 toy 模拟与纸面模型")
    sub = p.add_subparsers(dest="command", required=True)
    for name, fn, help_text in (
        ("kvpool", cmd_kvpool, "分页 KV 块分配与并发上限"),
        ("engine", cmd_engine, "toy 引擎调度：连续批/分块预填充/前缀复用/静态批"),
        ("quant", cmd_quant, "toy 量化误差：RTN/GPTQ-toy/AWQ-toy/FP8"),
        ("spec", cmd_spec, "纸面 Speculative Decoding：接受率/草稿长度/盈亏平衡"),
        ("tp", cmd_tp, "纸面推理 TP：单卡显存/通信占比/吞吐扩展"),
        ("metrics", cmd_metrics, "benchmark 指标汇总与 SLO 判定"),
    ):
        sp = sub.add_parser(name, help=help_text)
        sp.add_argument("--config", required=True, help="JSON 配置文件路径（显式传入，无默认）")
        sp.set_defaults(func=fn)
    cp = sub.add_parser("check", help="内置关键断言")
    cp.set_defaults(func=cmd_check)
    fp = sub.add_parser("figures", help="生成 2 对浅/深 SVG")
    fp.add_argument("--out", default=None, help="可选：输出目录（默认 book/track-c/assets/images/c12）")
    fp.set_defaults(func=lambda a: _cmd_figures(a))
    return p


def _cmd_figures(args: argparse.Namespace) -> int:
    import make_figures

    paths = make_figures.main(args.out)
    for path in paths:
        print(path)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
