"""C11 训练效率拆解与纸面模型：迭代时间、吞吐、扩展效率、MFU 与瓶颈诊断。

口径：
- components_ms 六项：compute / exposed_comm / data_io / sync_straggler / bubble / checkpoint_amortized；
- T_iter = 六项之和；若配置给了 t_iter_ms 且与和不一致（>1e-6）判 fail（time_breakdown_sum_mismatch）；
- throughput_global = tokens_per_step / (T_iter / 1000)；per_gpu = global / gpus；
- 扩展效率：
  - strong（固定全局批）：S = baseline_single_time_ms / T_iter，E = S / gpus；
  - weak（固定每卡批）：总工作量随卡数放大，S = gpus × baseline_single_time_ms / T_iter，E = baseline_single_time_ms / T_iter；
- MFU = (throughput_global × flops_per_token) / peak_flops，flops_per_token = flops_per_token_factor × model_params；
  flops_per_token_factor 必须显式给出（粗估：每 token 6P、总 6PD，P 为参数量、D 为 token 数）；peak_flops 是整集群聚合峰值（= 单卡峰值 × 卡数），
  为构造假设值，不是单卡峰值、不是任何真实卡型的实测或榜单值。
全部为纸面估算（estimated=true, model_kind=paper_efficiency_model, not_real_cluster=true）；
不测真实 GPU、不写具体卡型号峰值或榜单。
"""

from __future__ import annotations

COMPONENT_KEYS = (
    "compute",
    "exposed_comm",
    "data_io",
    "sync_straggler",
    "bubble",
    "checkpoint_amortized",
)

ASSUMPTIONS = [
    "迭代时间 T_iter = compute + exposed_comm + data_io + sync_straggler + bubble + checkpoint_amortized（毫秒）。",
    "吞吐 = tokens_per_step / (T_iter / 1000)（tokens/s）；每卡吞吐 = 全局吞吐 / gpus。",
    "strong 扩展（固定全局批）：S = baseline_single_time_ms / T_iter，E = S / gpus。",
    "weak 扩展（固定每卡批）：S = gpus × baseline_single_time_ms / T_iter，E = baseline_single_time_ms / T_iter。",
    "MFU = throughput_global × flops_per_token / peak_flops；flops_per_token = flops_per_token_factor × model_params"
    "（粗估忽略项：重计算、注意力 seq² 项、优化器额外开销与通信计算）。",
    "peak_flops 是整集群聚合峰值（= 单卡峰值 × 卡数）的显式构造假设值，不是单卡峰值、不是任何真实卡型的实测或榜单值；"
    "若只给单卡峰值，应先乘 gpus 再相除，否则 MFU 会被高估 gpus 倍。",
    "诊断只按当前拆解的最大分量与次大项给出候选方向，不替读者下唯一结论。",
]
UNVERIFIED = [
    "真实 GPU 的峰值算力与实际可达 MFU（未验证）。",
    "真实训练运行的迭代时间拆解与扩展效率曲线（未验证）。",
]
DIAGNOSIS_HINTS = {
    "compute": "先看算子利用与精度：是否开混合精度/融合算子、瓶颈是否在算子实现",
    "exposed_comm": "先看通信与计算重叠、梯度分桶、梯度累积摊薄通信（§3）",
    "data_io": "先看数据加载与存储带宽：预取、打包、缓存、数据并行读取",
    "sync_straggler": "先看慢节点/不均衡：检测与隔离、检查负载与同步点",
    "bubble": "先看流水线阶段数与 micro-batch 数是否足够填满流水线（回链 C7）",
    "checkpoint_amortized": "先看 checkpoint 间隔与同步/异步、保存耗时是否摊薄（§4–§5）",
}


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


