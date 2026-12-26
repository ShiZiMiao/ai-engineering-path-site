"""b07 概率校准与业务阈值：等宽分箱读数、Platt scaling、Isotonic regression、按代价选阈值。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
可靠性图与 Brier 的定义回链基础册第 29 章 L3；ECE 定义见《评测体系》“指标落地：阈值、置信区间与成本”一节
（基础册第 29 章未讲 ECE）。本文件只做广告语境的最小重现：在独立校准集上拟合分数→概率映射，在测试段评估；
固定校准集，不把测试段当校准集，也不拿测试段调阈值；不是生产校准库。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from metrics import calibration_summary

EPS = 1e-6
PLATT_MAX_ITER = 50
PLATT_TOL = 1e-8
# 业务阈值代价（教学假设，不是平台规则）：把一次无效曝光（判展示却未被点）记 1.0，
# 把漏掉一次会点击的展示（判不展示却会点）记 3.0。
# 由这组代价，展示比不展示划算的盈亏平衡概率是 1/(1+3)=0.25：只有 p > 0.25 才值得展示。
# 本夹具点击率在个位数百分比、概率远低于 0.25，所以网格搜索的代价最小解落在上界 1.0
# （selected=0，全不展示），是代价与基数决定的数学结果，不是 bug。
COST_FALSE_SHOW = 1.0
COST_MISSED_CLICK = 3.0
THRESHOLD_GRID = [round(index * 0.005, 3) for index in range(1, 201)]


def _logit(prob: float) -> float:
    clipped = min(max(float(prob), EPS), 1.0 - EPS)
    return math.log(clipped / (1.0 - clipped))


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


@dataclass(frozen=True)
class PlattCalibrator:
    """Platt scaling：在 logit 上拟合仿射映射 sigmoid(a * logit(p) + b)。"""

    a: float
    b: float

    def transform(self, prob: float) -> float:
        return _sigmoid(self.a * _logit(prob) + self.b)


@dataclass(frozen=True)
class IsotonicCalibrator:
    """Isotonic regression：保序回归（PAVA）得到单调分段常值映射。"""

    block_upper: tuple[float, ...]
    block_value: tuple[float, ...]

    def transform(self, prob: float) -> float:
        """在唯一上界上查表：取第一个 upper >= prob 的块；超出两端时取端点值（单调非降）。"""
        if not self.block_upper:
            return float(prob)
        index = int(np.searchsorted(np.asarray(self.block_upper), float(prob), side="left"))
        index = min(index, len(self.block_value) - 1)
        return float(self.block_value[index])


def fit_platt(labels: Sequence[int], probs: Sequence[float]) -> PlattCalibrator:
    """在独立校准集上拟合 Platt 参数（Newton 迭代，带极小 L2 防止发散）。

    输入是原始分/预测概率；先取 logit 再解逻辑回归 a*x+b。
    参数少、样本少时比 Isotonic 稳；映射单调（a > 0 时保序），只能校正概率刻度，
    救不了排序或特征本身。
    """
    if not labels or len(labels) != len(probs):
        raise ValueError("Platt 校准需要非空且等长的 labels 与 probs")
    x = np.asarray([_logit(p) for p in probs], dtype=float)
    y = np.asarray(labels, dtype=float)
    a, b = 1.0, 0.0
    ridge = 1e-6
    for _ in range(PLATT_MAX_ITER):
        z = a * x + b
        p = 1.0 / (1.0 + np.exp(-z))
        grad_a = float(np.sum((p - y) * x)) + ridge * a
        grad_b = float(np.sum(p - y))
        w = p * (1.0 - p)
        hess_aa = float(np.sum(w * x * x)) + ridge
        hess_ab = float(np.sum(w * x))
        hess_bb = float(np.sum(w)) + ridge
        det = hess_aa * hess_bb - hess_ab * hess_ab
        if abs(det) < 1e-12:
            break
        step_a = (hess_bb * grad_a - hess_ab * grad_b) / det
        step_b = (hess_aa * grad_b - hess_ab * grad_a) / det
        a -= step_a
        b -= step_b
        if max(abs(step_a), abs(step_b)) < PLATT_TOL:
            break
    if a <= 0:
        a = 1.0
    return PlattCalibrator(a=float(a), b=float(b))


def fit_isotonic(labels: Sequence[int], probs: Sequence[float]) -> IsotonicCalibrator:
    """保序回归（PAVA，Pool Adjacent Violators Algorithm）：按唯一分数分组的加权均值并合并违规块。

    先把同分样本聚合成 (标签和, 样本数)，再按分数升序做 PAVA；每个分块保存严格递增的
    上界分数与拟合值。比 Platt 灵活，但需要足够样本，小块会过拟合，只能在独立校准集上拟合。
    """
    if not labels or len(labels) != len(probs):
        raise ValueError("Isotonic 校准需要非空且等长的 labels 与 probs")
    grouped: dict[float, list[float]] = {}
    for label, prob in zip(labels, probs):
        score = float(prob)
        entry = grouped.setdefault(score, [0.0, 0.0])
        entry[0] += float(int(label))
        entry[1] += 1.0
    blocks: list[list[float]] = []  # [sum_label, count, upper_score]
    for score in sorted(grouped):
        sum_label, count = grouped[score]
        blocks.append([sum_label, count, score])
        while len(blocks) >= 2 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
            last = blocks.pop()
            blocks[-1][0] += last[0]
            blocks[-1][1] += last[1]
            blocks[-1][2] = max(blocks[-1][2], last[2])
    upper = tuple(block[2] for block in blocks)
    value = tuple(min(max(block[0] / block[1], 0.0), 1.0) for block in blocks)
    return IsotonicCalibrator(block_upper=upper, block_value=value)


def apply_calibrator(calibrator: Any, probs: Sequence[float]) -> list[float]:
    """对一组原始概率应用校准器，返回校准后的概率（裁剪到 [0, 1]）。"""
    return [min(max(float(calibrator.transform(p)), 0.0), 1.0) for p in probs]


def compare_calibrators(
    calib_labels: Sequence[int],
    calib_raw: Sequence[float],
    test_labels: Sequence[int],
    test_raw: Sequence[float],
    n_bins: int = 10,
) -> dict[str, Any]:
    """原始分 / Platt / Isotonic 三组在校准集与测试段上的读数对照。

    校准器只用校准集拟合；测试段只评估一次，不参与拟合与调阈值。
    """
    platt = fit_platt(calib_labels, calib_raw)
    isotonic = fit_isotonic(calib_labels, calib_raw)
    variants = {
        "raw": lambda values: [min(max(float(p), 0.0), 1.0) for p in values],
        "platt": lambda values: apply_calibrator(platt, values),
        "isotonic": lambda values: apply_calibrator(isotonic, values),
    }
    result: dict[str, Any] = {}
    for name, fn in variants.items():
        calib_probs = fn(calib_raw)
        test_probs = fn(test_raw)
        result[name] = {
            "calib": calibration_summary(calib_labels, calib_probs, n_bins=n_bins),
            "test": calibration_summary(test_labels, test_probs, n_bins=n_bins),
            "calib_preds": calib_probs,
            "test_preds": test_probs,
        }
    result["platt_params"] = {"a": round(platt.a, 6), "b": round(platt.b, 6)}
    result["isotonic_blocks"] = len(isotonic.block_value)
    result["calib_n"] = len(calib_labels)
    result["test_n"] = len(test_labels)
    return result


def threshold_cost(labels: Sequence[int], probs: Sequence[float], threshold: float) -> dict[str, Any]:
    """按业务代价评估一个阈值：判展示(=1)但未点击记 COST_FALSE_SHOW，判不展示但会点击记 COST_MISSED_CLICK。"""
    selected = [int(p >= threshold) for p in probs]
    false_show = sum(1 for y, s in zip(labels, selected) if s == 1 and y == 0)
    missed_click = sum(1 for y, s in zip(labels, selected) if s == 0 and y == 1)
    true_click = sum(1 for y, s in zip(labels, selected) if s == 1 and y == 1)
    cost = COST_FALSE_SHOW * false_show + COST_MISSED_CLICK * missed_click
    return {
        "threshold": round(float(threshold), 4),
        "selected": sum(selected),
        "true_click_selected": true_click,
        "false_show": false_show,
        "missed_click": missed_click,
        "total_cost": round(cost, 4),
    }


def select_business_threshold(calib_labels: Sequence[int], calib_probs: Sequence[float]) -> dict[str, Any]:
    """在校准集上按代价网格搜索业务阈值：最小化总代价，平手取较高阈值。

    阈值与校准不是一回事：先校准（让概率像概率），再按误判代价选阈值；
    阈值只在校准集选，在测试段评估一次，不回到测试段调。
    """
    if not calib_labels or len(calib_labels) != len(calib_probs):
        raise ValueError("业务阈值选择需要非空且等长的 labels 与 probs")
    grid = [threshold_cost(calib_labels, calib_probs, t) for t in THRESHOLD_GRID]
    best = min(grid, key=lambda row: (row["total_cost"], -row["threshold"]))
    return {
        "grid": grid,
        "best": best,
        "cost_assumptions": {"false_show": COST_FALSE_SHOW, "missed_click": COST_MISSED_CLICK},
    }
