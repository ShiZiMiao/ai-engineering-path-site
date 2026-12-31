"""C12 纸面推理 Tensor Parallelism（TP）模型：单卡显存、通信占比与吞吐扩展。

口径：
- TP 度 tp_size（2 的幂或任意 1..max_tp），权重与 KV 按 tp_size 均分到多卡；
- weight_bytes = model_params × param_bytes；每卡权重 = weight_bytes / tp_size；
- KV 字节 = 2 × kv_layers × kv_heads × head_dim × context_tokens × batch × kv_bytes × gkv_ratio；
  每卡 KV = kv_bytes_total / min(tp_size, kv_heads)（KV 头数不被 TP 整除时按头数上限，至少 1）；
- 每卡每步计算时间 compute_per_gpu_ms = compute_total_ms / tp_size；
- 每卡每层通信：TP 段内 All-Reduce（前后向各 2 次，共 tp_allreduce_per_layer × layers 次），
  单条消息时间用 α-β 简化模型：latency_ms + bytes / (bandwidth_gb_s×1e9) × 1000；
  消息字节 = hidden × tokens_per_step × activation_bytes × ring_factor(tp_size)
  （ring_factor = (N−1)/N 的 2 倍，N 为 TP 组内卡数；tp_size=1 时为 0）；
- comm_per_step_ms = tp_allreduce_per_layer × layers × (latency_ms + msg_bytes 项)；
- step_time_ms = compute_per_gpu_ms + comm_per_step_ms；
- throughput_tokens_per_s = tokens_per_step / (step_time_ms / 1000)（tokens_per_step 是 TP 组一次前向处理的全局 token 数，不再乘 tp_size）；
- scaling_vs_tp1 = throughput(tp) / throughput(1)；comm_ratio = comm_per_step_ms / step_time_ms；
- 全部为纸面模型（estimated=true, model_kind=paper_tp_model, not_real_engine=true），
  不测真机吞吐、不写具体 GPU 型号峰值或榜单。
"""

from __future__ import annotations

ASSUMPTIONS = [
    "权重字节 = model_params × param_bytes，按 tp_size 均分到每卡；忽略副本/元数据。",
    "KV 字节 = 2 × kv_layers × kv_heads × head_dim × context_tokens × batch × kv_bytes × gkv_ratio；"
    "每卡按 min(tp_size, kv_heads) 均分。",
    "每卡每步计算时间 = compute_total_ms / tp_size（理想均分，忽略小矩阵效率与负载不均）。",
    "每卡每步 TP 通信 = tp_allreduce_per_layer × layers 次 All-Reduce；单条时间 = latency_ms + bytes/(bandwidth_gb_s×1e9)×1000；"
    "消息字节 = hidden × tokens_per_step × activation_bytes × ring_factor(tp_size)，ring_factor = 2(N−1)/N（N 为 TP 组内卡数，tp=1 时为 0）。",
    "step_time_ms = compute_per_gpu_ms + comm_per_step_ms；忽略重叠、KV 读取带宽、调度与排队。",
    "吞吐 = tokens_per_step / (step_time_ms/1000)（tokens_per_step 是 TP 组一次前向处理的全局 token 数）；扩展 = throughput(tp) / throughput(1)；通信占比 = comm / step。",
    "tp_size=1 为基线；infeasible 情况（tp_size 非 2 的幂、tp_size < 1、tp 度超过 max_tp、kv_heads 与 tp 不整除）按交付口径处理。",
    "真实多卡推理还受互联拓扑、batching、负载不均与显存容量限制；本章只给纸面模型与风险地图。",
]
UNVERIFIED = [
    "真实 GPU 上的推理 TP 通信、扩展曲线与吞吐（未验证）。",
    "真实互联拓扑与多卡推理引擎的调度行为（未验证）。",
]


