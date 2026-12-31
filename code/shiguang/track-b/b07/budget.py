"""b07 预算控制与流量分配：无 pacing、预算上限、均匀 pacing、频控（教学最小模拟）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
在 `data.generate_auction_stream` 的请求流上按策略逐请求曝光并计费（GFP/GSP）：
- greedy：按即时 eCPM 谁高谁上，不控制节奏；某广告主预算耗尽后退出，其余候选补位。
- budget_cap：再限制每个时段内广告主的消耗不超过“预算 / 时段数”的配额。
- uniform_pacing：按投放进度给候选出价打 pacing 乘子（花费进度领先时压低、落后时放开），
  乘子同时影响排序与扣费（等价于临时调低出价），预算耗尽即退出。进度口径是“已过请求数 /
  总请求数”，不是墙钟或时段序号；请求按 TRAFFIC_WEIGHTS 分到各时段，请求进度与时段进度
  不完全同步，这是本模拟的简化，不代表真实平台的时段节奏。
- freq_cap：在 uniform_pacing 基础上加频控（同一用户与同一广告主在模拟窗口内的曝光上限）。
预算完成度 = 实际花费 / 预算；消耗平滑用各时段花费变异系数与有消耗时段数；
曝光集中度用 HHI（Herfindahl-Hirschman Index，各广告曝光份额的平方和；广告数固定时越接近 1
越集中）与 Top1/Top3 份额（曝光最多的 1 个 / 3 个广告合计占全部曝光比例）；本文件只是教学最小模拟，不是广告服务器或生产竞价系统，
不写平台收入或业务结论。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from auction import Candidate, run_auction
from data import FREQ_CAP_PER_USER_ADVERTISER, N_SEGMENTS

PACING_GAIN = 0.8
PACING_FLOOR = 0.25
PACING_CEIL = 1.6
STRATEGIES = ("greedy", "budget_cap", "uniform_pacing", "freq_cap")


@dataclass(frozen=True)
class BudgetPlan:
    """每个广告主的预算与计费方式。"""

    adv_ids: tuple[str, ...]
    budgets: dict[str, float]
    billing: dict[str, str]


def build_budget_plan(advertisers: Sequence[dict[str, Any]]) -> BudgetPlan:
    adv_ids = tuple(str(row["adv_id"]) for row in advertisers)
    budgets = {str(row["adv_id"]): float(row["budget"]) for row in advertisers}
    billing = {str(row["adv_id"]): str(row["billing"]) for row in advertisers}
    return BudgetPlan(adv_ids=adv_ids, budgets=budgets, billing=billing)


def pacing_multiplier(
    strategy: str,
    spend: float,
    budget: float,
    elapsed_fraction: float,
) -> float:
    """按策略算 pacing 乘子。

    greedy/budget_cap 恒为 1；预算耗尽为 0；uniform_pacing/freq_cap 按
    “目标累计花费（budget × 已过进度）− 实际花费”的相对偏差调节，
    偏差 = (budget × elapsed_fraction − spend) / max(budget × elapsed_fraction, eps)。
    """
    if budget <= 0 or spend >= budget - 1e-9:
        return 0.0
    if strategy in ("greedy", "budget_cap"):
        return 1.0
    target = budget * max(elapsed_fraction, 1e-6)
    error = (target - spend) / max(target, 1e-9)
    return float(np.clip(1.0 + PACING_GAIN * error, PACING_FLOOR, PACING_CEIL))


def _freq_allows(
    user_id: str,
    adv_id: str,
    freq_counts: dict[tuple[str, str], int],
    cap: int = FREQ_CAP_PER_USER_ADVERTISER,
) -> bool:
    """频控：同一用户、同一广告主在模拟窗口内已曝光达到上限的候选暂时不参与。"""
    return freq_counts.get((user_id, adv_id), 0) < cap


def simulate_budget(
    requests: Sequence[dict[str, Any]],
    plan: BudgetPlan,
    strategy: str,
    mechanism: str = "gsp",
    reserve_ecpm: float = 0.0,
) -> dict[str, Any]:
    """在请求流上跑一种预算策略，返回预算完成度、分时段消耗、集中度与收入。

    输入 requests 的每个候选需带 pctr、pcvr（已由调用方按原始分或校准后计算）。
    所有策略共用同一请求流与同一打分（配对比较）；曝光按 GFP/GSP 计费，
    广告主花费按每次曝光的期望成本（payment_per_exposure）从预算中扣除。
    """
    if strategy not in STRATEGIES:
        raise ValueError(f"未知预算策略：{strategy!r}（支持 {STRATEGIES}）")
    total_requests = max(1, len(requests))
    spend: dict[str, float] = {adv_id: 0.0 for adv_id in plan.adv_ids}
    segment_spend = [0.0] * N_SEGMENTS
    segment_spend_by_adv: dict[str, list[float]] = {adv_id: [0.0] * N_SEGMENTS for adv_id in plan.adv_ids}
    exposures_by_ad: dict[str, int] = {}
    exposures_by_adv: dict[str, int] = {adv_id: 0 for adv_id in plan.adv_ids}
    freq_counts: dict[tuple[str, str], int] = {}
    served = 0
    skipped_no_budget = 0
    skipped_freq = 0
    skipped_cap = 0
    for index, request in enumerate(requests):
        segment = int(request["segment"])
        elapsed_fraction = (index + 1) / total_requests
        user_id = str(request["user_id"])
        candidates: list[Candidate] = []
        for row in request["candidates"]:
            adv_id = str(row["adv_id"])
            budget = plan.budgets[adv_id]
            if spend[adv_id] >= budget - 1e-9:
                skipped_no_budget += 1
                continue
            multiplier = pacing_multiplier(strategy, spend[adv_id], budget, elapsed_fraction)
            if multiplier <= 0:
                skipped_no_budget += 1
                continue
            if strategy == "budget_cap" and segment_spend_by_adv[adv_id][segment] >= budget / N_SEGMENTS:
                skipped_cap += 1
                continue
            if strategy == "freq_cap" and not _freq_allows(user_id, adv_id, freq_counts):
                skipped_freq += 1
                continue
            candidates.append(
                Candidate(
                    ad_id=str(row["ad_id"]),
                    adv_id=adv_id,
                    billing=str(row["billing"]),
                    bid=float(row["bid"]) * multiplier,
                    pctr=float(row["pctr"]),
                    pcvr=float(row["pcvr"]),
                )
            )
        if not candidates:
            continue
        outcome = run_auction(candidates, mechanism=mechanism, reserve_ecpm=reserve_ecpm)
        if outcome["winner"] is None:
            continue
        winner_adv = str(outcome["winner_adv_id"])
        payment = float(outcome["payment_per_exposure"])
        remaining_budget = plan.budgets[winner_adv] - spend[winner_adv]
        payment = min(payment, max(remaining_budget, 0.0))
        spend[winner_adv] += payment
        segment_spend[segment] += payment
        segment_spend_by_adv[winner_adv][segment] += payment
        exposures_by_ad[str(outcome["winner"])] = exposures_by_ad.get(str(outcome["winner"]), 0) + 1
        exposures_by_adv[winner_adv] += 1
        if strategy == "freq_cap":
            key = (user_id, winner_adv)
            freq_counts[key] = freq_counts.get(key, 0) + 1
        served += 1
    total_budget = sum(plan.budgets.values())
    total_spend = sum(spend.values())
    nonzero_segments = sum(1 for value in segment_spend if value > 1e-9)
    mean_segment = total_spend / N_SEGMENTS if N_SEGMENTS > 0 else 0.0
    cv = float(np.std(segment_spend) / mean_segment) if mean_segment > 0 else None
    shares = sorted((count / served for count in exposures_by_ad.values() if count > 0), reverse=True) if served else []
    completion_by_adv = {
        adv_id: {
            "spend": round(spend[adv_id], 6),
            "budget": plan.budgets[adv_id],
            "completion": round(spend[adv_id] / plan.budgets[adv_id], 6) if plan.budgets[adv_id] > 0 else None,
            "exposures": exposures_by_adv[adv_id],
        }
        for adv_id in plan.adv_ids
    }
    completions = [row["completion"] for row in completion_by_adv.values() if row["completion"] is not None]
    return {
        "strategy": strategy,
        "mechanism": mechanism,
        "requests": len(requests),
        "served": served,
        "total_budget": round(total_budget, 6),
        "total_spend": round(total_spend, 6),
        "budget_completion": round(total_spend / total_budget, 6) if total_budget > 0 else None,
        "min_advertiser_completion": min(completions) if completions else None,
        "segment_spend": [round(value, 6) for value in segment_spend],
        "segment_spend_cv": round(cv, 6) if cv is not None else None,
        "nonzero_segments": nonzero_segments,
        "hhi": round(sum(share**2 for share in shares), 6) if shares else None,
        "top1_share": round(shares[0], 6) if shares else None,
        "top3_share": round(sum(shares[:3]), 6) if shares else None,
        "active_ads": len(exposures_by_ad),
        "exposures_by_ad": dict(sorted(exposures_by_ad.items())),
        "by_advertiser": completion_by_adv,
        "skipped_no_budget": skipped_no_budget,
        "skipped_cap": skipped_cap,
        "skipped_freq": skipped_freq,
        "revenue": round(total_spend, 6),
    }
