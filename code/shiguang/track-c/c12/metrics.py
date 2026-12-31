"""C12 benchmark 指标汇总器：分位数、吞吐、并发、GPU 利用率与 SLO 判定。

口径：
- 输入 samples：每个元素含 request_id、ttft_s、tpot_s、output_tokens、latency_s、queue_s、success、timeout；
- 校验：success 的样本 output_tokens ≥ 1；timeout=true 的样本 success 必须为 false；
  tpot_s 仅对 success 且 output_tokens>1 才有意义；ttft_s/latency_s/queue_s 非负；queue_s ≤ ttft_s；
  样本 request_id 唯一；timeout 与 success 互斥；
- 延迟分位数只用 success=true 且非 timeout 的样本；失败/超时样本单独计数、进率指标，不进延迟分位数；
- 计数互斥：n_success（success 且非 timeout）、n_timeout（timeout 且非 success）、n_fail（非 success 且非 timeout）、n_invalid（success 与 timeout 同真的异常样本，正常应为 0）；fail 分支只返回计数与 failed，不输出分位数/率；
- 吞吐 = 成功样本 output_tokens 之和 / (window_s 或 max(latency_s) 若 window_s 未给)；
- 并发 = concurrency_samples 的均值/最大（显式给采样列表，不给则用 success 样本数占位？——必须显式）；
- GPU 利用率 = gpu_util_samples 的均值/P95（显式给采样列表）；
- SLO：metrics.slo 给出 ttft_p95_s、tpot_p95_s、latency_p95_s、success_rate_min、timeout_rate_max、gpu_util_max（可只给部分）；
  超标写 slo_violations，slo_pass = 无 violation；有效数据 SLO 不达标时 status 仍为 ok（不是夹具缺陷）；
- 最近秩分位数；全部为构造夹具汇总（estimated=true, model_kind=benchmark_summary, not_real_engine=true），
  不是真机 benchmark。
"""

from __future__ import annotations

from stats_util import mean, nearest_rank

