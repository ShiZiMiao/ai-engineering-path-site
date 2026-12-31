"""C9 数据配比与阶段计划：权重归一化、温度采样、有效轮次与过采样检查。

只做纸面配比计算与校验；夹具是测试夹具，不是数据集；数值为构造示例，
不是真实语料统计，也不读取任何已登记的继续预训练与对齐实验包。
所有参数（token 预算、温度指数、最大有效轮次、seed）必须显式传入，无默认值。
"""

from __future__ import annotations

import math
import random
from typing import Any

REQUIRED_DOMAIN_KEYS = ("name", "weight", "unique_tokens")
REQUIRED_STAGE_KEYS = ("name", "share", "weights")


def _check_weights(weights: dict[str, float], domains: list[str]) -> dict[str, float]:
    if set(weights) != set(domains):
        missing = sorted(set(domains) - set(weights))
        extra = sorted(set(weights) - set(domains))
        raise ValueError(f"阶段或基础权重与领域集合不一致：缺少 {missing}，多出 {extra}")
    result: dict[str, float] = {}
    for name in domains:
        w = weights[name]
        if not isinstance(w, (int, float)) or isinstance(w, bool):
            raise ValueError(f"权重必须是数值：{name}")
        if not math.isfinite(w) or w <= 0:
            raise ValueError(f"权重必须为正数：{name}={w}")
        result[name] = float(w)
    return result


def normalize(weights: dict[str, float]) -> dict[str, float]:
    """把正权重归一化为和为 1 的分布。"""
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("权重总和必须为正")
    return {k: v / total for k, v in weights.items()}


def temperature_weights(weights: dict[str, float], temperature: float) -> dict[str, float]:
    """温度采样：p_i ∝ w_i ** temperature。

    temperature = 1 为线性权重；< 1 压平（小领域相对变大）；> 1 拉尖。
    先归一化再加权，避免量纲差异；temperature 必须为正且显式给出。
    """
    if not isinstance(temperature, (int, float)) or isinstance(temperature, bool):
        raise ValueError("temperature 必须是数值")
    if not math.isfinite(temperature) or temperature <= 0:
        raise ValueError(f"temperature 必须为正数：{temperature}")
    base = normalize(weights)
    powered = {k: v**temperature for k, v in base.items()}
    return normalize(powered)