def _num(value, name: str, *, minimum: float | None = None, exclusive_min: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    out = float(value)
    if minimum is not None and out < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if exclusive_min is not None and out <= exclusive_min:
        raise ValueError(f"{name} must be > {exclusive_min}")
    return out


def _int(value, name: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def _is_power_of_two(n: int) -> bool:
    return n > 0 and (n & (n - 1)) == 0


def ring_factor(group_size: int) -> float:
    """All-Reduce 每卡相对张量字节的 send/recv 因子：2(N−1)/N；N<2 时为 0。"""
    if isinstance(group_size, bool) or not isinstance(group_size, int) or group_size < 1:
        raise ValueError("group_size must be a positive int")
    if group_size == 1:
        return 0.0
    return 2.0 * (group_size - 1) / group_size


def message_time_ms(bytes_: float, bandwidth_gb_s: float, latency_ms: float) -> float:
    """α-β 简化消息时间（毫秒）。"""
    if bytes_ < 0 or bandwidth_gb_s <= 0 or latency_ms < 0:
        raise ValueError("invalid message time arguments")
    return latency_ms + bytes_ / (bandwidth_gb_s * 1e9) * 1000.0


def _one(v: dict, tp_size: int) -> dict:
    weight_bytes = v["model_params"] * v["param_bytes"]
    kv_bytes_total = (
        2.0
        * v["kv_layers"]
        * v["kv_heads"]
        * v["head_dim"]
        * v["context_tokens"]
        * v["batch"]
        * v["kv_bytes"]
        * v["gkv_ratio"]
    )
    shard = min(tp_size, v["kv_heads"])
    weight_per_gpu = weight_bytes / tp_size
    kv_per_gpu = kv_bytes_total / shard
    compute_per_gpu = v["compute_total_ms"] / tp_size
    rf = ring_factor(tp_size)
    msg_bytes = v["hidden"] * v["tokens_per_step"] * v["activation_bytes"] * rf
    per_msg_ms = message_time_ms(msg_bytes, v["bandwidth_gb_s"], v["latency_ms"])
    comm_ms = 0.0 if tp_size == 1 else v["tp_allreduce_per_layer"] * v["layers"] * per_msg_ms
    step_ms = compute_per_gpu + comm_ms
    throughput = (v["tokens_per_step"] / (step_ms / 1000.0)) if step_ms > 0 else 0.0
    comm_ratio = comm_ms / step_ms if step_ms > 0 else 0.0
    return {
        "tp_size": tp_size,
        "weight_bytes_per_gpu": round(weight_per_gpu, 4),
        "kv_bytes_per_gpu": round(kv_per_gpu, 4),
        "compute_per_gpu_ms": round(compute_per_gpu, 4),
        "comm_per_step_ms": round(comm_ms, 4),
        "step_time_ms": round(step_ms, 4),
        "throughput_tokens_per_s": round(throughput, 4),
        "comm_ratio": round(comm_ratio, 4),
    }


def run(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in (
        "tp_size",
        "model_params",
        "param_bytes",
        "kv_layers",
        "kv_heads",
        "head_dim",
        "context_tokens",
        "batch",
        "kv_bytes",
        "gkv_ratio",
        "hidden",
        "tokens_per_step",
        "activation_bytes",
        "layers",
        "tp_allreduce_per_layer",
        "compute_total_ms",
        "bandwidth_gb_s",
        "latency_ms",
    ):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    tp_size = _int(cfg["tp_size"], "tp_size")
    v = {
        "model_params": _num(cfg["model_params"], "model_params", exclusive_min=0),
        "param_bytes": _num(cfg["param_bytes"], "param_bytes", exclusive_min=0),
        "kv_layers": _int(cfg["kv_layers"], "kv_layers"),
        "kv_heads": _int(cfg["kv_heads"], "kv_heads"),
        "head_dim": _int(cfg["head_dim"], "head_dim"),
        "context_tokens": _int(cfg["context_tokens"], "context_tokens"),
        "batch": _int(cfg["batch"], "batch"),
        "kv_bytes": _num(cfg["kv_bytes"], "kv_bytes", exclusive_min=0),
        "gkv_ratio": _num(cfg["gkv_ratio"], "gkv_ratio", exclusive_min=0),
        "hidden": _int(cfg["hidden"], "hidden"),
        "tokens_per_step": _int(cfg["tokens_per_step"], "tokens_per_step"),
        "activation_bytes": _num(cfg["activation_bytes"], "activation_bytes", exclusive_min=0),
        "layers": _int(cfg["layers"], "layers"),
        "tp_allreduce_per_layer": _int(cfg["tp_allreduce_per_layer"], "tp_allreduce_per_layer", minimum=0),
        "compute_total_ms": _num(cfg["compute_total_ms"], "compute_total_ms", exclusive_min=0),
        "bandwidth_gb_s": _num(cfg["bandwidth_gb_s"], "bandwidth_gb_s", exclusive_min=0),
        "latency_ms": _num(cfg["latency_ms"], "latency_ms", minimum=0),
    }
    failed: list[str] = []
    warnings: list[str] = []
    if not _is_power_of_two(tp_size):
        failed.append("tp_size_not_power_of_two")
    if v["kv_heads"] % tp_size != 0:
        failed.append("kv_heads_not_divisible_by_tp")
    if tp_size > v["kv_heads"]:
        failed.append("tp_exceeds_kv_heads")
    base = _one(v, 1)
    cur = _one(v, tp_size) if not failed else _one(v, max(1, tp_size))
    scaling = (
        cur["throughput_tokens_per_s"] / base["throughput_tokens_per_s"] if base["throughput_tokens_per_s"] > 0 else 0.0
    )
    if scaling > tp_size + 1e-9:
        warnings.append("scaling_exceeds_tp_unexpected")
    return {
        "status": "ok" if not failed else "fail",
        "tp_size": tp_size,
        "weight_bytes_per_gpu": cur["weight_bytes_per_gpu"],
        "kv_bytes_per_gpu": cur["kv_bytes_per_gpu"],
        "compute_per_gpu_ms": cur["compute_per_gpu_ms"],
        "comm_per_step_ms": cur["comm_per_step_ms"],
        "step_time_ms": cur["step_time_ms"],
        "throughput_tokens_per_s": cur["throughput_tokens_per_s"],
        "throughput_tokens_per_s_tp1": base["throughput_tokens_per_s"],
        "scaling_vs_tp1": round(scaling, 4),
        "comm_ratio": cur["comm_ratio"],
        "estimated": True,
        "model_kind": "paper_tp_model",
        "not_real_engine": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
