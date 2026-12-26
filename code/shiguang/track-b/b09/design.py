"""b09 实验设计、分流、SRM、样本量与 AA 模拟。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
哈希分流、分层随机、SRM 检验、样本量/功效与 AA 模拟只作教学最小实现；
SRM p 值用 stats.srm_p_value（卡方），样本量与功效用解析近似，AA 模拟固定内部 seed。
"""

from __future__ import annotations

import hashlib
from typing import Any, Sequence

import numpy as np

import stats
from data import AA_SEED

DEFAULT_SALT = "b09-bucket-salt"
SRM_ALPHA = 0.001
AA_ITERATIONS = 2000
AA_N_PER_ARM = 500
AA_BASE_RATE = 0.10


def bucket_hash(unit_id: str, salt: str = DEFAULT_SALT) -> float:
    """按 unit_id + salt 稳定哈希到 [0, 1)：同一单位多次请求落在同一桶。"""
    digest = hashlib.sha256(f"{salt}:{unit_id}".encode("utf-8")).hexdigest()
    return int(digest[:16], 16) / float(1 << 64)


def assign_bucket(unit_id: str, salt: str = DEFAULT_SALT, treatment_share: float = 0.5) -> str:
    """哈希分桶：hash < treatment_share 为 treatment，否则 control。"""
    return "treatment" if bucket_hash(unit_id, salt) < treatment_share else "control"


def assign_units_hash(unit_ids: Sequence[str], salt: str = DEFAULT_SALT) -> list[str]:
    """对一组 unit_id 做哈希分流，返回与输入等长的分组标签。"""
    return [assign_bucket(unit_id, salt) for unit_id in unit_ids]


def stratified_random(units: Sequence[dict[str, Any]], strat_key: str = "stratum", seed: int = 9102) -> list[str]:
    """分层随机分配：每层内按设计比例（0.5/0.5）随机 shuffle，返回与输入等长的分组标签。"""
    rng = np.random.default_rng(seed)
    labels = ["control"] * len(units)
    strata: dict[str, list[int]] = {}
    for index, unit in enumerate(units):
        strata.setdefault(str(unit.get(strat_key, "")), []).append(index)
    for indices in strata.values():
        half = len(indices) // 2
        local = ["control"] * half + ["treatment"] * (len(indices) - half)
        rng.shuffle(local)
        for index, label in zip(indices, local):
            labels[index] = label
    return labels


def srm_check(
    control_count: int,
    treatment_count: int,
    expected_ratio: float = 0.5,
    alpha: float = SRM_ALPHA,
) -> dict[str, Any]:
    """SRM 检验：观测计数 vs 设计比例（默认 50/50）的卡方检验。"""
    if control_count < 0 or treatment_count < 0:
        raise ValueError("计数不能为负")
    total = int(control_count + treatment_count)
    if total <= 0:
        return {
            "status": "skip",
            "reason": "总样本量为 0，无法检验 SRM",
            "control_count": int(control_count),
            "treatment_count": int(treatment_count),
            "expected_ratio": expected_ratio,
            "p_value": None,
        }
    observed = [int(control_count), int(treatment_count)]
    probs = [1.0 - expected_ratio, expected_ratio]
    p_value = stats.srm_p_value(observed, probs)
    observed_ratio = treatment_count / total
    status = "invalid_srm" if p_value < alpha else "ok"
    return {
        "status": status,
        "expected_ratio": expected_ratio,
        "control_count": int(control_count),
        "treatment_count": int(treatment_count),
        "observed_treatment_ratio": observed_ratio,
        "chi_square": float(
            (control_count - total * (1.0 - expected_ratio)) ** 2 / (total * (1.0 - expected_ratio))
            + (treatment_count - total * expected_ratio) ** 2 / (total * expected_ratio)
        ),
        "p_value": p_value,
        "alpha": alpha,
        "reason": "比例偏离设计值" if status == "invalid_srm" else "比例符合设计",
    }


def sample_size(
    base_rate: float,
    mde_abs: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> dict[str, Any]:
    """样本量与功效：每组所需样本量、对应功效、以及 MDE 变小时的样本量对照。"""
    per_arm = stats.required_sample_size_per_arm(base_rate, mde_abs, alpha, power)
    actual_power = stats.two_proportion_power(base_rate, base_rate + mde_abs, per_arm, alpha)
    rows = []
    for factor in (0.5, 1.0, 1.5):
        mde = round(mde_abs * factor, 10)
        rows.append(
            {
                "mde_abs": mde,
                "n_per_arm": stats.required_sample_size_per_arm(base_rate, mde, alpha, power),
            }
        )
    return {
        "base_rate": base_rate,
        "mde_abs": mde_abs,
        "alpha": alpha,
        "power_target": power,
        "n_per_arm": per_arm,
        "total_n": per_arm * 2,
        "achieved_power": actual_power,
        "mde_sensitivity": rows,
        "note": "解析近似，仅作教学演示；真实样本量需结合分流、周期与业务约束",
    }


def aa_simulation(
    n_per_arm: int = AA_N_PER_ARM,
    base_rate: float = AA_BASE_RATE,
    alpha: float = 0.05,
    iterations: int = AA_ITERATIONS,
    seed: int = AA_SEED,
) -> dict[str, Any]:
    """AA 检验模拟：两组同一版本、无真实差异，重复抽样看假阳性率是否接近 α。"""
    if n_per_arm <= 0 or iterations <= 0:
        raise ValueError("n_per_arm 与 iterations 必须为正")
    rng = np.random.default_rng(seed)
    false_positive = 0
    p_values: list[float] = []
    diffs: list[float] = []
    for _ in range(int(iterations)):
        first = int(rng.binomial(n_per_arm, base_rate))
        second = int(rng.binomial(n_per_arm, base_rate))
        result = stats.two_proportion_test(first, n_per_arm, second, n_per_arm, alpha=alpha)
        p_values.append(float(result["p_value"]))
        diffs.append(float(result["diff"]))
        if result["p_value"] < alpha:
            false_positive += 1
    rate = false_positive / iterations
    standard_error = (alpha * (1.0 - alpha) / iterations) ** 0.5
    return {
        "n_per_arm": int(n_per_arm),
        "base_rate": base_rate,
        "alpha": alpha,
        "iterations": int(iterations),
        "false_positive_rate": rate,
        "false_positive_count": false_positive,
        "expected_rate": alpha,
        "two_se_band": [alpha - 2.0 * standard_error, alpha + 2.0 * standard_error],
        "mean_diff": float(sum(diffs) / len(diffs)),
        "within_band": 0.0 <= rate <= 0.15,
        "seed": int(seed),
        "note": "AA 模拟无真实差异；假阳性率在 α 附近属正常，明显偏高要先查分流与检验口径",
    }


__all__ = [
    "DEFAULT_SALT",
    "aa_simulation",
    "assign_bucket",
    "assign_units_hash",
    "bucket_hash",
    "sample_size",
    "srm_check",
    "stratified_random",
]
