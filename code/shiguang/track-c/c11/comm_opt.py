"""C11 通信优化对照：重叠、分桶、梯度累积与梯度压缩的纸面模型。

按“同样处理 g = grad_accum 个 micro-batch”的窗口对齐比较：
- 基线：g 个独立更新，每个都是 compute + 全部通信（未重叠）；
- 优化：一次更新覆盖 g 个 micro-batch；激活通信（TP/PP）发生 g 次，
  梯度通信（DP/ZeRO）只发生 1 次；分桶只降梯度消息条数、不改字节；
  梯度压缩按 compression_ratio 只缩梯度字节（不改激活字节）；
  重叠最多藏 overlap_fraction × compute。
全部为纸面估算（estimated=true），不模拟真实收敛，不代表真实集群。
"""

from __future__ import annotations

import math

import comm_cost

ASSUMPTIONS_EXTRA = [
    "窗口对齐：按处理同样 g = grad_accum 个 micro-batch 的总时间比较，不拿单步与多步直接比。",
    "梯度累积：每更新一次只做一次梯度通信（DP/ZeRO）；激活通信（TP/PP）仍按每个 micro-batch 发生。",
    "分桶：只改梯度消息条数：优化后梯度消息 = max(1, ceil(压缩后梯度字节 / bucket_bytes))，字节数不变。",
    "梯度压缩：按 compression_ratio 只缩梯度通信字节（dp+zero），不缩激活通信字节（tp+pp）；0 < r <= 1，"
    "不缩延迟，不模拟真实收敛与数值误差；真实梯度压缩通常也只作用于梯度，本 toy 不扩到激活。",
    "重叠：exposed_time_ms = max(0, comm_time_ms - overlap_fraction × compute_ms)；overlap_fraction 在 [0, 1]。",
]
LIMITS = [
    "exposed_time_ms = max(0, comm_time_ms - overlap_fraction × compute_ms)",
    "按同样 g 个 micro-batch 的窗口对齐比较，不比单步",
    "压缩只缩梯度字节、不缩激活字节、不缩延迟；分桶只减消息条数不缩字节",
    "本模型不模拟真实收敛；压缩与累积的数值/更新影响只写入 costs",
]


def _num(
    value, name: str, *, minimum: float | None = None, exclusive_min: float | None = None, maximum: float | None = None
):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    out = float(value)
    if minimum is not None and out < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if exclusive_min is not None and out <= exclusive_min:
        raise ValueError(f"{name} must be > {exclusive_min}")
    if maximum is not None and out > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return out


