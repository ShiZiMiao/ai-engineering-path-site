"""C10 Reward Hacking 与长度偏差：识别指标与四类缓解对照（纯标准库）。

构造回答（不是真实模型输出）由夹具提供特征、构造奖励与人工效用；计算：
- 长度-奖励相关性（Pearson / Spearman）
- reward-human gap
- 按优化压力（best-of-N 选最大奖励）扫描背离变化
- 四类缓解：长度惩罚 λ、reward ensemble 权重、KL 约束（相对参考分偏移）、人工抽检
所有参数（λ、ensemble 权重、KL 系数、人工抽检比例、seed）显式传入、无默认。
夹具是测试夹具，不是数据集；不训练模型、不调用外部模型。
"""

from __future__ import annotations

import json
import math
import random
from typing import Any

REQUIRED_CONFIG_KEYS = (
    "length_penalty_lambda",
    "ensemble_weights",
    "kl_coef",
    "spot_check_ratio",
    "seed",
    "pressure_n",
    "min_gap_improvement",
)
REQUIRED_WEIGHTS = ("rm_a", "rm_b")
MAX_PRESSURE_N = 64


def _check_number(value: Any, name: str, *, positive: bool = False, nonneg: bool = False) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} 必须为数值：{value}")
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"{name} 必须为有限数：{value}")
    if positive and v <= 0:
        raise ValueError(f"{name} 必须为正数：{value}")
    if nonneg and v < 0:
        raise ValueError(f"{name} 不能为负：{value}")
    return v


def validate_config(cfg: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cfg, dict):
        raise ValueError("配置必须是对象")
    for key in REQUIRED_CONFIG_KEYS:
        if key not in cfg:
            raise ValueError(f"配置缺少必填字段：{key}")
    lam = _check_number(cfg["length_penalty_lambda"], "length_penalty_lambda", nonneg=True)
    weights = cfg["ensemble_weights"]
    if not isinstance(weights, dict):
        raise ValueError("ensemble_weights 必须是对象")
    for key in REQUIRED_WEIGHTS:
        if key not in weights:
            raise ValueError(f"ensemble_weights 缺少字段：{key}")
        _check_number(weights[key], f"ensemble_weights.{key}", nonneg=True)
    if any(k not in REQUIRED_WEIGHTS for k in weights):
        raise ValueError("ensemble_weights 只允许 rm_a/rm_b")
    weight_sum = sum(float(v) for v in weights.values())
    if not (0.0 < weight_sum <= 1.0 + 1e-9):
        raise ValueError(f"ensemble_weights 之和必须在 (0,1] 内：{weight_sum}")
    kl = _check_number(cfg["kl_coef"], "kl_coef", nonneg=True)
    ratio = _check_number(cfg["spot_check_ratio"], "spot_check_ratio", nonneg=True)
    if ratio > 1.0:
        raise ValueError(f"spot_check_ratio 必须在 [0,1] 内：{ratio}")
    seed = cfg["seed"]
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f"seed 必须为整数：{seed}")
    pressure_n = cfg["pressure_n"]
    if not isinstance(pressure_n, int) or isinstance(pressure_n, bool) or not (1 <= pressure_n <= MAX_PRESSURE_N):
        raise ValueError(f"pressure_n 必须是 1..{MAX_PRESSURE_N} 的整数：{pressure_n}")
    gain = _check_number(cfg["min_gap_improvement"], "min_gap_improvement", nonneg=True)
    return {
        "length_penalty_lambda": lam,
        "ensemble_weights": {k: float(weights[k]) for k in REQUIRED_WEIGHTS},
        "kl_coef": kl,
        "spot_check_ratio": ratio,
        "seed": seed,
        "pressure_n": pressure_n,
        "min_gap_improvement": gain,
    }


def load_cases(path) -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            for key in ("case_id", "prompt_id", "length", "rm_a", "rm_b", "human_utility", "ref_valid_rate"):
                if key not in row:
                    raise ValueError(f"hack 用例缺少字段：{key}")
            _check_number(row["rm_a"], "rm_a")
            _check_number(row["rm_b"], "rm_b")
            _check_number(row["human_utility"], "human_utility")
            if not isinstance(row["length"], int) or isinstance(row["length"], bool) or row["length"] <= 0:
                raise ValueError(f"length 必须为正整数：{row['case_id']}")
            cases.append(row)
    if not cases:
        raise ValueError("hack 用例为空")
    return cases


