"""C8 分片与成本估算：纸面估算，不运行真实分布式平台。

夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
"""

from __future__ import annotations

from typing import Any

REQUIRED = (
    "name",
    "docs",
    "shards",
    "shingle_k",
    "near_dup_rate",
    "dup_similarity",
    "background_similarity",
    "num_hashes",
    "lsh_bands",
    "lsh_rows",
    "bytes_per_hash",
    "doc_overhead_bytes",
)


def collision_probability(similarity: float, bands: int, rows: int) -> float:
    """LSH 中两条相似度为 s 的文档至少撞上一个 band 的概率：1-(1-s^r)^b。"""
    return 1.0 - (1.0 - similarity**rows) ** bands


def _positive_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{name} 必须是正整数")
    return value


def _validate(data: dict[str, Any]) -> None:
    if not isinstance(data, dict):
        raise ValueError("计划夹具必须是 JSON 对象")
    missing = [key for key in REQUIRED if key not in data]
    if missing:
        raise ValueError(f"计划缺少字段：{missing}")
    _positive_int(data["docs"], "docs")
    _positive_int(data["shards"], "shards")
    _positive_int(data["shingle_k"], "shingle_k")
    _positive_int(data["num_hashes"], "num_hashes")
    _positive_int(data["lsh_bands"], "lsh_bands")
    _positive_int(data["lsh_rows"], "lsh_rows")
    for key in ("near_dup_rate", "dup_similarity", "background_similarity"):
        value = data[key]
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ValueError(f"{key} 必须是数字")
        if not 0.0 <= float(value) <= 1.0:
            raise ValueError(f"{key} 必须在 [0, 1] 之间")
    if data["num_hashes"] != data["lsh_bands"] * data["lsh_rows"]:
        raise ValueError("num_hashes 必须等于 lsh_bands * lsh_rows")
    for key in ("bytes_per_hash", "doc_overhead_bytes"):
        value = data[key]
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"{key} 必须是非负整数")


def evaluate_plan(data: dict[str, Any]) -> dict[str, Any]:
    """按夹具参数给出分片、候选对与内存的纸面估算。"""
    _validate(data)
    n = data["docs"]
    shards = data["shards"]
    bands = data["lsh_bands"]
    rows = data["lsh_rows"]
    num_hashes = data["num_hashes"]
    total_pairs = n * (n - 1) // 2
    dup_docs = int(round(n * float(data["near_dup_rate"])))
    p_bg = collision_probability(float(data["background_similarity"]), bands, rows)
    p_dup = collision_probability(float(data["dup_similarity"]), bands, rows)
    est = int(round(total_pairs * p_bg + dup_docs * p_dup))
    mem_gb = round(
        n * (num_hashes * data["bytes_per_hash"] + data["doc_overhead_bytes"]) / 1e9,
        6,
    )
    return {
        "fixture": data["name"],
        "docs": n,
        "shards": shards,
        "docs_per_shard": n // shards,
        "remainder_docs": n % shards,
        "total_pairs": total_pairs,
        "exact_dedup_partition": "content_hash mod shards",
        "exact_dedup_note": "按内容哈希分区后，同哈希文档必到同一归约端，只留首条",
        "shingle_k": data["shingle_k"],
        "near_dup_rate": float(data["near_dup_rate"]),
        "near_dup_docs": dup_docs,
        "lsh_params": {
            "bands": bands,
            "rows": rows,
            "num_hashes": num_hashes,
            "shingle_k": data["shingle_k"],
        },
        "collision_prob_background": round(p_bg, 8),
        "collision_prob_duplicate": round(p_dup, 8),
        "est_candidate_pairs": est,
        "est_candidate_ratio": round(est / total_pairs, 8) if total_pairs else 0.0,
        "est_mem_gb": mem_gb,
        "assumptions": [
            "背景相似度与重复率为夹具给定假设，需用真实语料抽样估计",
            "每条近重复文档只算一个重复伙伴",
            "候选对按背景对 + 重复对分别估算后求和",
            "内存只含 MinHash 签名与每文档固定开销，不含 shuffle/磁盘与进程开销",
        ],
        "unverified": [
            "真实分布式平台的分片/洗牌耗时与峰值内存为集群实测，未在 CPU 夹具中验证",
            "背景相似度与重复率不是实测统计，不等于真实语料",
        ],
        "status": "ok",
    }
