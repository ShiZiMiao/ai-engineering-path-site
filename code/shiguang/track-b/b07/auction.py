"""b07 eCPM 与竞价机制：eCPM 计算、GFP/GSP 最小拍卖与保留价（教学实现）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
口径：按点击计费（CPC）时 eCPM = pCTR × bid × 1000；
按转化计费（CPA/按转化出价）时 eCPM = pCTR × pCVR × bid × 1000（统一千次曝光口径）。
本文件实现教学最小拍卖：GFP 赢家付自己的出价（按次点击/转化计费的期望折算），
GSP 赢家按下一位 eCPM 反推每次事件价格并加最小加价；VCG 只作机制直觉与选做小算例，
本文件不实现；不是生产广告服务器或竞价引擎，不写真实平台计费规则。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

MIN_PRICE_STEP = 0.01
DEFAULT_RESERVE_ECPM = 0.0


def ecpm(pctr: float, bid: float, billing: str, pcvr: float = 1.0) -> float:
    """eCPM（千次曝光期望收益）：CPC 用 pCTR×bid×1000；按转化出价用 pCTR×pCVR×bid×1000。"""
    if billing == "cpc":
        return float(pctr) * float(bid) * 1000.0
    if billing in ("cpa", "conversion"):
        return float(pctr) * float(pcvr) * float(bid) * 1000.0
    raise ValueError(f"未知计费方式：{billing!r}（支持 cpc / cpa）")


def expected_cost_per_exposure(pctr: float, bid: float, billing: str, pcvr: float = 1.0) -> float:
    """单次曝光的期望成本（与 eCPM / 1000 同口径，用于算平台收入与广告主花费）。"""
    return ecpm(pctr, bid, billing, pcvr) / 1000.0


@dataclass(frozen=True)
class Candidate:
    """拍卖候选：广告 ID、广告主、计费方式、出价、pCTR/pCVR。"""

    ad_id: str
    adv_id: str
    billing: str
    bid: float
    pctr: float
    pcvr: float

    @property
    def ecpm_value(self) -> float:
        return ecpm(self.pctr, self.bid, self.billing, self.pcvr)


def rank_candidates(candidates: Sequence[Candidate]) -> list[Candidate]:
    """按 eCPM 降序排序；同分时按 ad_id 升序，保证确定性。"""
    return sorted(candidates, key=lambda item: (-item.ecpm_value, item.ad_id))


def run_auction(
    candidates: Sequence[Candidate],
    mechanism: str = "gsp",
    reserve_ecpm: float = DEFAULT_RESERVE_ECPM,
) -> dict[str, Any]:
    """跑一次拍卖：返回赢家、扣费（每次曝光期望成本）、eCPM 与原因。

    - gfp：赢家按自己的出价计费（期望成本 = 自己的 eCPM / 1000）。
    - gsp：赢家按“下一位 eCPM”反推每次点击/转化价格（下一位 eCPM / 1000 ÷ 自己的事件概率，
      即事件概率归一化后的等价单价），再加最小加价；没有下一位时按保留价或底价兜底。
    - reserve_ecpm：eCPM 低于底价的候选不参与排序；赢家 eCPM 也不得过低于底价。
    """
    if mechanism not in ("gfp", "gsp"):
        raise ValueError(f"未知竞价机制：{mechanism!r}（支持 gfp / gsp；VCG 只作文字直觉）")
    ranked = rank_candidates([item for item in candidates if item.ecpm_value >= reserve_ecpm])
    if not ranked:
        return {
            "winner": None,
            "winner_adv_id": None,
            "winner_billing": None,
            "winner_bid": None,
            "winner_ecpm": 0.0,
            "runner_up": None,
            "runner_up_ecpm": None,
            "payment_per_event": 0.0,
            "payment_per_exposure": 0.0,
            "ecpm": 0.0,
            "reason": "no_candidate_above_reserve",
        }
    winner = ranked[0]
    runner_up = ranked[1] if len(ranked) > 1 else None
    event_prob = winner.pctr if winner.billing == "cpc" else winner.pctr * winner.pcvr
    if mechanism == "gfp":
        price_per_event = winner.bid
    elif runner_up is not None:
        next_ecpm = max(runner_up.ecpm_value, reserve_ecpm)
        price_per_event = (next_ecpm / 1000.0 / event_prob) if event_prob > 0 else winner.bid
        price_per_event = price_per_event + MIN_PRICE_STEP
    else:
        price_per_event = (reserve_ecpm / 1000.0 / event_prob) if (reserve_ecpm > 0 and event_prob > 0) else 0.0
    price_per_event = max(0.0, min(price_per_event, winner.bid))
    payment = price_per_event * event_prob
    return {
        "winner": winner.ad_id,
        "winner_adv_id": winner.adv_id,
        "winner_billing": winner.billing,
        "winner_bid": winner.bid,
        "winner_ecpm": round(winner.ecpm_value, 6),
        "runner_up": runner_up.ad_id if runner_up is not None else None,
        "runner_up_ecpm": round(runner_up.ecpm_value, 6) if runner_up is not None else None,
        "payment_per_event": round(price_per_event, 6),
        "payment_per_exposure": round(payment, 6),
        "ecpm": round(winner.ecpm_value, 6),
        "reason": "ok",
    }


def auction_batch_summary(
    requests: Sequence[dict[str, Any]],
    scores_by_ad: dict[str, tuple[float, float]],
    mechanism: str,
    reserve_ecpm: float = DEFAULT_RESERVE_ECPM,
) -> dict[str, Any]:
    """在一批请求上跑拍卖，输出校准前后对照用的赢家、扣费与平台收入汇总。

    scores_by_ad：ad_id -> (pCTR, pCVR)，由调用方传入（原始分或校准后概率）。
    平台收入按每次曝光的期望成本累加；广告主花费按 adv_id 分摊。
    """
    revenue = 0.0
    spends: dict[str, float] = {}
    winners: dict[str, int] = {}
    total_ecpm = 0.0
    served = 0
    for request in requests:
        candidates = [
            Candidate(
                ad_id=str(row["ad_id"]),
                adv_id=str(row["adv_id"]),
                billing=str(row["billing"]),
                bid=float(row["bid"]),
                pctr=float(scores_by_ad[str(row["ad_id"])][0]),
                pcvr=float(scores_by_ad[str(row["ad_id"])][1]),
            )
            for row in request["candidates"]
        ]
        outcome = run_auction(candidates, mechanism=mechanism, reserve_ecpm=reserve_ecpm)
        if outcome["winner"] is None:
            continue
        served += 1
        revenue += float(outcome["payment_per_exposure"])
        total_ecpm += float(outcome["ecpm"])
        winner_adv = str(outcome["winner_adv_id"])
        spends[winner_adv] = spends.get(winner_adv, 0.0) + float(outcome["payment_per_exposure"])
        winners[str(outcome["winner"])] = winners.get(str(outcome["winner"]), 0) + 1
    return {
        "mechanism": mechanism,
        "reserve_ecpm": reserve_ecpm,
        "requests": len(requests),
        "served": served,
        "total_revenue": round(revenue, 6),
        "avg_ecpm": round(total_ecpm / served, 6) if served else None,
        "spend_by_advertiser": {adv_id: round(spend, 6) for adv_id, spend in sorted(spends.items())},
        "winner_counts": dict(sorted(winners.items())),
    }