def _int(value, name: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def run(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in ("base", "optimizations"):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    base_cfg = cfg["base"]
    v = comm_cost.validate_config(base_cfg)
    base = comm_cost.compute(base_cfg)
    opt = cfg["optimizations"]
    if not isinstance(opt, dict):
        raise ValueError("optimizations must be an object")
    for key in ("overlap_fraction", "grad_accum", "compression_ratio", "bucket_bytes"):
        if key not in opt:
            raise ValueError(f"missing optimizations.{key}")
    overlap = _num(opt["overlap_fraction"], "optimizations.overlap_fraction", minimum=0.0, maximum=1.0)
    grad_accum = _int(opt["grad_accum"], "optimizations.grad_accum")
    compression = _num(opt["compression_ratio"], "optimizations.compression_ratio", exclusive_min=0.0, maximum=1.0)
    bucket_bytes = _num(opt["bucket_bytes"], "optimizations.bucket_bytes", exclusive_min=0.0)

    if base["status"] != "ok":
        return {
            "status": "fail",
            "failed": list(base["failed"]),
            "warnings": list(base["warnings"]),
            "estimated": True,
            "model_kind": "paper_comm_opt_model",
            "not_real_cluster": True,
            "assumptions": comm_cost.ASSUMPTIONS + ASSUMPTIONS_EXTRA,
            "unverified": comm_cost.UNVERIFIED,
        }

    latency_ms = v["network"]["latency_ms"]
    bandwidth = v["network"]["bandwidth_gb_s"]
    protocol_factor = v["network"]["protocol_factor"]
    compute_ms = v["compute_time_ms"]
    bytes_by_cat = base["bytes_by_category"]
    msgs_by_cat = base["messages_by_category"]
    grad_raw = bytes_by_cat["dp"] + bytes_by_cat["zero"]
    act_raw = bytes_by_cat["tp"] + bytes_by_cat["pp"]
    grad_msgs_base = msgs_by_cat["dp"] + msgs_by_cat["zero"]
    act_msgs_base = msgs_by_cat["tp"] + msgs_by_cat["pp"]

    g = grad_accum
    base_window_bytes = g * (grad_raw + act_raw)
    base_window_msgs = g * (grad_msgs_base + act_msgs_base)
    base_window_compute = g * compute_ms
    base_window_comm = g * base["comm_time_ms"]
    base_window_exposed = base_window_comm
    base_window_total = base_window_compute + base_window_exposed
    base_effective = base_window_total / g

    grad_bytes_opt = grad_raw * compression
    act_bytes_opt = g * act_raw
    bytes_opt = grad_bytes_opt + act_bytes_opt
    grad_msgs_opt = 0 if grad_bytes_opt <= 0 else max(1, math.ceil(grad_bytes_opt / bucket_bytes))
    act_msgs_opt = g * act_msgs_base
    msgs_opt = grad_msgs_opt + act_msgs_opt
    comm_time_opt = msgs_opt * latency_ms + bytes_opt * protocol_factor / (bandwidth * 1e9) * 1000.0
    compute_opt = g * compute_ms
    overlap_ms = overlap * compute_opt
    exposed_opt = max(0.0, comm_time_opt - overlap_ms)
    total_opt = compute_opt + exposed_opt
    effective_opt = total_opt / g

    def _ratio(base_val: float, opt_val: float) -> float:
        if base_val <= 0:
            return 0.0
        return round(1.0 - opt_val / base_val, 4)

    costs = [
        {
            "name": "overlap",
            "cost": "重叠比例越高越依赖计算/通信依赖与带宽竞争；能藏的量有上限，反向尾部通信藏不住",
            "limit": "overlap_fraction 在 [0, 1]；exposed_time_ms = max(0, comm_time_ms - overlap_fraction × compute_ms)",
        },
        {
            "name": "grad_accum",
            "cost": "更新频率降低、全局批变大（回链基础册第 39 章 / C0 小批量噪声）；激活通信不摊薄",
            "limit": f"窗口按 g={g} 个 micro-batch 对齐比较",
        },
        {
            "name": "compression",
            "cost": "数值误差与收敛风险（回链 C0 数值稳定）；本模型不模拟真实收敛，只缩梯度字节（激活字节不缩）",
            "limit": f"compression_ratio={compression}；只缩梯度字节、不缩激活字节、不缩延迟",
        },
        {
            "name": "bucket",
            "cost": "峰值显存增加（桶越大越占显存）、首桶延迟；只减消息条数不缩字节",
            "limit": f"bucket_bytes={bucket_bytes}；梯度消息数 {grad_msgs_opt}",
        },
    ]

    return {
        "status": "ok",
        "base_parallel": base["parallel"],
        "baseline": {
            "window_micro_batches": g,
            "bytes": base_window_bytes,
            "messages": base_window_msgs,
            "comm_time_ms": round(base_window_comm, 4),
            "compute_ms": round(base_window_compute, 4),
            "exposed_time_ms": round(base_window_exposed, 4),
            "exposed_ratio": round(base_window_exposed / base_window_total, 4) if base_window_total > 0 else 0.0,
            "total_window_ms": round(base_window_total, 4),
            "effective_step_time_ms": round(base_effective, 4),
            "overlap_fraction": 0.0,
        },
        "optimized": {
            "window_micro_batches": g,
            "bytes": bytes_opt,
            "gradient_bytes": grad_bytes_opt,
            "activation_bytes": act_bytes_opt,
            "messages": msgs_opt,
            "gradient_messages": grad_msgs_opt,
            "activation_messages": act_msgs_opt,
            "comm_time_ms": round(comm_time_opt, 4),
            "compute_ms": round(compute_opt, 4),
            "overlap_ms": round(overlap_ms, 4),
            "exposed_time_ms": round(exposed_opt, 4),
            "exposed_ratio": round(exposed_opt / total_opt, 4) if total_opt > 0 else 0.0,
            "total_window_ms": round(total_opt, 4),
            "effective_step_time_ms": round(effective_opt, 4),
            "optimizations": {
                "overlap_fraction": overlap,
                "grad_accum": g,
                "compression_ratio": compression,
                "bucket_bytes": bucket_bytes,
            },
        },
        "delta": {
            "bytes_reduction_ratio": _ratio(base_window_bytes, bytes_opt),
            "comm_time_reduction_ratio": _ratio(base_window_comm, comm_time_opt),
            "exposed_time_reduction_ratio": _ratio(base_window_exposed, exposed_opt),
            "effective_step_time_reduction_ratio": _ratio(base_effective, effective_opt),
        },
        "costs": costs,
        "limits": LIMITS,
        "estimated": True,
        "model_kind": "paper_comm_opt_model",
        "not_real_cluster": True,
        "assumptions": comm_cost.ASSUMPTIONS + ASSUMPTIONS_EXTRA,
        "unverified": comm_cost.UNVERIFIED,
        "failed": [],
        "warnings": [],
    }