ASSUMPTIONS = [
    "样本来自构造测试夹具；不是任何真实推理引擎或 GPU 的 benchmark 读数。",
    "延迟分位数（TTFT/TPOT/latency）只用 success=true 且非 timeout 的样本；失败/超时单独计数并进率指标。",
    "计数互斥：n_success/n_timeout/n_fail/n_invalid；success 与 timeout 同真记 n_invalid，fail 分支不输出分位数与率。",
    "吞吐 = 成功样本 output_tokens 之和 / window_s；并发与 GPU 利用率用显式传入的采样列表。",
    "分位数用最近秩口径（nearest-rank），P50/P95/P99 由排好序的有效样本取位。",
    "SLO 阈值全部显式传入；有效数据 SLO 不达标时 status 仍为 ok，slo_pass=false 并写 slo_violations。",
]
UNVERIFIED = [
    "真实服务端的分位数、吞吐、并发、GPU 利用率与 SLO 判定（未验证）。",
    "真实采样窗口、负载分布与排队行为（未验证）。",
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


def _int(value, name: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def _validate_samples(raw) -> tuple[list[dict], list[str]]:
    if not isinstance(raw, list) or not raw:
        raise ValueError("samples must be a non-empty list")
    failed: list[str] = []
    out: list[dict] = []
    seen: set[str] = set()
    for idx, s in enumerate(raw):
        if not isinstance(s, dict):
            raise ValueError("each sample must be an object")
        for key in ("request_id", "ttft_s", "tpot_s", "output_tokens", "latency_s", "queue_s", "success", "timeout"):
            if key not in s:
                raise ValueError(f"missing sample key: {key} (index {idx})")
        rid = s["request_id"]
        if not isinstance(rid, str) or not rid:
            raise ValueError("request_id must be a non-empty string")
        if rid in seen:
            failed.append(f"duplicate_request_id:{rid}")
        seen.add(rid)
        success = s["success"]
        timeout = s["timeout"]
        if not isinstance(success, bool) or not isinstance(timeout, bool):
            raise ValueError(f"success/timeout must be bool (index {idx})")
        ttft = _num(s["ttft_s"], f"samples[{idx}].ttft_s", minimum=0)
        tpot = _num(s["tpot_s"], f"samples[{idx}].tpot_s", minimum=0)
        latency = _num(s["latency_s"], f"samples[{idx}].latency_s", minimum=0)
        queue = _num(s["queue_s"], f"samples[{idx}].queue_s", minimum=0)
        tokens = _int(s["output_tokens"], f"samples[{idx}].output_tokens", minimum=0)
        if success and timeout:
            failed.append(f"success_and_timeout_both_true:{rid}")
        if success and tokens < 1:
            failed.append(f"success_without_output_tokens:{rid}")
        if not success and tokens < 0:
            failed.append(f"negative_output_tokens:{rid}")
        if queue > ttft + 1e-9:
            failed.append(f"queue_exceeds_ttft:{rid}")
        if success and latency + 1e-9 < ttft:
            failed.append(f"latency_less_than_ttft:{rid}")
        out.append(
            {
                "request_id": rid,
                "ttft_s": ttft,
                "tpot_s": tpot,
                "output_tokens": tokens,
                "latency_s": latency,
                "queue_s": queue,
                "success": success,
                "timeout": timeout,
            }
        )
    return out, failed


def run(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in ("samples", "concurrency_samples", "gpu_util_samples", "slo"):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    samples, failed = _validate_samples(cfg["samples"])
    warnings: list[str] = []
    conc = cfg["concurrency_samples"]
    gpu = cfg["gpu_util_samples"]
    if not isinstance(conc, list) or not conc:
        raise ValueError("concurrency_samples must be a non-empty list")
    if not isinstance(gpu, list) or not gpu:
        raise ValueError("gpu_util_samples must be a non-empty list")
    conc_vals = [_num(x, "concurrency_samples[]", minimum=0) for x in conc]
    gpu_vals = [_num(x, "gpu_util_samples[]", minimum=0) for x in gpu]
    for x in gpu_vals:
        if x > 100:
            failed.append("gpu_util_out_of_range")
            break
    slo = cfg["slo"]
    if not isinstance(slo, dict):
        raise ValueError("slo must be an object")
    window_s = None
    if "window_s" in cfg:
        window_s = _num(cfg["window_s"], "window_s", exclusive_min=0)
    slo_allowed = {
        "ttft_p95_s",
        "tpot_p95_s",
        "latency_p95_s",
        "success_rate_min",
        "timeout_rate_max",
        "gpu_util_max",
    }
    for key in slo:
        if key not in slo_allowed:
            raise ValueError(f"unknown slo key: {key}")
    slo_vals = {k: _num(v, f"slo.{k}", minimum=0) for k, v in slo.items()}

    ok = [s for s in samples if s["success"] and not s["timeout"]]
    n = len(samples)
    n_success = len(ok)
    n_timeout = sum(1 for s in samples if s["timeout"] and not s["success"])
    n_fail = sum(1 for s in samples if not s["success"] and not s["timeout"])
    n_invalid = n - n_success - n_timeout - n_fail
    success_rate = n_success / n if n > 0 else 0.0
    timeout_rate = n_timeout / n if n > 0 else 0.0
    ttfts = [s["ttft_s"] for s in ok]
    tpots = [s["tpot_s"] for s in ok]
    lats = [s["latency_s"] for s in ok]

    def _pct(vals: list[float]) -> dict:
        if not vals:
            return {"p50": 0.0, "p95": 0.0, "p99": 0.0}
        return {
            "p50": round(nearest_rank(vals, 50), 4),
            "p95": round(nearest_rank(vals, 95), 4),
            "p99": round(nearest_rank(vals, 99), 4),
        }

    total_out = sum(s["output_tokens"] for s in ok)
    if window_s is None:
        window_s = max((s["latency_s"] for s in ok), default=0.0)
    throughput = total_out / window_s if window_s > 0 else 0.0
    concurrency_mean = round(mean(conc_vals), 4)
    concurrency_max = round(max(conc_vals), 4)
    gpu_mean = round(mean(gpu_vals), 4)
    gpu_p95 = round(nearest_rank(gpu_vals, 95), 4)

    ttft_p = _pct(ttfts)
    tpot_p = _pct(tpots)
    latency_p = _pct(lats)

    violations: list[str] = []
    if "ttft_p95_s" in slo_vals and ttft_p["p95"] > slo_vals["ttft_p95_s"] + 1e-9:
        violations.append("ttft_p95_s")
    if "tpot_p95_s" in slo_vals and tpot_p["p95"] > slo_vals["tpot_p95_s"] + 1e-9:
        violations.append("tpot_p95_s")
    if "latency_p95_s" in slo_vals and latency_p["p95"] > slo_vals["latency_p95_s"] + 1e-9:
        violations.append("latency_p95_s")
    if "success_rate_min" in slo_vals and success_rate + 1e-9 < slo_vals["success_rate_min"]:
        violations.append("success_rate_min")
    if "timeout_rate_max" in slo_vals and timeout_rate > slo_vals["timeout_rate_max"] + 1e-9:
        violations.append("timeout_rate_max")
    if "gpu_util_max" in slo_vals and gpu_p95 > slo_vals["gpu_util_max"] + 1e-9:
        violations.append("gpu_util_max")

    if failed:
        return {
            "status": "fail",
            "n": n,
            "n_success": n_success,
            "n_timeout": n_timeout,
            "n_fail": n_fail,
            "n_invalid": n_invalid,
            "slo_pass": False,
            "slo_violations": violations,
            "estimated": True,
            "model_kind": "benchmark_summary",
            "not_real_engine": True,
            "assumptions": ASSUMPTIONS,
            "unverified": UNVERIFIED,
            "failed": failed,
            "warnings": warnings,
        }

    return {
        "status": "ok",
        "n": n,
        "n_success": n_success,
        "n_fail": n_fail,
        "n_timeout": n_timeout,
        "n_invalid": n_invalid,
        "success_rate": round(success_rate, 4),
        "timeout_rate": round(timeout_rate, 4),
        "ttft_p50_s": ttft_p["p50"],
        "ttft_p95_s": ttft_p["p95"],
        "ttft_p99_s": ttft_p["p99"],
        "tpot_p50_s": tpot_p["p50"],
        "tpot_p95_s": tpot_p["p95"],
        "tpot_p99_s": tpot_p["p99"],
        "latency_p50_s": latency_p["p50"],
        "latency_p95_s": latency_p["p95"],
        "latency_p99_s": latency_p["p99"],
        "throughput_tokens_per_s": round(throughput, 4),
        "concurrency_mean": concurrency_mean,
        "concurrency_max": concurrency_max,
        "gpu_util_mean": gpu_mean,
        "gpu_util_p95": gpu_p95,
        "slo_pass": not violations,
        "slo_violations": violations,
        "window_s": round(window_s, 4),
        "estimated": True,
        "model_kind": "benchmark_summary",
        "not_real_engine": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
