"""C11 通信量/时间纸面模型：集合通信字节、α-β 简化时间、通信占比与暴露通信。

只用 Python 3.12 标准库；CPU-only、离线；不调用 NCCL、不联网、不测真实集群。
所有公式与系数写在 assumptions；输出 estimated=true、not_real_cluster=true；
不是 NCCL 实测，也不是任何真实集群的性能结论。
通信占比 = 暴露通信 / 迭代时间；comm 子命令未计重叠，故 comm_ratio 与 exposed_ratio 相等。
"""

from __future__ import annotations

REQUIRED_KEYS = ("parallel", "model", "network", "compute", "micro_batches", "tp_allreduce_per_layer", "world_size")

ASSUMPTIONS = [
    "十进制 GB：1 GB = 10^9 字节；带宽单位 GB/s，延迟单位 ms。",
    "Ring All-Reduce 每卡发送/接收字节 = 2(N-1)/N × S；Reduce-Scatter 与 All-Gather 各约 (N-1)/N × S。",
    "消息时间用简化 α-β 模型：latency_ms + 字节 × protocol_factor / (bandwidth_gb_s × 10^9) × 1000。",
    "DP 梯度通信按每层一条消息计（messages = layers）；ZeRO stage 1/2 与 DP 同字节，"
    "但多一轮更新/通信（messages = 2×layers）；stage 3 用梯度 reduce-scatter + all-gather（2 次）"
    "加参数 all-gather（1 次），共 3×(N-1)/N·S、messages = 3×layers。",
    "TP 每层前后向各 2 次激活 All-Reduce（共 4 次，对应配置 tp_allreduce_per_layer=4），"
    "张量大小 = micro_batch × seq_len × hidden × activation_bytes；"
    "PP 层间点对点为 2 × micro_batches 条激活消息（pp=1 时为 0）。",
    "本模型不含拓扑细分、拥塞、重传、NCCL 算法差异与通信重叠；暴露通信在本子命令按未重叠（overlap=0）计。",
    "通信占比统一定义为 暴露通信 / 迭代时间；本子命令未计重叠，故 comm_ratio（总通信时间 / (compute+comm)）"
    "与 exposed_ratio（暴露通信 / (compute+exposed_comm)）数值相等，§3 引入重叠后只以 exposed_ratio 口径为准。",
]
UNVERIFIED = [
    "真实集群上的 NCCL 实际通信时间与拓扑表现（未验证）。",
    "真实并行配置的端到端吞吐与扩展效率（未验证）。",
]


def ring_allreduce_bytes(group_size: int, size_bytes: float) -> float:
    """Ring All-Reduce 每卡发送/接收字节：2(N-1)/N × S；N<2 时为 0。"""
    if group_size < 2:
        return 0.0
    return 2.0 * (group_size - 1) / group_size * size_bytes


def reduce_scatter_bytes(group_size: int, size_bytes: float) -> float:
    """Reduce-Scatter / All-Gather 每卡字节：约 (N-1)/N × S；N<2 时为 0。"""
    if group_size < 2:
        return 0.0
    return (group_size - 1) / group_size * size_bytes


def message_time_ms(size_bytes: float, bandwidth_gb_s: float, latency_ms: float, protocol_factor: float = 1.0) -> float:
    """单次消息的简化 α-β 时间：latency + 字节 × protocol_factor / 带宽。"""
    return latency_ms + size_bytes * protocol_factor / (bandwidth_gb_s * 1e9) * 1000.0


