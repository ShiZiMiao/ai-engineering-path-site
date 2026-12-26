"""b07 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations


def ecpm_cpc(pctr: float, bid: float) -> float:
    """TODO 1：按点击出价的 eCPM：pCTR × bid × 1000（千次曝光口径）。"""
    raise NotImplementedError("TODO 1: ecpm_cpc")


def platt_transform(prob: float, a: float, b: float, eps: float = 1e-6) -> float:
    """TODO 2：Platt 变换：先把 prob 裁剪到 [eps, 1-eps] 取 logit，再算 sigmoid(a × logit + b)。"""
    raise NotImplementedError("TODO 2: platt_transform")


def gsp_click_payment(next_ecpm: float, pctr: float, min_step: float = 0.01) -> float:
    """TODO 3：GSP 每次点击扣费：next_ecpm / 1000 / pctr + min_step（不在这里做封顶）。"""
    raise NotImplementedError("TODO 3: gsp_click_payment")


def pacing_multiplier(
    spend: float,
    budget: float,
    elapsed_fraction: float,
    gain: float = 0.8,
    floor: float = 0.25,
    ceil: float = 1.6,
) -> float:
    """TODO 4：均匀 pacing 乘子：按 (目标累计花费 - 实际花费) / 目标 的相对偏差调节并裁剪到 [floor, ceil]；
    预算为 0 或已耗尽时返回 0.0。
    """
    raise NotImplementedError("TODO 4: pacing_multiplier")


def calibration_bin(prob: float, n_bins: int = 10) -> int:
    """TODO 5：等宽校准分箱下标：min(int(prob * n_bins), n_bins - 1)。"""
    raise NotImplementedError("TODO 5: calibration_bin")


__all__ = ["calibration_bin", "ecpm_cpc", "gsp_click_payment", "pacing_multiplier", "platt_transform"]
