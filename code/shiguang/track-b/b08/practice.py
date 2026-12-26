"""b08 练习起点：照 TODO 补函数；tests/test_practice.py 默认逐条 skip。"""

from __future__ import annotations


def woe_value(bad_rate: float, good_rate: float, eps: float = 1e-6) -> float:
    """TODO 1：WOE = ln(坏占比 / 好占比)；两项先各自取 max(x, eps) 防除零/对数零。"""
    raise NotImplementedError("TODO 1: woe_value")


def psi_value(base_rates: list[float], current_rates: list[float], eps: float = 1e-6) -> float:
    """TODO 2：PSI = Σ(当前占比 − 基线占比) × ln(当前占比 ÷ 基线占比)；空桶占比先取 max(x, eps)。"""
    raise NotImplementedError("TODO 2: psi_value")


def ring_score_quick(device_share: float, shared_neighbors: float, cc_size: float) -> float:
    """TODO 3：团伙关系分（0–1），与 graph.ring_score 同口径：
    device_part = min(max(device_share−1, 0)/3, 1)，
    neighbor_part = min(max(shared_neighbors, 0)/3, 1)，
    comp_part = min(max(cc_size−1, 0)/5, 1)，
    结果 = 0.35*device_part + 0.4*neighbor_part + 0.25*comp_part。
    """
    raise NotImplementedError("TODO 3: ring_score_quick")


def threshold_cost(missed: int, false_alarm: int, cost_fn: float, cost_fp: float) -> float:
    """TODO 4：漏报代价 + 误报代价 = missed * cost_fn + false_alarm * cost_fp。"""
    raise NotImplementedError("TODO 4: threshold_cost")


def reweight_approved(approval_rate: float) -> float:
    """TODO 5：拒绝推断分层重加权系数 = 1 / approval_rate（approval_rate ≤ 0 时返回 1.0）。"""
    raise NotImplementedError("TODO 5: reweight_approved")


__all__ = ["psi_value", "reweight_approved", "ring_score_quick", "threshold_cost", "woe_value"]