def run(spec: dict[str, Any], tokens: int, temperature: float, max_epochs: float, seed: int) -> dict[str, Any]:
    if not isinstance(spec, dict):
        raise ValueError("spec 必须是对象")
    if not isinstance(tokens, int) or tokens <= 0:
        raise ValueError(f"tokens 必须为正整数：{tokens}")
    if not isinstance(max_epochs, (int, float)) or max_epochs <= 0:
        raise ValueError(f"max_epochs 必须为正数：{max_epochs}")
    if not isinstance(seed, int):
        raise ValueError("seed 必须为整数")

    raw_domains = spec.get("domains")
    if not isinstance(raw_domains, list) or not raw_domains:
        raise ValueError("spec.domains 必须是非空列表")
    domains: list[str] = []
    base_weights: dict[str, float] = {}
    unique_tokens: dict[str, int] = {}
    for item in raw_domains:
        if not isinstance(item, dict):
            raise ValueError("domain 条目必须是对象")
        for key in REQUIRED_DOMAIN_KEYS:
            if key not in item:
                raise ValueError(f"domain 缺少字段：{key}")
        name = item["name"]
        if not isinstance(name, str) or not name:
            raise ValueError("domain.name 必须是非空字符串")
        if name in base_weights:
            raise ValueError(f"domain 重名：{name}")
        if not isinstance(item["unique_tokens"], int) or item["unique_tokens"] <= 0:
            raise ValueError(f"unique_tokens 必须为正整数：{name}")
        domains.append(name)
        base_weights[name] = item["weight"]
        unique_tokens[name] = item["unique_tokens"]

    base_weights = _check_weights(base_weights, domains)
    failed: list[str] = []
    warnings: list[str] = []

    weight_sum = sum(base_weights.values())
    if abs(weight_sum - 1.0) > 1e-6:
        failed.append("weights_not_normalized")

    raw_stages = spec.get("stages")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise ValueError("spec.stages 必须是非空列表（阶段/课程计划必填）")
    stages: list[dict[str, Any]] = []
    stage_share_sum = 0.0
    for item in raw_stages:
        if not isinstance(item, dict):
            raise ValueError("stage 条目必须是对象")
        for key in REQUIRED_STAGE_KEYS:
            if key not in item:
                raise ValueError(f"stage 缺少字段：{key}")
        name = item["name"]
        if not isinstance(name, str) or not name:
            raise ValueError("stage.name 必须是非空字符串")
        share = item["share"]
        if not isinstance(share, (int, float)) or isinstance(share, bool) or share <= 0:
            raise ValueError(f"stage.share 必须为正数：{name}")
        stage_share_sum += float(share)
        weights = _check_weights(item["weights"], domains)
        stages.append({"name": name, "share": float(share), "weights": weights})

    if abs(stage_share_sum - 1.0) > 1e-6:
        failed.append("stage_shares_not_normalized")

    normalized_base = normalize(base_weights)
    implied_weights = {name: 0.0 for name in domains}
    for stage in stages:
        stage_norm = normalize(stage["weights"])
        for name in domains:
            implied_weights[name] += stage["share"] * stage_norm[name]
    shares_normalized = abs(stage_share_sum - 1.0) <= 1e-6
    if shares_normalized and any(abs(implied_weights[name] - normalized_base[name]) > 1e-6 for name in domains):
        failed.append("stage_weights_align_domains")

    aggregate_tokens = {name: 0.0 for name in domains}
    stage_rows: list[dict[str, Any]] = []
    for stage in stages:
        stage_tokens = tokens * stage["share"]
        sp = temperature_weights(stage["weights"], temperature)
        rows = []
        for name in domains:
            expected = stage_tokens * sp[name]
            aggregate_tokens[name] += expected
            rows.append(
                {
                    "name": name,
                    "temperature_weight": round(sp[name], 6),
                    "expected_tokens": round(expected, 2),
                    "effective_epochs": round(expected / unique_tokens[name], 4),
                }
            )
        stage_rows.append(
            {
                "name": stage["name"],
                "share": stage["share"],
                "tokens": round(stage_tokens, 2),
                "domains": rows,
            }
        )

    domain_rows: list[dict[str, Any]] = []
    for name in domains:
        expected = aggregate_tokens[name]
        epochs = expected / unique_tokens[name]
        if epochs > max_epochs:
            warnings.append(f"oversampling:{name}:effective_epochs={epochs:.2f}>max={max_epochs}")
            failed.append(f"oversampling:{name}")
        domain_rows.append(
            {
                "name": name,
                "weight": base_weights[name],
                "normalized_weight": round(normalized_base[name], 6),
                "temperature_weight": round(expected / tokens, 6),
                "expected_tokens": round(expected, 2),
                "effective_epochs": round(epochs, 4),
            }
        )

    aggregate_dist = {name: aggregate_tokens[name] / tokens for name in domains}

    rng = random.Random(seed)
    draws = 1000
    counts = {name: 0 for name in domains}
    names = list(domains)
    probs = [aggregate_dist[n] for n in names]
    for _ in range(draws):
        counts[rng.choices(names, weights=probs, k=1)[0]] += 1
    empirical = {n: round(counts[n] / draws, 4) for n in names}
    max_abs_dev = round(max(abs(empirical[n] - aggregate_dist[n]) for n in names), 4)

    status = "fail" if failed else "ok"
    return {
        "status": status,
        "failed": sorted(set(failed)),
        "warnings": warnings,
        "domains": domain_rows,
        "stages": stage_rows,
        "tokens": tokens,
        "temperature": temperature,
        "max_epochs": max_epochs,
        "seed": seed,
        "seeded_draw_check": {"draws": draws, "empirical": empirical, "max_abs_dev": max_abs_dev},
        "assumptions": [
            "温度采样公式：先归一化权重，再 p_i ∝ normalized_i ** temperature，最后归一化；temperature=1 为线性权重",
            "有效轮次 effective_epochs = 该领域预期消耗 token / 该领域唯一 token 数",
            "每个阶段的 token 预算 = tokens × share；阶段内按该阶段权重做同样的温度采样",
            "各领域预期 token 由各阶段按 share 汇总：expected_tokens = Σ 阶段(阶段 token × 该阶段该领域温度权重)；有效轮次与过采样检查都按汇总值；domains 权重是总览，与各阶段按 share 汇总后的权重不一致时判 stage_weights_align_domains",
            "预期 token 是按概率分配的设计值，不是实际采样结果；seeded_draw_check 只做 1000 次抽样核对",
        ],
        "unverified": [
            "未使用真实语料 token 数；unique_tokens 是夹具构造值",
            "未训练任何模型；配比效果需下游代理实验或真实训练验证",
        ],
    }