def _require_number(value, name: str, *, minimum: float | None = None, exclusive_min: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    out = float(value)
    if minimum is not None and out < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if exclusive_min is not None and out <= exclusive_min:
        raise ValueError(f"{name} must be > {exclusive_min}")
    return out


def _require_int(value, name: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def _require_keys(obj, keys, prefix: str) -> None:
    if not isinstance(obj, dict):
        raise ValueError(f"{prefix} must be an object")
    for key in keys:
        if key not in obj:
            raise ValueError(f"missing {prefix}.{key}")


def validate_config(cfg) -> dict:
    """校验并返回规范化后的配置；缺参/非法值抛 ValueError（CLI 退 2）。"""
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in REQUIRED_KEYS:
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    p = cfg["parallel"]
    _require_keys(p, ("dp", "tp", "pp", "zero_stage"), "parallel")
    dp = _require_int(p["dp"], "parallel.dp")
    tp = _require_int(p["tp"], "parallel.tp")
    pp = _require_int(p["pp"], "parallel.pp")
    zero_stage = p["zero_stage"]
    if isinstance(zero_stage, bool) or not isinstance(zero_stage, int) or zero_stage not in (0, 1, 2, 3):
        raise ValueError("parallel.zero_stage must be an int in 0..3")
    world_size = _require_int(cfg["world_size"], "world_size")
    m = cfg["model"]
    _require_keys(
        m,
        (
            "layers",
            "hidden",
            "heads",
            "seq_len",
            "micro_batch",
            "total_params",
            "param_bytes",
            "grad_bytes",
            "activation_bytes",
        ),
        "model",
    )
    model = {
        "layers": _require_int(m["layers"], "model.layers"),
        "hidden": _require_int(m["hidden"], "model.hidden"),
        "heads": _require_int(m["heads"], "model.heads"),
        "seq_len": _require_int(m["seq_len"], "model.seq_len"),
        "micro_batch": _require_int(m["micro_batch"], "model.micro_batch"),
        "total_params": _require_number(m["total_params"], "model.total_params", exclusive_min=0),
        "param_bytes": _require_number(m["param_bytes"], "model.param_bytes", exclusive_min=0),
        "grad_bytes": _require_number(m["grad_bytes"], "model.grad_bytes", exclusive_min=0),
        "activation_bytes": _require_number(m["activation_bytes"], "model.activation_bytes", exclusive_min=0),
    }
    micro_batches = _require_int(cfg["micro_batches"], "micro_batches")
    tp_ops = _require_int(cfg["tp_allreduce_per_layer"], "tp_allreduce_per_layer", minimum=0)
    n = cfg["network"]
    _require_keys(n, ("bandwidth_gb_s", "latency_ms", "protocol_factor"), "network")
    network = {
        "bandwidth_gb_s": _require_number(n["bandwidth_gb_s"], "network.bandwidth_gb_s", exclusive_min=0),
        "latency_ms": _require_number(n["latency_ms"], "network.latency_ms", minimum=0),
        "protocol_factor": _require_number(n["protocol_factor"], "network.protocol_factor", exclusive_min=0),
    }
    c = cfg["compute"]
    _require_keys(c, ("compute_time_ms",), "compute")
    compute_ms = _require_number(c["compute_time_ms"], "compute.compute_time_ms", exclusive_min=0)
    return {
        "dp": dp,
        "tp": tp,
        "pp": pp,
        "zero_stage": zero_stage,
        "world_size": world_size,
        "model": model,
        "micro_batches": micro_batches,
        "tp_allreduce_per_layer": tp_ops,
        "network": network,
        "compute_time_ms": compute_ms,
    }


def compute(cfg) -> dict:
    """计算每步每卡通信量与通信时间；配置缺陷写 failed（status=fail），不改抛错。"""
    v = validate_config(cfg)
    dp, tp, pp = v["dp"], v["tp"], v["pp"]
    zero_stage = v["zero_stage"]
    model = v["model"]
    layers, hidden, heads = model["layers"], model["hidden"], model["heads"]
    seq_len, micro_batch = model["seq_len"], model["micro_batch"]
    total_params = model["total_params"]
    grad_bytes = model["grad_bytes"]
    activation_bytes = model["activation_bytes"]
    bandwidth = v["network"]["bandwidth_gb_s"]
    latency_ms = v["network"]["latency_ms"]
    protocol_factor = v["network"]["protocol_factor"]
    compute_time_ms = v["compute_time_ms"]
    micro_batches = v["micro_batches"]
    tp_ops = v["tp_allreduce_per_layer"]

    failed: list[str] = []
    warnings: list[str] = []
    if dp * tp * pp != v["world_size"]:
        failed.append("world_size_mismatch")
    if zero_stage > 0 and dp <= 1:
        failed.append("zero_without_dp")
    if heads % tp != 0:
        failed.append("tp_not_divisible_heads")
    if tp > heads:
        warnings.append("tp_exceeds_heads")

    s_grad = total_params * grad_bytes
    s_act = float(micro_batch * seq_len * hidden) * activation_bytes

    if dp > 1 and zero_stage in (0, 1, 2):
        dp_bytes = ring_allreduce_bytes(dp, s_grad)
        dp_msgs = layers
    else:
        dp_bytes = 0.0
        dp_msgs = 0
    if dp <= 1 or zero_stage == 0:
        zero_bytes = 0.0
        zero_msgs = 0
    elif zero_stage in (1, 2):
        zero_bytes = 0.0
        zero_msgs = layers
    else:
        zero_bytes = 3.0 * reduce_scatter_bytes(dp, s_grad)
        zero_msgs = 3 * layers
    if tp > 1:
        tp_bytes = tp_ops * layers * ring_allreduce_bytes(tp, s_act)
        tp_msgs = tp_ops * layers
    else:
        tp_bytes = 0.0
        tp_msgs = 0
    if pp > 1:
        pp_bytes = 2.0 * micro_batches * s_act
        pp_msgs = 2 * micro_batches
    else:
        pp_bytes = 0.0
        pp_msgs = 0

    bytes_by_category = {"dp": dp_bytes, "zero": zero_bytes, "tp": tp_bytes, "pp": pp_bytes}
    messages_by_category = {"dp": dp_msgs, "zero": zero_msgs, "tp": tp_msgs, "pp": pp_msgs}

    def _time_ms(nbytes: float, msgs: int) -> float:
        return msgs * latency_ms + nbytes * protocol_factor / (bandwidth * 1e9) * 1000.0

    time_by_category = {k: _time_ms(bytes_by_category[k], messages_by_category[k]) for k in bytes_by_category}
    comm_time_ms = sum(time_by_category.values())
    bytes_total = sum(bytes_by_category.values())
    messages_total = sum(messages_by_category.values())
    total_step_ms = compute_time_ms + comm_time_ms
    comm_ratio = comm_time_ms / total_step_ms if total_step_ms > 0 else 0.0
    exposed_comm_ms = comm_time_ms
    exposed_ratio = exposed_comm_ms / total_step_ms if total_step_ms > 0 else 0.0

    return {
        "status": "ok" if not failed else "fail",
        "parallel": {"dp": dp, "tp": tp, "pp": pp, "zero_stage": zero_stage, "world_size": v["world_size"]},
        "bytes_by_category": bytes_by_category,
        "bytes_total": bytes_total,
        "messages_by_category": messages_by_category,
        "messages_total": messages_total,
        "time_ms_by_category": {k: round(val, 4) for k, val in time_by_category.items()},
        "comm_time_ms": round(comm_time_ms, 4),
        "compute_time_ms": round(compute_time_ms, 4),
        "comm_ratio": round(comm_ratio, 4),
        "exposed_comm_ms": round(exposed_comm_ms, 4),
        "exposed_ratio": round(exposed_ratio, 4),
        "estimated": True,
        "model_kind": "paper_comm_model",
        "not_real_cluster": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