def validate_config(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in (
        "components_ms",
        "tokens_per_step",
        "gpus",
        "scaling_mode",
        "baseline_single_time_ms",
        "model_params",
        "flops_per_token_factor",
        "peak_flops",
    ):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    comps_raw = cfg["components_ms"]
    if not isinstance(comps_raw, dict):
        raise ValueError("components_ms must be an object")
    comps: dict[str, float] = {}
    for key in COMPONENT_KEYS:
        if key not in comps_raw:
            raise ValueError(f"missing components_ms.{key}")
        comps[key] = _num(comps_raw[key], f"components_ms.{key}", minimum=0)
    t_iter_ms = None
    if "t_iter_ms" in cfg:
        t_iter_ms = _num(cfg["t_iter_ms"], "t_iter_ms", minimum=0)
    tokens_per_step = _num(cfg["tokens_per_step"], "tokens_per_step", exclusive_min=0)
    gpus = _int(cfg["gpus"], "gpus")
    scaling_mode = cfg["scaling_mode"]
    if scaling_mode not in ("strong", "weak"):
        raise ValueError("scaling_mode must be 'strong' or 'weak'")
    baseline = _num(cfg["baseline_single_time_ms"], "baseline_single_time_ms", exclusive_min=0)
    model_params = _num(cfg["model_params"], "model_params", exclusive_min=0)
    factor = _num(cfg["flops_per_token_factor"], "flops_per_token_factor", exclusive_min=0)
    peak_flops = _num(cfg["peak_flops"], "peak_flops", exclusive_min=0)
    return {
        "components_ms": comps,
        "t_iter_ms": t_iter_ms,
        "tokens_per_step": tokens_per_step,
        "gpus": gpus,
        "scaling_mode": scaling_mode,
        "baseline_single_time_ms": baseline,
        "model_params": model_params,
        "flops_per_token_factor": factor,
        "peak_flops": peak_flops,
    }


def run(cfg) -> dict:
    v = validate_config(cfg)
    comps = v["components_ms"]
    t_iter = sum(comps.values())
    failed: list[str] = []
    warnings: list[str] = []
    if v["t_iter_ms"] is not None and abs(t_iter - v["t_iter_ms"]) > 1e-6:
        failed.append("time_breakdown_sum_mismatch")
    if t_iter <= 0:
        failed.append("t_iter_non_positive")

    if t_iter > 0:
        throughput_global = v["tokens_per_step"] / (t_iter / 1000.0)
    else:
        throughput_global = 0.0
    per_gpu = throughput_global / v["gpus"]
    speedup = 0.0
    scaling_efficiency = 0.0
    if t_iter > 0:
        if v["scaling_mode"] == "strong":
            speedup = v["baseline_single_time_ms"] / t_iter
            scaling_efficiency = speedup / v["gpus"]
        else:
            speedup = v["gpus"] * v["baseline_single_time_ms"] / t_iter
            scaling_efficiency = v["baseline_single_time_ms"] / t_iter
    flops_per_token = v["flops_per_token_factor"] * v["model_params"]
    achieved_flops = throughput_global * flops_per_token if throughput_global > 0 else 0.0
    mfu = achieved_flops / v["peak_flops"] if v["peak_flops"] > 0 else 0.0
    if mfu > 1.0:
        warnings.append("mfu_exceeds_one_check_peak_flops_or_workload")

    ranked = sorted(comps.items(), key=lambda kv: (-kv[1], kv[0]))
    largest_name, largest_ms = ranked[0]
    second_name, second_ms = ranked[1]
    breakdown = {k: round(comps[k], 4) for k in COMPONENT_KEYS}
    ratio = {k: round(comps[k] / t_iter, 4) if t_iter > 0 else 0.0 for k in COMPONENT_KEYS}

    return {
        "status": "ok" if not failed else "fail",
        "iteration_breakdown": breakdown,
        "breakdown_ratio": ratio,
        "T_iter_ms": round(t_iter, 4),
        "throughput_global_tokens_per_s": round(throughput_global, 4),
        "throughput_per_gpu_tokens_per_s": round(per_gpu, 4),
        "gpus": v["gpus"],
        "scaling_mode": v["scaling_mode"],
        "speedup": round(speedup, 4),
        "scaling_efficiency": round(scaling_efficiency, 4),
        "baseline_single_time_ms": v["baseline_single_time_ms"],
        "mfu": round(mfu, 4),
        "achieved_flops": round(achieved_flops, 4),
        "peak_flops": v["peak_flops"],
        "peak_flops_scope": "cluster_total",
        "flops_per_token": round(flops_per_token, 4),
        "flops_per_token_factor": v["flops_per_token_factor"],
        "model_params": v["model_params"],
        "diagnosis": {
            "largest_component": largest_name,
            "largest_ms": round(largest_ms, 4),
            "largest_ratio": round(largest_ms / t_iter, 4) if t_iter > 0 else 0.0,
            "largest_hint": DIAGNOSIS_HINTS[largest_name],
            "second_component": second_name,
            "second_ms": round(second_ms, 4),
            "second_hint": DIAGNOSIS_HINTS[second_name],
            "method": "按时间拆解最大分量给候选方向；一次只改一个变量对照基线，不替读者下唯一结论。",
        },
        "estimated": True,
        "model_kind": "paper_efficiency_model",
        "not_real_cluster": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
