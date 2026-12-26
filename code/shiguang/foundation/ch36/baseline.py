"""P1 规则基线：分层中位数定价 + 透明风险分。

基线只做最小归一化（品类别名、成色别名、价格文本、异常使用月数），
完整特征工程在第 35 章；它既是验收下限，也是线上降级方案。
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

from metrics import average_precision, mae, mape, p95_abs_error, recall_at_capacity, rmse

MIN_GROUP = 20
LEVELS: tuple[tuple[str, ...], ...] = (
    ("category_clean", "model_clean", "condition_clean"),
    ("category_clean", "condition_clean"),
    ("category_clean", "model_clean"),
    ("category_clean",),
    (),
)
CATEGORY_ALIASES = {"数码产品": "数码", "家具用品": "家具", "digital": "数码"}
CONDITION_ALIASES = {"9成新": "九成新", "8成新": "八成新", "95新": "九成新"}


def normalize_category(value: object) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    return CATEGORY_ALIASES.get(text, text)


def normalize_condition(value: object) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    return CONDITION_ALIASES.get(text, text)


def normalize_box(value: object) -> str | None:
    if pd.isna(value):
        return None
    text = str(value).strip()
    if text in {"是", "Y", "y"}:
        return "是"
    if text in {"否", "N", "n"}:
        return "否"
    return None


def parse_price(value: object) -> float:
    if pd.isna(value):
        return float("nan")
    if isinstance(value, (int, float, np.integer, np.floating)):
        return float(value)
    text = str(value).replace(",", "").replace("元", "").strip()
    if text in {"", "面议"}:
        return float("nan")
    try:
        return float(text)
    except ValueError:
        return float("nan")


def parse_usage(value: object) -> float:
    if pd.isna(value):
        return float("nan")
    number = float(value)
    return number if 0 <= number <= 120 else float("nan")


def prepare(frame: pd.DataFrame) -> pd.DataFrame:
    """最小清洗后的基线视图；不改变原始表，便于数据卡单独统计脏值。"""
    out = frame.copy()
    out["category_clean"] = out["category"].map(normalize_category)
    out["condition_clean"] = out["condition"].map(normalize_condition)
    out["model_clean"] = out["model"].map(
        lambda value: None if pd.isna(value) else str(value).strip()
    )
    out["has_box_clean"] = out["has_box"].map(normalize_box)
    out["price_num"] = out["listed_price"].map(parse_price)
    out["usage_clean"] = out["usage_months"].map(parse_usage)
    out["sold_price_num"] = pd.to_numeric(out["sold_price"], errors="coerce")
    return out


@dataclass(frozen=True)
class PriceBaseline:
    """按层级保存的中位数表；键为空元组表示全局中位数。"""

    tables: dict[tuple[str, ...], dict[tuple[object, ...], float]]
    global_median: float

    def predict_one(self, row: dict[str, object] | pd.Series) -> float:
        for keys in LEVELS:
            if not keys:
                return self.global_median
            values = tuple(row.get(key) for key in keys)
            if any(pd.isna(value) for value in values):
                continue
            table = self.tables.get(keys, {})
            value = table.get(values)
            if value is not None and not pd.isna(value):
                return float(value)
        return self.global_median

    def predict(self, frame: pd.DataFrame) -> np.ndarray:
        return np.asarray(
            [self.predict_one(row) for row in frame.to_dict("records")],
            dtype=float,
        )


def fit_price_baseline(train: pd.DataFrame) -> PriceBaseline:
    """只用 train 的已成交行拟合；每组少于 MIN_GROUP 时退回上一层。"""
    frame = prepare(train)
    sold = frame[frame["sold_price_num"].notna()]
    if sold.empty:
        raise ValueError("train 中没有已成交样本")
    tables: dict[tuple[str, ...], dict[tuple[object, ...], float]] = {}
    for keys in LEVELS:
        if not keys:
            continue
        grouped = sold.groupby(list(keys), dropna=False)["sold_price_num"].agg(["median", "count"])
        grouped = grouped[grouped["count"] >= MIN_GROUP]
        tables[keys] = {
            (index if isinstance(index, tuple) else (index,)): float(row["median"])
            for index, row in grouped.iterrows()
        }
    return PriceBaseline(tables=tables, global_median=float(sold["sold_price_num"].median()))


def evaluate_price(frame: pd.DataFrame, predictions: np.ndarray) -> dict[str, float | int]:
    actual = pd.to_numeric(frame["sold_price"], errors="coerce").to_numpy(dtype=float)
    mask = ~np.isnan(actual)
    return {
        "n": int(mask.sum()),
        "mae": mae(actual[mask], predictions[mask]),
        "rmse": rmse(actual[mask], predictions[mask]),
        "mape": mape(actual[mask], predictions[mask]),
        "p95_abs_error": p95_abs_error(actual[mask], predictions[mask]),
    }


def _num(value: object, default: float = 0.0) -> float:
    if pd.isna(value):
        return default
    return float(value)


def risk_score_one(row: dict[str, object] | pd.Series, reference_price: float) -> float:
    """透明风险分：低价、卖家历史弱、字段缺失、标题与型号冲突。

    0/999999 等无效挂牌价按缺失处理，不当作真实低价/高价；
    与 `features.price_invalid` 保持同一口径。
    """
    price = parse_price(row.get("listed_price"))
    price_invalid = not pd.isna(price) and (price <= 0 or price >= 100_000.0)
    price_missing = pd.isna(price) or price_invalid
    ratio = price / reference_price if reference_price > 0 and not price_missing else 1.0
    low_price = max(0.0, 0.70 - ratio) if not price_missing else 0.0
    tenure = _num(row.get("seller_tenure_days"))
    hist = _num(row.get("seller_hist_sales"))
    seller_risk = max(0.0, (300.0 - tenure) / 300.0) + max(0.0, (5.0 - hist) / 5.0)
    missing = sum(
        pd.isna(row.get(key))
        for key in ("category", "model", "condition", "usage_months", "has_box", "title")
    ) + int(price_missing)
    model = row.get("model")
    title = row.get("title")
    conflict = (
        1.0 if (not pd.isna(model) and not pd.isna(title) and str(model) not in str(title)) else 0.0
    )
    return float(3.0 * low_price + 0.60 * seller_risk + 0.15 * missing + 1.2 * conflict)


def score_risk(frame: pd.DataFrame, baseline: PriceBaseline) -> np.ndarray:
    """接受原始表或已 prepare 的表；统一补齐基线查表列，避免漏清洗。"""
    prepared = frame if "category_clean" in frame.columns else prepare(frame)
    rows = prepared.to_dict("records")
    return np.asarray(
        [risk_score_one(row, baseline.predict_one(row)) for row in rows],
        dtype=float,
    )


def evaluate_risk(
    frame: pd.DataFrame,
    scores: np.ndarray,
    capacity_frac: float = 0.05,
) -> dict[str, float | int]:
    labels = pd.to_numeric(frame["risk_label"], errors="coerce").fillna(0).to_numpy(dtype=int)
    capacity = max(1, int(round(capacity_frac * len(frame))))
    at_capacity = recall_at_capacity(labels, scores, capacity)
    return {
        "n": len(frame),
        "positives": int(labels.sum()),
        "base_rate": float(labels.mean()),
        "capacity": capacity,
        "tp": int(at_capacity["tp"]),
        "fp": int(at_capacity["fp"]),
        "recall_at_capacity": float(at_capacity["recall"]),
        "precision_at_capacity": float(at_capacity["precision"]),
        "average_precision": average_precision(labels, scores),
    }


def benchmark_latency(
    frame: pd.DataFrame,
    baseline: PriceBaseline,
    n: int = 500,
) -> dict[str, float | int]:
    """单条、CPU、特征已就绪的离线基准；不含特征查询/网络/序列化。"""
    rows = frame.head(n).to_dict("records")
    for row in rows[:10]:
        baseline.predict_one(row)
    timings: list[float] = []
    for row in rows:
        start = time.perf_counter()
        baseline.predict_one(row)
        timings.append((time.perf_counter() - start) * 1_000.0)
    return {
        "n": len(timings),
        "p50_ms": float(np.percentile(timings, 50)),
        "p95_ms": float(np.percentile(timings, 95)),
    }
