"""第 25 章：A/B 教学模拟——先随机分组，再生成结局。

默认场景是 P1 定价预演的卖家侧实验：listing 级、4,000/组、
control 不显示参考价、treatment 显示参考价。数据在运行时生成，
不落盘；它是构造模拟，不是平台真实实验。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from inference import (
    odds_ratio,
    relative_lift,
    risk_difference_ci,
    two_proportion_ztest,
)


@dataclass(frozen=True)
class ABConfig:
    """A/B 模拟参数；默认值对应 §6.7 的教学设定。"""

    n_per_arm: int = 4000
    p_control: float = 0.10
    p_treatment: float = 0.125
    seed: int = 42

    def __post_init__(self) -> None:
        if self.n_per_arm <= 0:
            raise ValueError("n_per_arm must be > 0")
        if not 0.0 <= self.p_control <= 1.0:
            raise ValueError("p_control must be in [0, 1]")
        if not 0.0 <= self.p_treatment <= 1.0:
            raise ValueError("p_treatment must be in [0, 1]")
        if self.seed < 0:
            raise ValueError("seed must be >= 0")


def assign_groups(config: ABConfig, rng: np.random.Generator) -> np.ndarray:
    """把 2×n_per_arm 个 listing 随机分成等量的 control/treatment。"""
    labels = np.concatenate(
        [np.zeros(config.n_per_arm, dtype=np.int8), np.ones(config.n_per_arm, dtype=np.int8)]
    )
    rng.shuffle(labels)
    return labels


def simulate_ab(
    config: ABConfig = ABConfig(),
    rng: np.random.Generator | None = None,
) -> pd.DataFrame:
    """一次随机对照模拟：先分组，再按组概率生成 0/1 结局。"""
    generator = rng if rng is not None else np.random.default_rng(config.seed)
    groups = assign_groups(config, generator)
    probabilities = np.where(
        groups == 1,
        config.p_treatment,
        config.p_control,
    )
    converted = (generator.random(groups.size) < probabilities).astype(np.int8)
    total = groups.size
    return pd.DataFrame(
        {
            "listing_id": [f"L{i:05d}" for i in range(1, total + 1)],
            "group": np.where(groups == 1, "treatment", "control"),
            "converted": converted,
        }
    )


def summarize_ab(data: pd.DataFrame) -> dict[str, float | str]:
    """汇总 A/B：两组率、差异、区间、p 值、效应量与决策。"""
    required = {"group", "converted"}
    if not required.issubset(data.columns):
        raise ValueError(f"data must contain {sorted(required)}")
    if not data["group"].isin(["control", "treatment"]).all():
        raise ValueError("group must be control/treatment")
    if not data["converted"].isin([0, 1]).all():
        raise ValueError("converted must be 0/1")

    control = data.loc[data["group"].eq("control"), "converted"]
    treatment = data.loc[data["group"].eq("treatment"), "converted"]
    n_control, n_treatment = int(control.size), int(treatment.size)
    x_control, x_treatment = int(control.sum()), int(treatment.sum())

    test = two_proportion_ztest(x_treatment, n_treatment, x_control, n_control)
    interval = risk_difference_ci(x_treatment, n_treatment, x_control, n_control)
    p_control = x_control / n_control
    p_treatment = x_treatment / n_treatment
    return {
        "n_control": float(n_control),
        "n_treatment": float(n_treatment),
        "x_control": float(x_control),
        "x_treatment": float(x_treatment),
        "p_control": p_control,
        "p_treatment": p_treatment,
        "diff": float(test["diff"]),
        "relative_lift": float(relative_lift(p_treatment, p_control)),
        "odds_ratio": float(
            odds_ratio(
                x_treatment,
                n_treatment - x_treatment,
                x_control,
                n_control - x_control,
            )
        ),
        "pooled_se": float(test["pooled_se"]),
        "z": float(test["z"]),
        "p_value": float(test["p_value"]),
        "ci_low": float(interval["low"]),
        "ci_high": float(interval["high"]),
    }


def decide(
    summary: dict[str, float | str],
    threshold: float = 0.01,
    alpha: float = 0.05,
    guardrail_ok: bool | None = None,
) -> str:
    """按预设规则给一句决策；护栏未知时只给“待确认”，不直接 ship。"""
    p_value = float(summary["p_value"])
    low = float(summary["ci_low"])
    if p_value >= alpha:
        return "not_significant: 继续实验或增加样本"
    if low < threshold:
        return "significant_below_threshold: 统计显著但未过业务阈值，继续评估"
    if guardrail_ok is None:
        return "ship_pending_guardrail: 统计门槛通过，待护栏确认"
    if not guardrail_ok:
        return "guardrail_regression: 护栏变差，不上线"
    return "ship: 统计门槛通过且护栏未变差"


def peeking_simulation(
    n_per_arm: int = 4000,
    p: float = 0.10,
    look_every: int = 500,
    trials: int = 200,
    alpha: float = 0.05,
    seed: int = 42,
) -> dict[str, float]:
    """L3：H0 下反复偷看，统计至少一次 p<alpha 的比例。"""
    if n_per_arm <= 0 or look_every <= 0 or trials <= 0:
        raise ValueError("n_per_arm, look_every, trials must be > 0")
    if not 0.0 <= p <= 1.0:
        raise ValueError("p must be in [0, 1]")
    rng = np.random.default_rng(seed)
    false_positive = 0
    looks = list(range(look_every, n_per_arm + 1, look_every))
    for _ in range(trials):
        outcomes = (rng.random(2 * n_per_arm) < p).astype(np.int8)
        control = outcomes[:n_per_arm]
        treatment = outcomes[n_per_arm:]
        for k in looks:
            x_c = int(control[:k].sum())
            x_t = int(treatment[:k].sum())
            pooled = (x_c + x_t) / (2 * k)
            if pooled in (0.0, 1.0):
                continue
            se = math.sqrt(pooled * (1.0 - pooled) * (2.0 / k))
            z = (x_t / k - x_c / k) / se
            p_value = math.erfc(abs(z) / math.sqrt(2.0))
            if p_value < alpha:
                false_positive += 1
                break
    return {
        "trials": float(trials),
        "false_positive": float(false_positive),
        "false_positive_rate": false_positive / trials,
        "looks": float(len(looks)),
    }


def power_simulation(
    n_per_arm: int = 4000,
    p_control: float = 0.10,
    p_treatment: float = 0.125,
    trials: int = 200,
    alpha: float = 0.05,
    seed: int = 42,
) -> dict[str, float]:
    """L3：在给定真实效应下，估计拒绝 H0 的比例（功效）。"""
    if n_per_arm <= 0 or trials <= 0:
        raise ValueError("n_per_arm and trials must be > 0")
    if not 0.0 <= p_control <= 1.0 or not 0.0 <= p_treatment <= 1.0:
        raise ValueError("p_control and p_treatment must be in [0, 1]")
    rng = np.random.default_rng(seed)
    rejected = 0
    for _ in range(trials):
        x_c = int(rng.binomial(n_per_arm, p_control))
        x_t = int(rng.binomial(n_per_arm, p_treatment))
        pooled = (x_c + x_t) / (2 * n_per_arm)
        if pooled in (0.0, 1.0):
            continue
        se = math.sqrt(pooled * (1.0 - pooled) * (2.0 / n_per_arm))
        z = (x_t / n_per_arm - x_c / n_per_arm) / se
        if math.erfc(abs(z) / math.sqrt(2.0)) < alpha:
            rejected += 1
    return {
        "n_per_arm": float(n_per_arm),
        "trials": float(trials),
        "rejected": float(rejected),
        "power": rejected / trials,
    }
