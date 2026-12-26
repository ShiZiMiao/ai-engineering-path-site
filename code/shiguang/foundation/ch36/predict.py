"""交付层预测：T1 参考价走冻结模型并带基线回退；T2 走透明规则分。

CLI 只读冻结 artifact；不在 predict 里重训，也不在 test 上调阈值。
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from artifacts import PriceBundle
from baseline import normalize_category, prepare, risk_score_one
from features import CATEGORY_LEVELS, build_matrix
from models import predict_price
from p1config import MODEL_VERSION, RULE_VERSION, T1_FALLBACK_MULTIPLIER, T2_CAPACITY

LISTING_FIELDS = (
    "listing_id",
    "seller_id",
    "category",
    "model",
    "condition",
    "usage_months",
    "has_box",
    "listed_price",
    "sold_price",
    "listed_at",
    "sold_at",
    "title",
    "seller_tenure_days",
    "seller_hist_sales",
    "risk_label",
)


def listing_frame(listing: dict[str, object]) -> pd.DataFrame:
    """把一条 JSON 挂牌补齐成原始表形状；缺失列填 None。"""
    row = {name: listing.get(name) for name in LISTING_FIELDS}
    return pd.DataFrame([row])


def load_listing(path: str | Path) -> dict[str, object]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("输入 JSON 必须是单个对象")
    if "category" not in payload or payload.get("category") is None:
        raise ValueError("输入 JSON 必须有 category")
    category = normalize_category(payload.get("category"))
    if category not in CATEGORY_LEVELS:
        raise ValueError(f"未知品类：{payload.get('category')!r}")
    if "listed_price" not in payload:
        raise ValueError("输入 JSON 必须有 listed_price（T2 要用，T1 用于审计）")
    return payload


def threshold_from_capacity(scores: np.ndarray, capacity_frac: float = T2_CAPACITY) -> float:
    """按 val 的复核容量取第 k 高分作为阈值；test 只沿用，不重算。"""
    values = np.asarray(scores, dtype=float)
    if len(values) == 0:
        raise ValueError("scores 为空")
    capacity = max(1, int(round(capacity_frac * len(values))))
    ordered = np.sort(values)
    return float(ordered[-capacity])


def apply_review_threshold(scores: np.ndarray, threshold: float) -> np.ndarray:
    """返回是否送复核的布尔数组；阈值来自冻结的 val 容量。"""
    return np.asarray(scores, dtype=float) >= float(threshold)


def predict_t1(
    bundle: PriceBundle,
    listing: dict[str, object],
    fallback_multiplier: float = T1_FALLBACK_MULTIPLIER,
) -> dict[str, object]:
    """输出参考价；预测越界时回退到分层中位数基线。"""
    frame = listing_frame(listing)
    x = build_matrix(frame, "t1", bundle.stats).to_numpy(dtype=float)
    raw = float(predict_price(bundle.model, x)[0])
    limit = float(fallback_multiplier) * float(bundle.meta.get("train_price_max", 0.0))
    fallback = raw <= 0.0 or (limit > 0.0 and raw > limit)
    reason = "out_of_range" if fallback else ""
    value = raw
    if fallback:
        value = float(bundle.baseline.predict(prepare(frame))[0])
    return {
        "task": "t1",
        "reference_price": round(float(value), 1),
        "model_version": MODEL_VERSION,
        "fallback": fallback,
        "reason": reason,
    }


def predict_t2(
    bundle: PriceBundle,
    listing: dict[str, object],
    threshold: float,
) -> dict[str, object]:
    """输出风险分与是否送复核；规则透明，不叫欺诈概率。

    T2 也读 T1 artifact 里的分层中位数基线（价差参考价）：
    artifact 缺失时 T2 规则提示不可用，不能假装规则完全独立。
    """
    frame = listing_frame(listing)
    prepared = prepare(frame)
    reference = float(bundle.baseline.predict(prepared)[0])
    score = float(risk_score_one(frame.iloc[0].to_dict(), reference))
    review = bool(score >= threshold)
    return {
        "task": "t2",
        "risk_score": round(score, 3),
        "threshold": round(float(threshold), 3),
        "review": review,
        "recommendation": "建议人工复核" if review else "暂不送复核",
        "reference_price": round(reference, 1),
        "rule_version": RULE_VERSION,
    }
