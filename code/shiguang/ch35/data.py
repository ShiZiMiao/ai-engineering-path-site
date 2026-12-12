"""第 35 章 P1 实现：合成挂牌表（与第 34 章同源，复制以保证本章目录可独立运行）。

数据是代码内构造，`generate_raw()` 返回 5,000 行原始脏表；
`load_data()` 在内存里做最小清洗、去重与按时间切分。
它不是平台真实挂牌/成交，也不是风控系统；口径见
`docs/case-shiguang.md` §6.14。
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

if TYPE_CHECKING:
    from split import Splits

SEED = 2035
N_ROWS = 5_000
N_UNIQUE = 4_950
N_DUPLICATES = 50
SOLD_RATE = 0.35
RISK_RATE = 0.05
START_DATE = pd.Timestamp("2024-07-01")
END_DATE = pd.Timestamp("2025-12-31")
DATE_FORMATS = ("iso", "slash", "compact")
CATEGORIES = ("数码", "图书", "生活用品", "家具")
CATEGORY_PROBS = (0.60, 0.15, 0.15, 0.10)
CONDITIONS = ("全新", "九成新", "八成新", "七成新")
CONDITION_PROBS = (0.12, 0.48, 0.30, 0.10)
MODELS = {
    "数码": ("K87", "K104", "TWS-1", "TWS-2", "MECH-87", "MECH-104"),
    "图书": ("BOOK-A", "BOOK-B", "BOOK-C"),
    "生活用品": ("HOME-A", "HOME-B", "HOME-C"),
    "家具": ("FURN-A", "FURN-B", "FURN-C"),
}
MODEL_BASE = {
    "K87": 320.0,
    "K104": 380.0,
    "TWS-1": 160.0,
    "TWS-2": 220.0,
    "MECH-87": 350.0,
    "MECH-104": 420.0,
    "BOOK-A": 45.0,
    "BOOK-B": 60.0,
    "BOOK-C": 30.0,
    "HOME-A": 55.0,
    "HOME-B": 80.0,
    "HOME-C": 35.0,
    "FURN-A": 160.0,
    "FURN-B": 220.0,
    "FURN-C": 110.0,
}
TABLE_COLUMNS = (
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
FEATURE_COLUMNS = (
    "category",
    "model",
    "condition",
    "usage_months",
    "has_box",
    "title",
    "seller_tenure_days",
    "seller_hist_sales",
)
SOLD_COLUMNS = ("listing_id", "sold_price")


def _make_title(
    rng: np.random.Generator,
    model: np.ndarray,
    condition: np.ndarray,
    category: np.ndarray,
    conflict_mask: np.ndarray,
) -> np.ndarray:
    """标题里通常带型号；少数行写错型号或省略，供 T2 的“信息不一致”检查。"""
    titles: list[str | None] = []
    for i in range(len(category)):
        if rng.random() < 0.01:
            titles.append(None)
            continue
        words = [str(category[i]), "闲置", "出"]
        if not pd.isna(condition[i]):
            words.append(str(condition[i]))
        if not pd.isna(model[i]):
            if conflict_mask[i]:
                other = rng.choice(MODELS[str(category[i])])
                words.append(str(other))
            else:
                words.append(str(model[i]))
        titles.append(" ".join(words))
    return np.asarray(titles, dtype=object)


def _to_float(value: object) -> float | None:
    """把价格文本转成 float；解析不了或缺失返回 None。"""
    if pd.isna(value):
        return None
    text = str(value).replace(",", "").replace("元", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def _format_dates(values: pd.Series, rng: np.random.Generator) -> pd.Series:
    """把日期写成三种字符串格式，模拟导出不一致。"""
    kinds = rng.choice(DATE_FORMATS, size=len(values), p=(0.80, 0.12, 0.08))
    out: list[str | None] = []
    for value, kind in zip(values, kinds, strict=True):
        if pd.isna(value):
            out.append(None)
        elif kind == "slash":
            out.append(f"{value.year}/{value.month}/{value.day}")
        elif kind == "compact":
            out.append(f"{value.year:04d}{value.month:02d}{value.day:02d}")
        else:
            out.append(value.strftime("%Y-%m-%d"))
    return pd.Series(out, dtype=object)


def _add_dirty_values(
    rng: np.random.Generator,
    frame: pd.DataFrame,
) -> pd.DataFrame:
    """注入缺失、别名、异常值与文本价格；计数见 main.py data，关键不变量由 checks.py 断言。"""
    n = len(frame)
    frame["listed_price"] = frame["listed_price"].astype(object)
    frame.loc[rng.random(n) < 0.05, "condition"] = np.nan
    frame.loc[rng.random(n) < 0.04, "model"] = np.nan
    frame.loc[rng.random(n) < 0.03, "usage_months"] = np.nan
    frame.loc[rng.random(n) < 0.025, "has_box"] = np.nan
    frame.loc[rng.random(n) < 0.01, "title"] = None

    alias_category = rng.random(n) < 0.04
    frame.loc[alias_category, "category"] = frame.loc[alias_category, "category"].replace(
        {"数码": "数码产品", "家具": "家具用品"}
    )
    alias_condition = rng.random(n) < 0.05
    frame.loc[alias_condition, "condition"] = frame.loc[alias_condition, "condition"].replace(
        {"九成新": "9成新", "八成新": "8成新"}
    )
    alias_box = rng.random(n) < 0.10
    frame.loc[alias_box, "has_box"] = frame.loc[alias_box, "has_box"].replace(
        {"是": "Y", "否": "N"}
    )

    neg_usage = rng.random(n) < 0.005
    frame.loc[neg_usage, "usage_months"] = -3
    extreme_usage = rng.random(n) < 0.005
    frame.loc[extreme_usage, "usage_months"] = 240

    zero_price = rng.random(n) < 0.005
    frame.loc[zero_price, "listed_price"] = "0"
    extreme_price = rng.random(n) < 0.005
    frame.loc[extreme_price, "listed_price"] = "999999"
    text_price = rng.random(n) < 0.01
    frame.loc[text_price, "listed_price"] = "面议"
    comma_price = rng.random(n) < 0.01
    frame.loc[comma_price, "listed_price"] = frame.loc[comma_price, "listed_price"].map(
        lambda value: f"{_to_float(value):,.0f}元" if _to_float(value) is not None else value
    )
    # 固定一条千分位文本，保证 seed=2035 下 price_comma > 0；T1 不使用 listed_price。
    frame.loc[frame.index[0], "listed_price"] = "1,299元"
    return frame


def generate_raw(seed: int = SEED) -> pd.DataFrame:
    """生成 5,000 行原始脏表；行序、重复与标签都由 seed 固定。"""
    rng = np.random.default_rng(seed)
    n = N_UNIQUE

    category = rng.choice(np.asarray(CATEGORIES, dtype=object), size=n, p=CATEGORY_PROBS)
    model = np.asarray(
        [rng.choice(MODELS[cat]) for cat in category],
        dtype=object,
    )
    condition = rng.choice(
        np.asarray(CONDITIONS, dtype=object),
        size=n,
        p=CONDITION_PROBS,
    )
    condition_rank = (
        pd.Series(condition).map({"全新": 3, "九成新": 2, "八成新": 1, "七成新": 0}).to_numpy()
    )

    usage_base = np.select(
        [condition_rank == 3, condition_rank == 2, condition_rank == 1],
        [rng.uniform(0, 2, n), rng.uniform(3, 18, n), rng.uniform(12, 36, n)],
        default=rng.uniform(30, 72, n),
    )
    usage_months = np.clip(usage_base + rng.normal(0, 2.0, n), 0, 84).round().astype(int)

    box_prob = np.select(
        [condition_rank == 3, condition_rank == 2, condition_rank == 1],
        [0.90, 0.70, 0.50],
        default=0.30,
    )
    has_box = np.where(rng.random(n) < box_prob, "是", "否")

    seller_id = np.asarray([f"S{i:04d}" for i in rng.integers(1, 801, n)], dtype=object)
    tenure = rng.integers(30, 1_501, n)
    hist_sales = np.clip(rng.poisson(tenure / 80.0), 0, 80)

    base = np.asarray([MODEL_BASE[str(m)] for m in model], dtype=float)
    condition_mult = np.select(
        [condition_rank == 3, condition_rank == 2, condition_rank == 1],
        [1.15, 1.00, 0.85],
        default=0.70,
    )
    usage_mult = np.clip(1.0 - 0.008 * usage_months, 0.60, 1.0)
    box_mult = np.where(has_box == "是", 1.08, 1.00)
    fair_price = base * condition_mult * usage_mult * box_mult
    fair_price = fair_price * np.exp(rng.normal(0, 0.10, n))
    fair_price = np.clip(fair_price, 15, 3_000)

    listed_price = fair_price * np.exp(rng.normal(0, 0.15, n))
    listed_price = np.clip(listed_price, 10, 5_000)

    sale_score = (
        -1.2 * (listed_price / fair_price - 1.0)
        + 0.10 * condition_rank
        + 0.10 * (has_box == "是")
        + rng.normal(0, 0.35, n)
    )
    sold = np.zeros(n, dtype=int)
    sold[np.argsort(sale_score)[-int(round(SOLD_RATE * n)) :]] = 1
    sold_price = np.where(
        sold == 1,
        np.clip(
            fair_price * (0.90 + 0.08 * rng.random(n))
            - 0.05 * np.maximum(0, listed_price - fair_price),
            10,
            5_000,
        ),
        np.nan,
    )
    listed_at = START_DATE + pd.to_timedelta(rng.integers(0, 549, n), unit="D")
    listed_at = pd.Series(listed_at)
    sold_offset = rng.integers(0, 31, n)
    sold_at = listed_at + pd.to_timedelta(sold_offset, unit="D")
    sold_at = sold_at.where(sold == 1, pd.NaT)

    title_conflict = rng.random(n) < 0.05
    title = _make_title(rng, model, condition, category, title_conflict)

    missing_count = np.zeros(n, dtype=int)
    for values in (condition, model, usage_months, has_box):
        missing_count += pd.isna(values)
    missing_count += pd.isna(title)

    ratio = listed_price / fair_price
    low_price = np.maximum(0.0, 0.70 - ratio)
    seller_risk = np.maximum(0.0, (300.0 - tenure) / 300.0) + np.maximum(
        0.0, (5.0 - hist_sales) / 5.0
    )
    risk_score = (
        2.2 * low_price
        + 0.90 * seller_risk
        + 0.10 * missing_count
        + 1.6 * title_conflict
        + rng.normal(0, 0.90, n)
    )
    risk_label = np.zeros(n, dtype=int)
    risk_label[np.argsort(risk_score)[-int(round(RISK_RATE * n)) :]] = 1

    frame = pd.DataFrame(
        {
            "listing_id": [f"L{i:04d}" for i in range(1, n + 1)],
            "seller_id": seller_id,
            "category": category,
            "model": model,
            "condition": condition,
            "usage_months": usage_months.astype(float),
            "has_box": has_box,
            "listed_price": listed_price.round(0).astype(int),
            "sold_price": sold_price.round(0),
            "listed_at": listed_at,
            "sold_at": sold_at,
            "title": title,
            "seller_tenure_days": tenure.astype(int),
            "seller_hist_sales": hist_sales.astype(int),
            "risk_label": risk_label,
        }
    )
    frame["listed_at"] = _format_dates(pd.to_datetime(frame["listed_at"]), rng)
    frame["sold_at"] = _format_dates(pd.to_datetime(frame["sold_at"]), rng)
    frame = _add_dirty_values(rng, frame)

    exact = frame.sample(n=40, random_state=seed)
    conflict = frame.drop(index=exact.index).sample(n=10, random_state=seed + 1).copy()
    conflict["condition"] = "八成新"
    conflict["title"] = conflict["title"].map(
        lambda value: f"{value} 冲突" if not pd.isna(value) else "冲突"
    )
    conflict["listed_price"] = conflict["listed_price"].map(
        lambda value: f"{_to_float(value) * 0.8:.0f}" if _to_float(value) is not None else value
    )
    frame = pd.concat([frame, exact, conflict], ignore_index=True)
    frame = frame.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    frame = frame[list(TABLE_COLUMNS)]
    return frame


def load_data(seed: int = SEED) -> tuple[pd.DataFrame, Splits]:
    """一次取原始表与切分；正文与命令行共用这一份口径。"""
    from split import split_by_time

    raw = generate_raw(seed)
    return raw, split_by_time(raw)


def write_csv(df: pd.DataFrame, path: str = "data/listings.csv") -> None:
    """可选落盘，便于用编辑器看原始脏表；默认不进 Git。"""
    from pathlib import Path

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target, index=False, encoding="utf-8-sig")
