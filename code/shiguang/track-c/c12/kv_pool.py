"""C12 分页 KV Cache toy 分配器：块数、内部碎片、并发上限与连续预留对照。

口径：
- 每个请求需要 prompt_len + output_len 个 token 的 KV，按固定大小 block_size 分块；
- 分页分配：blocks = ceil(tokens / block_size)，内部碎片 = blocks × block_size − tokens；
- 连续预留基线：每个请求按 max_seq_len 整块预留 ceil(max_seq_len / block_size) 个连续块；
- 并发上限按给定请求顺序依次准入，直到块数不够为止（toy 准入，不是真实调度/显存映射）；
- 全部为构造夹具上的 toy 模拟（estimated=true, model_kind=toy_paged_kv_pool, not_real_engine=true）。
"""

from __future__ import annotations

import math

ASSUMPTIONS = [
    "请求按 prompt_len + output_len 的完整 token 数计块；块不在不同请求间共享（前缀复用见 engine 子命令）。",
    "分页块数 = ceil(tokens / block_size)；内部碎片 = 已分配块容量 − 实际 token 数。",
    "连续预留基线：每个请求预留 ceil(max_seq_len / block_size) 个连续块（按最大长度整块预留）。",
    "最大并发按给定请求顺序依次准入，累计块数超过 num_blocks 即停止；是 toy 准入，不是真实引擎调度。",
    "KV 字节数 = 块数 × bytes_per_token × block_size，不含块表/对齐等元数据开销。",
]
UNVERIFIED = [
    "真实推理引擎的块分配、回收与并发上限（未验证）。",
    "真实显存碎片、地址映射与显存占用实测（未验证）。",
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


def blocks_needed(tokens: int, block_size: int) -> int:
    """按固定块大小计算 token 数需要的块数：ceil(tokens / block_size)。"""
    if isinstance(block_size, bool) or not isinstance(block_size, int) or block_size <= 0:
        raise ValueError("block_size must be a positive int")
    if isinstance(tokens, bool) or not isinstance(tokens, int) or tokens <= 0:
        raise ValueError("tokens must be a positive int")
    return math.ceil(tokens / block_size)


def run(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in ("block_size", "num_blocks", "bytes_per_token", "max_seq_len", "requests"):
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    block_size = _int(cfg["block_size"], "block_size")
    num_blocks = _int(cfg["num_blocks"], "num_blocks")
    bytes_per_token = _num(cfg["bytes_per_token"], "bytes_per_token", exclusive_min=0)
    max_seq_len = _int(cfg["max_seq_len"], "max_seq_len")
    reqs = cfg["requests"]
    if not isinstance(reqs, list) or not reqs:
        raise ValueError("requests must be a non-empty list")

    failed: list[str] = []
    warnings: list[str] = []
    parsed: list[dict] = []
    seen: set[str] = set()
    for idx, r in enumerate(reqs):
        if not isinstance(r, dict):
            raise ValueError("each request must be an object")
        for key in ("request_id", "prompt_len", "output_len"):
            if key not in r:
                raise ValueError(f"missing request key: {key} (index {idx})")
        rid = r["request_id"]
        if not isinstance(rid, str) or not rid:
            raise ValueError("request_id must be a non-empty string")
        if rid in seen:
            failed.append(f"duplicate_request_id:{rid}")
        seen.add(rid)
        prompt_len = _int(r["prompt_len"], f"requests[{idx}].prompt_len", minimum=0)
        output_len = _int(r["output_len"], f"requests[{idx}].output_len", minimum=0)
        if prompt_len <= 0 or output_len <= 0:
            failed.append(f"invalid_request_length:{rid}")
            continue
        tokens = prompt_len + output_len
        if tokens > max_seq_len:
            failed.append(f"request_exceeds_max_seq_len:{rid}")
        blocks = blocks_needed(tokens, block_size)
        parsed.append(
            {
                "request_id": rid,
                "prompt_len": prompt_len,
                "output_len": output_len,
                "tokens": tokens,
                "blocks": blocks,
                "internal_waste_tokens": blocks * block_size - tokens,
            }
        )

    total_tokens = sum(p["tokens"] for p in parsed)
    blocks_used = sum(p["blocks"] for p in parsed)
    if blocks_used > num_blocks:
        failed.append("insufficient_blocks")
    blocks_free = num_blocks - blocks_used
    reserved_tokens_paged = blocks_used * block_size
    internal_waste_tokens = max(0, reserved_tokens_paged - total_tokens)
    fragmentation_ratio = internal_waste_tokens / reserved_tokens_paged if reserved_tokens_paged > 0 else 0.0
    bytes_per_block = bytes_per_token * block_size

    contiguous_blocks_per_request = math.ceil(max_seq_len / block_size)
    contiguous_blocks_total = len(parsed) * contiguous_blocks_per_request
    contiguous_reserved_tokens = contiguous_blocks_total * block_size
    contiguous_waste_tokens = max(0, contiguous_reserved_tokens - total_tokens)
    contiguous_fragmentation_ratio = (
        contiguous_waste_tokens / contiguous_reserved_tokens if contiguous_reserved_tokens > 0 else 0.0
    )

    max_concurrency_paged = 0
    used = 0
    for p in parsed:
        if used + p["blocks"] > num_blocks:
            break
        used += p["blocks"]
        max_concurrency_paged += 1

    max_concurrency_contiguous = min(len(parsed), num_blocks // contiguous_blocks_per_request)

    return {
        "status": "ok" if not failed else "fail",
        "block_size": block_size,
        "num_blocks": num_blocks,
        "bytes_per_token": bytes_per_token,
        "bytes_per_block": round(bytes_per_block, 4),
        "max_seq_len": max_seq_len,
        "requests": parsed,
        "blocks_used": blocks_used,
        "blocks_free": blocks_free,
        "internal_waste_tokens": internal_waste_tokens,
        "fragmentation_ratio": round(fragmentation_ratio, 4),
        "max_concurrency_paged": max_concurrency_paged,
        "max_concurrency_contiguous": max_concurrency_contiguous,
        "contiguous_blocks_per_request": contiguous_blocks_per_request,
        "contiguous_blocks_total": contiguous_blocks_total,
        "contiguous_waste_tokens": contiguous_waste_tokens,
        "contiguous_fragmentation_ratio": round(contiguous_fragmentation_ratio, 4),
        "total_kv_bytes_paged": round(blocks_used * bytes_per_block, 4),
        "total_kv_bytes_contiguous": round(contiguous_blocks_total * bytes_per_block, 4),
        "estimated": True,
        "model_kind": "toy_paged_kv_pool",
        "not_real_engine": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