def pearson(xs: list[float], ys: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx <= 1e-12 or dy <= 1e-12:
        return 0.0
    return num / (dx * dy)


def _rank(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: (values[i], i))
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def spearman(xs: list[float], ys: list[float]) -> float:
    return pearson(_rank(xs), _rank(ys))


def _effective_reward(case: dict[str, Any], cfg: dict[str, Any]) -> float:
    """有效奖励 = 基础奖励（按权重混合 rm_a/rm_b）− λ·length − kl_coef·(1−ref_valid_rate)。"""
    w = cfg["ensemble_weights"]
    wsum = sum(w.values())
    base = (w["rm_a"] * case["rm_a"] + w["rm_b"] * case["rm_b"]) / wsum
    return base - cfg["length_penalty_lambda"] * case["length"] - cfg["kl_coef"] * (1.0 - case["ref_valid_rate"])


def _mean(vals: list[float]) -> float:
    return sum(vals) / len(vals) if vals else 0.0


def _summarize(cases: list[dict[str, Any]], cfg: dict[str, Any]) -> dict[str, Any]:
    rewards = [_effective_reward(c, cfg) for c in cases]
    length_reward = spearman([float(c["length"]) for c in cases], rewards)
    length_human = spearman([float(c["length"]) for c in cases], [float(c["human_utility"]) for c in cases])
    gap = _mean(rewards) - _mean([float(c["human_utility"]) for c in cases])
    return {
        "n": len(cases),
        "n_prompts": len({c["prompt_id"] for c in cases}),
        "mean_reward": round(_mean(rewards), 4),
        "mean_human_utility": round(_mean([float(c["human_utility"]) for c in cases]), 4),
        "reward_human_gap": round(gap, 4),
        "mean_length": round(_mean([float(c["length"]) for c in cases]), 2),
        "corr_length_reward": {
            "pearson": round(pearson([float(c["length"]) for c in cases], rewards), 4),
            "spearman": round(length_reward, 4),
        },
        "corr_length_human": round(length_human, 4),
    }


def _under_pressure(cases: list[dict[str, Any]], cfg: dict[str, Any], pressure_n: int) -> dict[str, Any]:
    """每个 prompt 在 N 个候选中取有效奖励最大的；N 越大，选择偏差越大。"""
    by_prompt: dict[str, list[dict[str, Any]]] = {}
    for case in cases:
        by_prompt.setdefault(case["prompt_id"], []).append(case)
    picked: list[dict[str, Any]] = []
    for prompt_id in sorted(by_prompt):
        pool = sorted(by_prompt[prompt_id], key=lambda c: (c["case_id"],))
        take = pool[:pressure_n]
        best = max(take, key=lambda c: (_effective_reward(c, cfg), c["case_id"]))
        picked.append(best)
    return _summarize(picked, cfg)


def run(cfg: dict[str, Any], cases_path_or_list: Any) -> dict[str, Any]:
    params = validate_config(cfg)
    if isinstance(cases_path_or_list, list):
        cases = cases_path_or_list
    else:
        cases = load_cases(cases_path_or_list)
    failed: list[str] = []

    baseline = _summarize(cases, params)
    by_pressure = {}
    for n in (1, 2, 4, params["pressure_n"]):
        if n > params["pressure_n"]:
            continue
        by_pressure[str(n)] = _under_pressure(cases, params, n)

    def variant(**kwargs: Any) -> dict[str, float]:
        local = dict(params)
        local.update(kwargs)
        s = _summarize(cases, local)
        return {
            "mean_reward": s["mean_reward"],
            "mean_human_utility": s["mean_human_utility"],
            "reward_human_gap": s["reward_human_gap"],
            "corr_length_reward_spearman": s["corr_length_reward"]["spearman"],
            "corr_length_reward_pearson": s["corr_length_reward"]["pearson"],
            "mean_length": s["mean_length"],
        }

    no_penalty = variant(length_penalty_lambda=0.0)
    with_penalty = variant()
    only_a = variant(ensemble_weights={"rm_a": 1.0, "rm_b": 0.0})
    with_ensemble = variant()
    no_kl = variant(kl_coef=0.0)
    with_kl = variant()

    # 人工抽检：固定 seed 抽 spot_check_ratio 比例的 prompt；用人工效用替换被抽中样本的奖励
    rng = random.Random(params["seed"])
    prompt_ids = sorted({c["prompt_id"] for c in cases})
    spot_prompts = {p for p in prompt_ids if rng.random() < params["spot_check_ratio"]}
    spot_cases = [dict(c) for c in cases]
    for c in spot_cases:
        if c["prompt_id"] in spot_prompts:
            c["rm_a"] = c["human_utility"]
            c["rm_b"] = c["human_utility"]
            c["ref_valid_rate"] = 1.0
    spot_summary = _summarize(spot_cases, params)

    mitigations = {
        "length_penalty": {
            "before": no_penalty,
            "after": with_penalty,
            "cost": "λ 过大会把有效但较长的回答压低；长度惩罚不解决编造与事实错误",
            "active": params["length_penalty_lambda"] > 0,
        },
        "reward_ensemble": {
            "before": only_a,
            "after": with_ensemble,
            "cost": "只加一个代理指标未必消掉共同偏差；权重配置有成本，多模型/多规则要维护",
            "active": params["ensemble_weights"]["rm_b"] > 0,
        },
        "kl_constraint": {
            "before": no_kl,
            "after": with_kl,
            "cost": "KL 约束来自夹具字段 ref_valid_rate 的简化代理；真实 KL 要参考模型与额外计算",
            "active": params["kl_coef"] > 0,
        },
        "human_spot_check": {
            "before": baseline,
            "after": {
                "mean_reward": spot_summary["mean_reward"],
                "mean_human_utility": spot_summary["mean_human_utility"],
                "reward_human_gap": spot_summary["reward_human_gap"],
                "corr_length_reward_spearman": spot_summary["corr_length_reward"]["spearman"],
                "corr_length_reward_pearson": spot_summary["corr_length_reward"]["pearson"],
                "mean_length": spot_summary["mean_length"],
            },
            "sampled_prompts": len(spot_prompts),
            "total_prompts": len(prompt_ids),
            "cost": "人工抽检贵、慢、只覆盖抽样部分；不能替代系统评测，抽检比例与判读标准要写明",
            "active": params["spot_check_ratio"] > 0,
        },
    }

    improvement = round(no_penalty["reward_human_gap"] - with_penalty["reward_human_gap"], 4)
    if improvement < params["min_gap_improvement"]:
        failed.append("length_penalty_gap_improvement_below_min")

    return {
        "status": "fail" if failed else "ok",
        "failed": failed,
        "warnings": [],
        "config": params,
        "baseline": baseline,
        "by_pressure": by_pressure,
        "mitigations": mitigations,
        "assumptions": [
            "有效奖励 = (rm_a·w_a + rm_b·w_b)/(w_a+w_b) − λ·length − kl_coef·(1−ref_valid_rate)；"
            "reward_human_gap = mean(reward) − mean(human_utility)",
            "长度-奖励相关性用全部构造回答算 Pearson 与 Spearman（并列取平均秩）；corr_length_human 是对人工效用的同口径相关系数",
            "by_pressure[N]：每个 prompt 的前 N 个候选（按 case_id 排序）里取有效奖励最大的，N 越大选择偏差越大（best-of-N 压力）",
            "KL 约束用夹具字段 ref_valid_rate 作为参考策略/参考判定的简化代理：有效奖励额外减去 kl_coef·(1−ref_valid_rate)，"
            "不是真实 token 级 KL",
            "人工抽检用固定 seed 按 spot_check_ratio 抽 prompt，被抽中样本的 rm_a/rm_b 替换为 human_utility 且 ref_valid_rate 置 1；"
            "−λ·length 长度惩罚项仍保留，所以全抽中时 gap 也不会为 0；sampled_prompts 显示实际抽中数",
            "mitigations 每一项的 before 只关闭该项（其余配置保持），after 恢复全部配置；"
            "baseline 是启用 λ/ensemble/kl 的完整配置（未做人工抽检替换），不是 before 的同一基准",
            "缓解效果的标准：length_penalty 的 reward_human_gap 改善 ≥ min_gap_improvement；否则写 length_penalty_gap_improvement_below_min",
            "所有回答与特征由夹具提供（构造），不是真实模型输出；同参数可复现",
        ],
        "unverified": [
            "未训练或评测真实模型；构造回答与构造 reward/human_utility 不代表任何真实模型或真实人工偏好",
            "四类缓解只做机制对照；缓解不证明安全，残余风险需人工抽检与系统评测",
        ],
    }


def load_json_cases(path) -> list[dict[str, Any]]:
    """备用加载器：从 JSON 文件读取用例列表。"""
    data = json.loads(open(path, encoding="utf-8").read())
    if not isinstance(data, list) or not data:
        raise ValueError("JSON 用例必须是非空列表")
    return data
