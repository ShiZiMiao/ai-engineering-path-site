"""b09 合成实验与观察性夹具（运行时生成）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
固定内部 GEN_SEED=9101（AA 模拟使用 AA_SEED=9121）；实验单位 6,000（两个分层各 3,000），
日汇总 14 行，观察性面板 12,000（平行趋势 6,000 + 预趋势违例 6,000）。
ID 用泛化顺序编号（XU.. / XR.. / XO..），前缀口径是“开头连续字母”的字母 token，
与已登记教学集的字母 token 逐 token 比对不重叠，不使用已登记教学集的 ID 前缀；
本章使用独立运行时合成夹具，不复用基础册第 25 章预演的字段、seed 与读数。
实验假设、分流比例、主指标/护栏事件、阈值与观察性面板都只是教学假设与合成夹具参数，
不写真实公司、商品、用户或平台规则；所有读数只作本机复跑演示。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

GEN_SEED = 9101
AA_SEED = 9121
N_UNITS_PER_STRATUM = 3000
N_UNITS = N_UNITS_PER_STRATUM * 2
STRATA = ["low_base", "high_base"]
SEGMENTS = ["core", "high_intent", "low_intent"]
SEGMENT_PROBS = [0.50, 0.20, 0.30]
N_DAYS = 14
EARLY_DAYS = (1, 3)
LATE_DAYS = (10, 14)
N_OBS_PER_SCENARIO = 6000
PRETREND_WARNING_THRESHOLD = 0.07
# ID 前缀清单与已登记前缀（“开头连续字母”口径）；测试逐 token 断言不重叠。
PREFIXES = ["XU", "XR", "XO"]
REGISTERED_PREFIXES = [
    "R",
    "U",
    "E",
    "F",
    "K",
    "L",
    "S",
    "G",
    "X",
    "IM",
    "C",
    "OC",
    "EV",
    "PR",
    "IP",
    "Q",
    "SM",
    "FAM",
    "RU",
    "RD",
    "RI",
    "RE",
    "RC",
]
# 教学构造参数（不是平台规则或真实业务比率）：
BASE_RATE = {"low_base": 0.06, "high_base": 0.12}
SEGMENT_UPLIFT = {"core": 0.04, "high_intent": 0.25, "low_intent": 0.0}
NOVELTY_EARLY_SHIFT = 0.08
NOVELTY_LATE_SHIFT = -0.07
# 护栏事件（负反馈/投诉类合成教学字段）：处理组略高，用于演示护栏退化一票否决。
GUARDRAIL_FIELD = "negative_feedback"
GUARDRAIL_RATE_CONTROL = 0.030
GUARDRAIL_RATE_TREATMENT_DEGRADED = 0.048
GUARDRAIL_RATE_TREATMENT_CLEAN = 0.026
# 观察性面板：低基线层更常被处理，合并比较出现辛普森反转；平行趋势与违例两种构造。
OBS_BASE = {"low": 0.10, "high": 0.40}
OBS_TREATED_PROB = {"low": 0.8, "high": 0.2}
OBS_EFFECT = 0.10
OBS_PRETREND_SHIFT = 0.14
OBS_VIOLATION_POST = 0.12


@dataclass
class Fixture:
    units: list[dict[str, Any]]
    clean_units: list[dict[str, Any]]
    daily: list[dict[str, Any]]
    observational: list[dict[str, Any]]
    mismatched_units: list[dict[str, Any]]
    seed: int = GEN_SEED


def leading_token(value: str) -> str:
    """ID 前缀按开头连续字母判定：XU0001 -> XU、R0001 -> R。"""
    token = ""
    for char in str(value):
        if char.isalpha():
            token += char
        else:
            break
    return token


def prefixes_ok(ids: list[str]) -> bool:
    tokens = {leading_token(value) for value in ids}
    return tokens == set(PREFIXES) and not (tokens & set(REGISTERED_PREFIXES))


def _novelty_shift(day: int) -> float:
    if EARLY_DAYS[0] <= day <= EARLY_DAYS[1]:
        return NOVELTY_EARLY_SHIFT
    if LATE_DAYS[0] <= day <= LATE_DAYS[1]:
        return NOVELTY_LATE_SHIFT
    return 0.0


def _assign_split(units: list[dict[str, Any]]) -> None:
    """在每个（分组 × 分群）单元集合内按顺序前半 train、后半 eval，保证两段分布接近。"""
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for unit in units:
        groups.setdefault((str(unit["bucket"]), str(unit["segment"])), []).append(unit)
    for members in groups.values():
        half = len(members) // 2
        for index, unit in enumerate(members):
            unit["split"] = "train" if index < half else "eval"


def _assign_guardrail(units: list[dict[str, Any]], control_rate: float, treatment_rate: float, seed: int) -> None:
    """按固定数量在对照组/处理组内随机放置合成教学护栏事件，保证两组占比确定。"""
    rng = np.random.default_rng(seed)
    for bucket, rate in (("control", control_rate), ("treatment", treatment_rate)):
        indices = [index for index, unit in enumerate(units) if unit["bucket"] == bucket]
        count = int(round(rate * len(indices)))
        if count <= 0:
            continue
        chosen = rng.choice(indices, size=count, replace=False)
        for index in chosen:
            units[int(index)][GUARDRAIL_FIELD] = 1


def _base_units(seed: int) -> list[dict[str, Any]]:
    """生成实验单位的基础字段：分层内精确等量随机分流，主指标按分群/天构造。"""
    rng = np.random.default_rng(seed)
    units: list[dict[str, Any]] = []
    index = 0
    for stratum in STRATA:
        half = N_UNITS_PER_STRATUM // 2
        labels = ["control"] * half + ["treatment"] * (N_UNITS_PER_STRATUM - half)
        rng.shuffle(labels)
        for local in range(N_UNITS_PER_STRATUM):
            index += 1
            segment = str(rng.choice(SEGMENTS, p=SEGMENT_PROBS))
            day = int(rng.integers(1, N_DAYS + 1))
            label = labels[local]
            rate = BASE_RATE[stratum]
            if label == "treatment":
                rate += SEGMENT_UPLIFT[segment] + _novelty_shift(day)
            rate = min(max(rate, 0.0), 1.0)
            conversion = int(rng.random() < rate)
            units.append(
                {
                    "unit_id": f"XU{index:04d}",
                    "stratum": stratum,
                    "segment": segment,
                    "bucket": label,
                    "day": day,
                    "conversion": conversion,
                    GUARDRAIL_FIELD: 0,
                    "split": "train",
                }
            )
    _assign_split(units)
    return units


def summarize_daily(units: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """按天汇总主指标，生成 XR 日记录（供新奇/首因时间窗阅读）。"""
    daily: list[dict[str, Any]] = []
    for day in range(1, N_DAYS + 1):
        rows = [unit for unit in units if int(unit["day"]) == day]
        control = [int(unit["conversion"]) for unit in rows if unit["bucket"] == "control"]
        treatment = [int(unit["conversion"]) for unit in rows if unit["bucket"] == "treatment"]
        control_rate = sum(control) / len(control) if control else 0.0
        treatment_rate = sum(treatment) / len(treatment) if treatment else 0.0
        daily.append(
            {
                "day_id": f"XR{day:04d}",
                "day": day,
                "n_control": len(control),
                "n_treatment": len(treatment),
                "control_rate": control_rate,
                "treatment_rate": treatment_rate,
                "diff": treatment_rate - control_rate,
            }
        )
    return daily


def generate_observational(seed: int = GEN_SEED + 1) -> list[dict[str, Any]]:
    """生成合成观察性面板：平行趋势与预趋势违例两种场景，低基线层更常被处理。"""
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    index = 0
    for scenario in ("parallel", "violation"):
        for _ in range(N_OBS_PER_SCENARIO):
            index += 1
            segment = "low" if rng.random() < 0.5 else "high"
            treated = int(rng.random() < OBS_TREATED_PROB[segment])
            base = OBS_BASE[segment]
            pre1_rate = base
            pre2_rate = base
            post_rate = base
            if scenario == "parallel":
                if treated:
                    post_rate = base + OBS_EFFECT
            else:
                if treated:
                    pre2_rate = base + OBS_PRETREND_SHIFT
                    post_rate = base + OBS_VIOLATION_POST
            rows.append(
                {
                    "unit_id": f"XO{index:04d}",
                    "scenario": scenario,
                    "segment": segment,
                    "treated": treated,
                    "pre1": int(rng.random() < pre1_rate),
                    "pre2": int(rng.random() < pre2_rate),
                    "post": int(rng.random() < post_rate),
                }
            )
    return rows


def mismatched_buckets(units: list[dict[str, Any]], flip_count: int = 300) -> list[dict[str, Any]]:
    """故意把部分处理组单元改成对照组：供 SRM 检验的失配夹具。"""
    mismatched = [dict(unit) for unit in units]
    flipped = 0
    for unit in mismatched:
        if unit["bucket"] == "treatment" and flipped < flip_count:
            unit["bucket"] = "control"
            flipped += 1
    return mismatched


def generate(seed: int = GEN_SEED) -> Fixture:
    """运行时生成全部合成夹具；同一 seed 两次生成完全一致。"""
    units = _base_units(seed)
    degraded = [dict(unit) for unit in units]
    clean = [dict(unit) for unit in units]
    _assign_guardrail(
        degraded,
        GUARDRAIL_RATE_CONTROL,
        GUARDRAIL_RATE_TREATMENT_DEGRADED,
        seed + 10,
    )
    _assign_guardrail(
        clean,
        GUARDRAIL_RATE_CONTROL,
        GUARDRAIL_RATE_TREATMENT_CLEAN,
        seed + 20,
    )
    daily = summarize_daily(degraded)
    observational = generate_observational(seed + 1)
    mismatched = mismatched_buckets(degraded)
    return Fixture(
        units=degraded,
        clean_units=clean,
        daily=daily,
        observational=observational,
        mismatched_units=mismatched,
        seed=seed,
    )


__all__ = [
    "AA_SEED",
    "EARLY_DAYS",
    "Fixture",
    "GEN_SEED",
    "GUARDRAIL_FIELD",
    "GUARDRAIL_RATE_CONTROL",
    "GUARDRAIL_RATE_TREATMENT_DEGRADED",
    "LATE_DAYS",
    "N_DAYS",
    "N_UNITS",
    "OBS_EFFECT",
    "PREFIXES",
    "PRETREND_WARNING_THRESHOLD",
    "REGISTERED_PREFIXES",
    "SEGMENTS",
    "STRATA",
    "generate",
    "generate_observational",
    "leading_token",
    "mismatched_buckets",
    "prefixes_ok",
    "summarize_daily",
]
