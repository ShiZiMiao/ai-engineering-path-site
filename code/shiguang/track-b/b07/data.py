"""b07 合成广告竞价与曝光日志夹具：广告主、广告、请求、曝光-点击-转化日志（运行时生成）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
固定内部 seed=7101；广告主/广告各十几、曝光事件千级；
ID 用泛化顺序编号（ADV.. / AD.. / AUID.. / ARQ.. / EXP..），前缀口径是“开头连续字母 +
后续数字”的字母 token（如 EXP、AUID），与已登记教学集的字母 token（如 IM、U、E、EV、PR、IP、
SM、FAM 等）逐 token 比对不重叠，不使用已登记教学集的 ID 前缀。
广告主、出价、预算、计费方式与竞价规则只是教学假设与合成夹具参数，
不写真实公司、商品、用户、价格或平台规则；所有读数只作本机复跑演示。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

GEN_SEED = 7101
AUCTION_SEED = 7111
N_SEGMENTS = 12
N_USERS = 200
CATEGORIES = ["电子", "家居", "运动", "图书"]
SLOTS = ["SL1", "SL2", "SL3"]
SLOT_CTR_FACTOR = {"SL1": 1.6, "SL2": 1.0, "SL3": 0.6}
MATCH_CTR_FACTOR = 1.3
NON_MATCH_CTR_FACTOR = 0.8
MATCH_CVR_FACTOR = 1.2
NON_MATCH_CVR_FACTOR = 0.9
# 训练段流量集中在高点击广告位，近期/评估段与竞价流量更均衡：制造“历史分与当前分布不一致”
TRAIN_SLOT_PROBS = (0.80, 0.15, 0.05)
RECENT_SLOT_PROBS = (0.20, 0.40, 0.40)
N_CANDIDATES = 4
N_TRAIN_REQUESTS = 1500
N_CALIB_REQUESTS = 1000
N_TEST_REQUESTS = 1000
N_AUCTION_REQUESTS = 4800
TRAFFIC_WEIGHTS = [3, 2, 2, 3, 4, 5, 5, 5, 6, 7, 8, 8]
FREQ_CAP_PER_USER_ADVERTISER = 2
SAMPLE_AD_IDS = ("AD001", "AD005", "AD009")

ADVERTISERS: list[dict[str, Any]] = [
    {"adv_id": "ADV001", "budget": 18.0, "billing": "cpc"},
    {"adv_id": "ADV002", "budget": 16.0, "billing": "cpc"},
    {"adv_id": "ADV003", "budget": 6.0, "billing": "cpc"},
    {"adv_id": "ADV004", "budget": 22.0, "billing": "cpc"},
    {"adv_id": "ADV005", "budget": 12.0, "billing": "cpa"},
    {"adv_id": "ADV006", "budget": 14.0, "billing": "cpa"},
]

# cpc 的 bid 为每次点击出价，cpa 的 bid 为每次转化出价（教学单位：元）
ADS: list[dict[str, Any]] = [
    {
        "ad_id": "AD001",
        "adv_id": "ADV001",
        "category": "电子",
        "bid": 0.90,
        "base_ctr": 0.045,
        "base_cvr": 0.18,
        "quality": 0.82,
    },
    {
        "ad_id": "AD002",
        "adv_id": "ADV001",
        "category": "家居",
        "bid": 0.70,
        "base_ctr": 0.035,
        "base_cvr": 0.15,
        "quality": 0.74,
    },
    {
        "ad_id": "AD003",
        "adv_id": "ADV002",
        "category": "运动",
        "bid": 0.80,
        "base_ctr": 0.040,
        "base_cvr": 0.12,
        "quality": 0.78,
    },
    {
        "ad_id": "AD004",
        "adv_id": "ADV002",
        "category": "电子",
        "bid": 0.60,
        "base_ctr": 0.030,
        "base_cvr": 0.16,
        "quality": 0.70,
    },
    {
        "ad_id": "AD005",
        "adv_id": "ADV003",
        "category": "图书",
        "bid": 1.10,
        "base_ctr": 0.055,
        "base_cvr": 0.10,
        "quality": 0.88,
    },
    {
        "ad_id": "AD006",
        "adv_id": "ADV003",
        "category": "家居",
        "bid": 0.95,
        "base_ctr": 0.050,
        "base_cvr": 0.14,
        "quality": 0.85,
    },
    {
        "ad_id": "AD007",
        "adv_id": "ADV004",
        "category": "运动",
        "bid": 0.75,
        "base_ctr": 0.038,
        "base_cvr": 0.12,
        "quality": 0.76,
    },
    {
        "ad_id": "AD008",
        "adv_id": "ADV004",
        "category": "图书",
        "bid": 0.65,
        "base_ctr": 0.032,
        "base_cvr": 0.09,
        "quality": 0.72,
    },
    {
        "ad_id": "AD009",
        "adv_id": "ADV005",
        "category": "电子",
        "bid": 4.50,
        "base_ctr": 0.042,
        "base_cvr": 0.22,
        "quality": 0.80,
    },
    {
        "ad_id": "AD010",
        "adv_id": "ADV005",
        "category": "运动",
        "bid": 3.80,
        "base_ctr": 0.034,
        "base_cvr": 0.20,
        "quality": 0.74,
    },
    {
        "ad_id": "AD011",
        "adv_id": "ADV006",
        "category": "家居",
        "bid": 4.00,
        "base_ctr": 0.036,
        "base_cvr": 0.25,
        "quality": 0.79,
    },
    {
        "ad_id": "AD012",
        "adv_id": "ADV006",
        "category": "图书",
        "bid": 3.20,
        "base_ctr": 0.025,
        "base_cvr": 0.18,
        "quality": 0.68,
    },
]


@dataclass(frozen=True)
class AdFixture:
    """合成广告夹具：广告主、广告与 train/calib/test 三段曝光-点击-转化日志。"""

    advertisers: list[dict[str, Any]]
    ads: list[dict[str, Any]]
    train_log: list[dict[str, Any]]
    calib_log: list[dict[str, Any]]
    test_log: list[dict[str, Any]]

    @property
    def logs(self) -> list[dict[str, Any]]:
        return self.train_log + self.calib_log + self.test_log


@dataclass(frozen=True)
class AuctionStream:
    """竞价/预算模拟请求流：按时间分段到达，每个候选带预抽样的潜在点击/转化结果。"""

    requests: list[dict[str, Any]]


def true_ctr(ad: dict[str, Any], slot: str, page_category: str) -> float:
    """合成夹具的真实点击概率（生成用，不写入日志）：广告基础点击率 × 广告位因子 × 类目匹配因子。"""
    factor = SLOT_CTR_FACTOR[slot] * (MATCH_CTR_FACTOR if ad["category"] == page_category else NON_MATCH_CTR_FACTOR)
    return float(np.clip(float(ad["base_ctr"]) * factor, 0.001, 0.6))


def true_cvr(ad: dict[str, Any], page_category: str) -> float:
    """合成夹具的真实转化概率（点击后）：广告基础转化率 × 类目匹配因子。"""
    factor = MATCH_CVR_FACTOR if ad["category"] == page_category else NON_MATCH_CVR_FACTOR
    return float(np.clip(float(ad["base_cvr"]) * factor, 0.005, 0.6))


def _billing_by_advertiser() -> dict[str, str]:
    return {str(row["adv_id"]): str(row["billing"]) for row in ADVERTISERS}


def _log_window(
    rng: np.random.Generator,
    n_requests: int,
    slot_probs: tuple[float, float, float],
    split: str,
    request_index: int,
    exposure_index: int,
) -> tuple[list[dict[str, Any]], int, int]:
    """生成一段曝光-点击-转化日志；日志策略按真实 pCTR 加噪声挑赢家，存在曝光选择偏差。"""
    rows: list[dict[str, Any]] = []
    probs = list(slot_probs)
    for _ in range(n_requests):
        segment = int(rng.integers(0, N_SEGMENTS))
        slot = SLOTS[int(rng.choice(len(SLOTS), p=probs))]
        page_category = CATEGORIES[int(rng.integers(0, len(CATEGORIES)))]
        user_id = f"AUID{int(rng.integers(1, N_USERS + 1)):04d}"
        chosen = rng.choice(len(ADS), size=N_CANDIDATES, replace=False)
        candidates = [ADS[int(index)] for index in chosen]
        noisy = [true_ctr(ad, slot, page_category) * (1.0 + 0.25 * float(rng.normal())) for ad in candidates]
        winner = candidates[int(np.argmax(noisy))]
        clicked = int(rng.random() < true_ctr(winner, slot, page_category))
        converted = int(clicked == 1 and rng.random() < true_cvr(winner, page_category))
        request_index += 1
        exposure_index += 1
        rows.append(
            {
                "exposure_id": f"EXP{exposure_index:06d}",
                "request_id": f"ARQ{request_index:06d}",
                "split": split,
                "ad_id": winner["ad_id"],
                "adv_id": winner["adv_id"],
                "slot": slot,
                "segment": segment,
                "user_id": user_id,
                "page_category": page_category,
                "ad_category": winner["category"],
                "clicked": clicked,
                "converted": converted,
            }
        )
    return rows, request_index, exposure_index


def generate(seed: int = GEN_SEED) -> AdFixture:
    """运行时生成合成广告夹具；同一 seed 两次生成完全一致，不落盘。"""
    rng = np.random.default_rng(seed)
    advertisers = [dict(row) for row in ADVERTISERS]
    billing = _billing_by_advertiser()
    ads = [{**ad, "billing": billing[str(ad["adv_id"])]} for ad in ADS]
    train_log, req_idx, exp_idx = _log_window(rng, N_TRAIN_REQUESTS, TRAIN_SLOT_PROBS, "train", 0, 0)
    calib_log, req_idx, exp_idx = _log_window(rng, N_CALIB_REQUESTS, RECENT_SLOT_PROBS, "calib", req_idx, exp_idx)
    test_log, _, _ = _log_window(rng, N_TEST_REQUESTS, RECENT_SLOT_PROBS, "test", req_idx, exp_idx)
    return AdFixture(
        advertisers=advertisers,
        ads=ads,
        train_log=train_log,
        calib_log=calib_log,
        test_log=test_log,
    )


def segment_plan(n_requests: int = N_AUCTION_REQUESTS) -> list[int]:
    """按流量权重把请求数分到 12 个时段；总数严格等于 n_requests。"""
    weights = np.asarray(TRAFFIC_WEIGHTS, dtype=float)
    raw = n_requests * weights / weights.sum()
    counts = np.floor(raw).astype(int)
    remainder = n_requests - int(counts.sum())
    order = np.argsort(-(raw - counts))
    for index in order[:remainder]:
        counts[int(index)] += 1
    return [int(count) for count in counts]


def generate_auction_stream(seed: int = AUCTION_SEED, n_requests: int = N_AUCTION_REQUESTS) -> AuctionStream:
    """生成竞价/预算模拟请求流：按时间分段到达，每个候选附带预抽样的潜在点击/转化结果。

    潜在结果由真实 pCTR/pCVR 抽样；策略只决定谁被曝光与按什么价格计费，
    同一请求流可在不同竞价机制、校准方式与预算策略之间做配对比较。
    """
    rng = np.random.default_rng(seed)
    billing = _billing_by_advertiser()
    plan = segment_plan(n_requests)
    requests: list[dict[str, Any]] = []
    request_index = 500000
    for segment, count in enumerate(plan):
        for _ in range(count):
            slot = SLOTS[int(rng.choice(len(SLOTS), p=list(RECENT_SLOT_PROBS)))]
            page_category = CATEGORIES[int(rng.integers(0, len(CATEGORIES)))]
            user_id = f"AUID{int(rng.integers(1, N_USERS + 1)):04d}"
            chosen = rng.choice(len(ADS), size=N_CANDIDATES, replace=False)
            candidates: list[dict[str, Any]] = []
            for ad_index in sorted(int(index) for index in chosen):
                ad = ADS[ad_index]
                p_click = true_ctr(ad, slot, page_category)
                p_convert = true_cvr(ad, page_category)
                clicked = int(rng.random() < p_click)
                converted = int(clicked == 1 and rng.random() < p_convert)
                candidates.append(
                    {
                        "ad_id": ad["ad_id"],
                        "adv_id": ad["adv_id"],
                        "category": ad["category"],
                        "billing": billing[str(ad["adv_id"])],
                        "bid": float(ad["bid"]),
                        "true_pctr": round(p_click, 6),
                        "true_pcvr": round(p_convert, 6),
                        "clicked": clicked,
                        "converted": converted,
                    }
                )
            request_index += 1
            requests.append(
                {
                    "request_id": f"ARQ{request_index:06d}",
                    "segment": segment,
                    "slot": slot,
                    "page_category": page_category,
                    "user_id": user_id,
                    "candidates": candidates,
                }
            )
    return AuctionStream(requests=requests)
