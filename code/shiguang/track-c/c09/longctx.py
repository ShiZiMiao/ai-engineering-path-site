"""C9 长上下文训练算账：PI / RoPE scaling 参数对比、O(T²) 注意力成本、长度分桶。

全部为纸面估算（estimated），构造系数写在 assumptions 中；不训练模型、
不实现完整 RoPE 矩阵推导、不下载模型；夹具是测试夹具，不是数据集。
"""

from __future__ import annotations

import math
from typing import Any

REQUIRED_KEYS = (
    "train_len",
    "target_len",
    "rope_theta",
    "head_dim",
    "position_method",
    "rope_scaling",
    "model",
    "buckets",
    "max_long_share",
    "eval_probes",
    "packing",
)
BUCKET_KEYS = ("short", "medium", "long")


def _pos_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{name} 必须为正整数：{value}")
    return value


def _pos_float(value: Any, name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} 必须是数值：{value}")
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{name} 必须为正数：{value}")
    return float(value)


def run(cfg: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cfg, dict):
        raise ValueError("配置必须是对象")
    for key in REQUIRED_KEYS:
        if key not in cfg:
            raise ValueError(f"配置缺少必填字段：{key}")

    train_len = _pos_int(cfg["train_len"], "train_len")
    target_len = _pos_int(cfg["target_len"], "target_len")
    head_dim = _pos_int(cfg["head_dim"], "head_dim")
    rope_theta = _pos_float(cfg["rope_theta"], "rope_theta")

    method = cfg["position_method"]
    if method not in ("pi", "rope_scaling"):
        raise ValueError(f"position_method 只能是 pi 或 rope_scaling：{method}")

    scaling = cfg["rope_scaling"]
    if not isinstance(scaling, dict):
        raise ValueError("rope_scaling 必须是对象")
    if "type" not in scaling or "factor" not in scaling:
        raise ValueError("rope_scaling 需要 type 与 factor")
    scale_type = scaling["type"]
    if scale_type not in ("linear", "ntk_aware"):
        raise ValueError(f"rope_scaling.type 只支持 linear / ntk_aware：{scale_type}")
    factor = _pos_float(scaling["factor"], "rope_scaling.factor")

    model = cfg["model"]
    if not isinstance(model, dict):
        raise ValueError("model 必须是对象")
    for key in ("layers", "heads", "bytes_per_value"):
        if key not in model:
            raise ValueError(f"model 缺少字段：{key}")
    layers = _pos_int(model["layers"], "model.layers")
    heads = _pos_int(model["heads"], "model.heads")
    bytes_per_value = _pos_float(model["bytes_per_value"], "model.bytes_per_value")

    buckets = cfg["buckets"]
    if not isinstance(buckets, dict) or set(buckets) != set(BUCKET_KEYS):
        raise ValueError("buckets 必须恰有 short/medium/long 三个键")
    parsed_buckets: dict[str, float] = {}
    for key in BUCKET_KEYS:
        value = buckets[key]
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
            raise ValueError(f"buckets.{key} 必须是非负数：{value}")
        parsed_buckets[key] = float(value)

    max_long_share = _pos_float(cfg["max_long_share"], "max_long_share")
    if max_long_share > 1.0:
        raise ValueError("max_long_share 不能大于 1")

    probes = cfg["eval_probes"]
    if not isinstance(probes, list) or not probes or not all(isinstance(p, str) and p for p in probes):
        raise ValueError("eval_probes 必须是非空字符串列表")

    packing = cfg["packing"]
    if not isinstance(packing, dict) or "enabled" not in packing or "max_truncate_ratio" not in packing:
        raise ValueError("packing 需要 enabled 与 max_truncate_ratio")
    if not isinstance(packing["enabled"], bool):
        raise ValueError("packing.enabled 必须是布尔值")
    max_truncate_ratio = packing["max_truncate_ratio"]
    if (
        not isinstance(max_truncate_ratio, (int, float))
        or isinstance(max_truncate_ratio, bool)
        or not (0.0 <= max_truncate_ratio <= 1.0)
    ):
        raise ValueError(f"packing.max_truncate_ratio 必须在 [0,1] 内：{max_truncate_ratio}")

    failed: list[str] = []
    warnings: list[str] = []

    if target_len <= train_len:
        failed.append("target_not_longer_than_train")
    bucket_sum = sum(parsed_buckets.values())
    if abs(bucket_sum - 1.0) > 1e-6:
        failed.append("buckets_not_conserved")
    if parsed_buckets["long"] > max_long_share:
        failed.append("long_share_exceeds_max")
    if parsed_buckets["long"] > 0 and parsed_buckets["short"] == 0:
        warnings.append("no_short_docs_mixed_in")

    expected_factor = target_len / train_len
    if method == "rope_scaling" and abs(factor - expected_factor) > 1e-6:
        failed.append("scale_factor_mismatch")

    if head_dim <= 2:
        raise ValueError(f"head_dim 必须大于 2 才能计算 NTK-aware 参数：{head_dim}")
    pi_scale = train_len / target_len
    linear_factor = target_len / train_len
    ntk_theta = rope_theta * (linear_factor ** (head_dim / (head_dim - 2)))

    if method == "pi":
        selected = {
            "method": "pi",
            "pi_scale": round(pi_scale, 6),
            "effective_max_position": round(target_len * pi_scale, 4),
            "note": "把所有位置索引乘 pi_scale 压缩回训练区间",
        }
    else:
        selected = {
            "method": "rope_scaling",
            "type": scale_type,
            "factor": factor,
            "linear_factor": round(linear_factor, 6),
            "ntk_theta": round(ntk_theta, 2),
            "note": "linear 缩放位置/频率；ntk_aware 调整 base theta",
        }

    train_pairs = layers * heads * train_len * (train_len + 1) // 2
    target_pairs = layers * heads * target_len * (target_len + 1) // 2
    # KV 缓存量级：每层每头每个 token 存 K 与 V 两份，各 head_dim 个值
    kv_bytes = layers * heads * head_dim * bytes_per_value * 2 * target_len
    est_kv_memory_gb = kv_bytes / (1024**3)

    status = "fail" if failed else "ok"
    return {
        "status": status,
        "failed": failed,
        "warnings": warnings,
        "estimated": True,
        "config": {
            "train_len": train_len,
            "target_len": target_len,
            "rope_theta": rope_theta,
            "head_dim": head_dim,
            "position_method": method,
            "layers": layers,
            "heads": heads,
            "bytes_per_value": bytes_per_value,
        },
        "selected": selected,
        "compare": {
            "pi_scale": round(pi_scale, 6),
            "linear_factor": round(linear_factor, 6),
            "ntk_theta": round(ntk_theta, 2),
            "note": "同一 train_len/target_len 下 PI、linear 与 NTK-aware 的参数对照",
        },
        "attention_pairs": {
            "train_len": train_pairs,
            "target_len": target_pairs,
            "ratio": round(target_pairs / train_pairs, 4),
        },
        "est_kv_memory_gb": round(est_kv_memory_gb, 4),
        "buckets": {k: round(v, 4) for k, v in parsed_buckets.items()},
        "bucket_sum": round(bucket_sum, 6),
        "max_long_share": max_long_share,
        "packing": {
            "enabled": packing["enabled"],
            "max_truncate_ratio": float(max_truncate_ratio),
        },
        "eval_probes": probes,
        "assumptions": [
            "注意力对数（因果）= layers × heads × T × (T + 1) / 2；只算注意力分数，不含 FFN、优化器状态与激活全部项",
            "est_kv_memory_gb = layers × heads × head_dim × bytes_per_value × 2（K 与 V）× target_len / 1024^3；是抽象量级估算，不是任何真实模型的实测显存",
            "ntk_theta = rope_theta × linear_factor ** (head_dim / (head_dim − 2))；只作参数对照，不是完整实现",
            "buckets 是文档长度分桶的 token 占比设计值，必须和为 1；max_long_share 是长文档占比上限",
            "packing 只记录开关与允许的最大截断比例，不模拟真实打包结果",
        ],
        "unverified": [
            "未训练任何真实模型、未实现完整 RoPE 矩阵、未跑 FlashAttention/NTK-aware/YaRN",
            "未在真实长上下文数据上测探针；eval_probes 只是计划中的评估名称",
            "成本是纸面量级，不代表任何模型真实训练时间或显存峰值",
        ],
    }
