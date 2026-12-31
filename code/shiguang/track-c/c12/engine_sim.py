"""C12 toy 推理引擎调度模拟器：连续批处理、分块预填充、前缀复用与静态批对照。

口径：
- 每个调度步：① 继续处理已在 prefill 中的请求（分块预填充）；② 按模式准入新请求
  （continuous 每步都可准入；static 只在 running 为空时准入新一批，模拟固定批队头阻塞）；
- max_running_seqs 限制在途请求数（含 prefill 未完成的请求）；max_batch_tokens 限制
  每步处理的 prefill token 数（decode 每序列每步 1 token，不计入该预算）；
- chunked_prefill=true 时，每步每请求最多处理 chunk_size 个 prefill token；
- prefix_cache=true 时，同 prefix_id 且已有请求完成过 prefill 的后续请求可复用
  shared_prefix_len 个 token，只付 prompt_len − shared_prefix_len 个 prefill token，
  并计入 prefix_cache_saved_prefill_tokens；同一调度步内先完成 prefill 的请求可被后续请求命中；
- 请求完成 prefill 的同一调度步产出第一个输出 token（TTFT 记为该步结束时刻）；
  之后每个调度步产出 1 个 token，直到 output_len；
- 步耗时 = prefill_tokens × prefill_cost_per_token_ms +（本步有任一 token 产出时）decode_step_ms；
- ttft_ms = prefill 完成时刻 − arrival_time；tpot_ms = (finish − ttft) / (output_len − 1)（output_len=1 时为 0）；
- 全部为 toy 模拟（estimated=true, model_kind=toy_engine_simulator, not_real_engine=true），
  不是真实推理引擎、不是 GPU 实测。
"""

from __future__ import annotations

from stats_util import nearest_rank

ASSUMPTIONS = [
    "请求到达用调度步 arrival_step 表示；arrival_time 取该请求首次可用步开始时刻。",
    "步耗时 = prefill_tokens × prefill_cost_per_token_ms +（本步有 token 产出时）decode_step_ms；是线性构造模型。",
    "max_batch_tokens 只约束每步 prefill token 总数；decode 每序列每步 1 token，不计入该预算。",
    "连续批（continuous）：每个调度步都可准入新请求，受 max_running_seqs 与 max_batch_tokens 约束。",
    "静态批（static）：只在 running 为空时准入新一批请求，后到请求要等整批完成（队头阻塞）。",
    "分块预填充（chunked_prefill）：每步每请求最多处理 chunk_size 个 prefill token，与 decode 步共存。",
    "前缀复用（prefix_cache）：同 prefix_id 且先完成 prefill 的请求之后可复用 shared_prefix_len 个 token；"
    "同一调度步内先完成 prefill 的请求可被后续请求命中。",
    "完成 prefill 的同一调度步产出第 1 个 token；output_len=1 时 tpot_ms 记 0.0（无可测间隔）。",
    "未建模：真实 GPU 算子、显存容量上限、抢占、优先级、输出长度随机性、网络传输。",
]
UNVERIFIED = [
    "真实推理引擎的调度行为、TTFT/TPOT 与吞吐（未验证）。",
    "真实 GPU 上的批处理收益与分块预填充代价（未验证）。",
]
REQUIRED_TOP = (
    "mode",
    "chunked_prefill",
    "chunk_size",
    "prefix_cache",
    "max_running_seqs",
    "max_batch_tokens",
    "prefill_cost_per_token_ms",
    "decode_step_ms",
    "requests",
)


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


def _round(x: float | None) -> float | None:
    return None if x is None else round(float(x), 4)


def _percentiles(values: list[float]) -> dict:
    if not values:
        return {"p50": 0.0, "p95": 0.0, "p99": 0.0}
    return {
        "p50": round(nearest_rank(values, 50), 4),
        "p95": round(nearest_rank(values, 95), 4),
        "p99": round(nearest_rank(values, 99), 4),
    }


def _fail_payload(features: dict, failed: list[str], warnings: list[str]) -> dict:
    return {
        "status": "fail",
        "features": features,
        "requests": [],
        "ttft_ms": {"p50": 0.0, "p95": 0.0, "p99": 0.0},
        "tpot_ms": {"p50": 0.0, "p95": 0.0, "p99": 0.0},
        "latency_ms": {"p50": 0.0, "p95": 0.0, "p99": 0.0},
        "makespan_ms": 0.0,
        "total_output_tokens": 0,
        "throughput_output_tokens_per_s": 0.0,
        "prefix_cache_saved_prefill_tokens": 0,
        "step_count": 0,
        "estimated": True,
        "model_kind": "toy_engine_simulator",
        "not_real_engine": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }


def run(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in REQUIRED_TOP:
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    mode = cfg["mode"]
    if mode not in ("continuous", "static"):
        raise ValueError("mode must be 'continuous' or 'static'")
    chunked = cfg["chunked_prefill"]
    prefix_cache = cfg["prefix_cache"]
    if not isinstance(chunked, bool) or not isinstance(prefix_cache, bool):
        raise ValueError("chunked_prefill and prefix_cache must be bool")
    chunk_size = _int(cfg["chunk_size"], "chunk_size", minimum=0)
    if chunked and chunk_size < 1:
        raise ValueError("chunk_size must be >= 1 when chunked_prefill is true")
    max_running = _int(cfg["max_running_seqs"], "max_running_seqs", minimum=1)
    max_tokens = _int(cfg["max_batch_tokens"], "max_batch_tokens", minimum=1)
    prefill_cost = _num(cfg["prefill_cost_per_token_ms"], "prefill_cost_per_token_ms", minimum=0)
    decode_step_ms = _num(cfg["decode_step_ms"], "decode_step_ms", minimum=0)
    raw_reqs = cfg["requests"]
    if not isinstance(raw_reqs, list) or not raw_reqs:
        raise ValueError("requests must be a non-empty list")

    features = {
        "continuous_batching": mode == "continuous",
        "static_batching": mode == "static",
        "chunked_prefill": chunked,
        "prefix_cache": prefix_cache,
    }
    failed: list[str] = []
    warnings: list[str] = []
    requests: list[dict] = []
    seen: set[str] = set()
    for idx, r in enumerate(raw_reqs):
        if not isinstance(r, dict):
            raise ValueError("each request must be an object")
        for key in ("request_id", "arrival_step", "prompt_len", "output_len", "prefix_id", "shared_prefix_len"):
            if key not in r:
                raise ValueError(f"missing request key: {key} (index {idx})")
        rid = r["request_id"]
        if not isinstance(rid, str) or not rid:
            raise ValueError("request_id must be a non-empty string")
        if rid in seen:
            failed.append(f"duplicate_request_id:{rid}")
        seen.add(rid)
        arrival_step = _int(r["arrival_step"], f"requests[{idx}].arrival_step", minimum=0)
        prompt_len = _int(r["prompt_len"], f"requests[{idx}].prompt_len", minimum=0)
        output_len = _int(r["output_len"], f"requests[{idx}].output_len", minimum=0)
        prefix_id = r["prefix_id"]
        if prefix_id is not None and not isinstance(prefix_id, str):
            raise ValueError("prefix_id must be a string or null")
        shared_prefix_len = _int(r["shared_prefix_len"], f"requests[{idx}].shared_prefix_len", minimum=0)
        if prompt_len <= 0 or output_len <= 0:
            failed.append(f"invalid_request_length:{rid}")
        if prompt_len > 0 and shared_prefix_len >= prompt_len:
            failed.append(f"shared_prefix_invalid:{rid}")
        requests.append(
            {
                "request_id": rid,
                "arrival_step": arrival_step,
                "prompt_len": prompt_len,
                "output_len": output_len,
                "prefix_id": prefix_id,
                "shared_prefix_len": shared_prefix_len,
                "admitted": False,
                "prefill_remaining": 0,
                "prefill_done": False,
                "emitted": 0,
                "prefill_steps": 0,
                "effective_prefill_tokens": 0,
                "prefill_cache_hit": False,
                "admitted_step": None,
                "arrival_time": None,
                "prefill_finish_time": None,
                "finish_time": None,
            }
        )

    if not chunked:
        for r in requests:
            if r["prompt_len"] > max_tokens:
                failed.append(f"prompt_exceeds_max_batch_tokens:{r['request_id']}")
    if failed:
        return _fail_payload(features, failed, warnings)

    unadmitted = list(requests)
    running: list[dict] = []
    cached_prefixes: set[str] = set()
    saved_prefill_tokens = 0
    total_output_tokens = sum(r["output_len"] for r in requests)
    t = 0.0
    step_index = 0
    finished = 0
    n = len(requests)
    guard = 0
    while finished < n:
        guard += 1
        if guard > 100000:
            failed.append("simulation_guard_exceeded")
            return _fail_payload(features, failed, warnings)

        for r in requests:
            if r["arrival_time"] is None and r["arrival_step"] <= step_index:
                r["arrival_time"] = t

        prefill_budget = max_tokens
        prefill_processed = 0
        newly_done: list[dict] = []

        # ① 继续已在 prefill 中的请求（分块预填充）
        for r in list(running):
            if r["prefill_done"]:
                continue
            if prefill_budget <= 0:
                break
            if chunked:
                take = min(chunk_size, r["prefill_remaining"], prefill_budget)
            else:
                take = r["prefill_remaining"]
            if take <= 0:
                continue
            r["prefill_remaining"] -= take
            r["prefill_steps"] += 1
            prefill_budget -= take
            prefill_processed += take
            if r["prefill_remaining"] == 0:
                r["prefill_done"] = True
                if r["prefix_id"] is not None:
                    cached_prefixes.add(r["prefix_id"])
                newly_done.append(r)

        # ② 按模式准入新请求
        available = [r for r in unadmitted if r["arrival_step"] <= step_index]
        can_admit = True if mode == "continuous" else (len(running) == 0)
        while can_admit and available and len(running) < max_running and prefill_budget > 0:
            r = available[0]
            hit = bool(prefix_cache and r["prefix_id"] is not None and r["prefix_id"] in cached_prefixes)
            effective = r["prompt_len"] - r["shared_prefix_len"] if hit else r["prompt_len"]
            if effective < 1:
                effective = 1
            if chunked:
                take = min(chunk_size, effective, prefill_budget)
                if take <= 0:
                    break
                r["admitted"] = True
                r["admitted_step"] = step_index
                r["prefill_cache_hit"] = hit
                r["effective_prefill_tokens"] = effective
                r["prefill_remaining"] = effective - take
                r["prefill_steps"] += 1
                prefill_budget -= take
                prefill_processed += take
                unadmitted.remove(r)
                available.remove(r)
                running.append(r)
                if hit:
                    saved_prefill_tokens += r["shared_prefix_len"]
                if r["prefill_remaining"] == 0:
                    r["prefill_done"] = True
                    if r["prefix_id"] is not None:
                        cached_prefixes.add(r["prefix_id"])
                    newly_done.append(r)
            else:
                if effective > prefill_budget:
                    break
                r["admitted"] = True
                r["admitted_step"] = step_index
                r["prefill_cache_hit"] = hit
                r["effective_prefill_tokens"] = effective
                r["prefill_remaining"] = 0
                r["prefill_steps"] = 1
                r["prefill_done"] = True
                prefill_budget -= effective
                prefill_processed += effective
                unadmitted.remove(r)
                available.remove(r)
                running.append(r)
                if hit:
                    saved_prefill_tokens += r["shared_prefix_len"]
                if r["prefix_id"] is not None:
                    cached_prefixes.add(r["prefix_id"])
                newly_done.append(r)

        # ③ decode：已在 decode 的请求产 1 token；本步完成 prefill 的请求产第 1 个 token
        newly_done_ids = {id(r) for r in newly_done}
        existing_decoders = [
            r for r in running if r["prefill_done"] and r["emitted"] < r["output_len"] and id(r) not in newly_done_ids
        ]
        for r in existing_decoders:
            r["emitted"] += 1
        for r in newly_done:
            r["emitted"] = 1

        any_emission = bool(existing_decoders) or bool(newly_done)
        step_time = prefill_processed * prefill_cost + (decode_step_ms if any_emission else 0.0)
        t += step_time
        for r in newly_done:
            r["prefill_finish_time"] = t

        for r in list(running):
            if r["prefill_done"] and r["emitted"] >= r["output_len"] and r["finish_time"] is None:
                r["finish_time"] = t
                finished += 1
                running.remove(r)

        step_index += 1

    ttfts: list[float] = []
    tpots: list[float] = []
    latencies: list[float] = []
    per_req: list[dict] = []
    for r in requests:
        ttft = r["prefill_finish_time"] - r["arrival_time"]
        latency = r["finish_time"] - r["arrival_time"]
        if r["output_len"] > 1:
            tpot = (r["finish_time"] - r["prefill_finish_time"]) / (r["output_len"] - 1)
        else:
            tpot = 0.0
        ttfts.append(ttft)
        tpots.append(tpot)
        latencies.append(latency)
        per_req.append(
            {
                "request_id": r["request_id"],
                "arrival_step": r["arrival_step"],
                "prompt_len": r["prompt_len"],
                "output_len": r["output_len"],
                "effective_prefill_tokens": r["effective_prefill_tokens"],
                "prefill_cache_hit": r["prefill_cache_hit"],
                "prefill_steps": r["prefill_steps"],
                "admitted_step": r["admitted_step"],
                "ttft_ms": _round(ttft),
                "tpot_ms": _round(tpot),
                "latency_ms": _round(latency),
                "finish_ms": _round(r["finish_time"]),
            }
        )
    makespan = max(r["finish_time"] for r in requests)
    throughput = total_output_tokens / (makespan / 1000.0) if makespan > 0 else 0.0
    return {
        "status": "ok",
        "features": features,
        "chunk_size": chunk_size,
        "max_running_seqs": max_running,
        "max_batch_tokens": max_tokens,
        "prefill_cost_per_token_ms": prefill_cost,
        "decode_step_ms": decode_step_ms,
        "requests": per_req,
        "ttft_ms": _percentiles(ttfts),
        "tpot_ms": _percentiles(tpots),
        "latency_ms": _percentiles(latencies),
        "makespan_ms": round(makespan, 4),
        "total_output_tokens": total_output_tokens,
        "throughput_output_tokens_per_s": round(throughput, 4),
        "prefix_cache_saved_prefill_tokens": saved_prefill_tokens,
        "step_count": step_index,
        "estimated": True,
        "model_kind": "toy_engine_simulator",
        "not_real_engine": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
