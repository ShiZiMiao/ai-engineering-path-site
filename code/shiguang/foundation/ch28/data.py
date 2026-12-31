"""第 28 章特征工程教学样本（同型号键盘挂牌，含脏字段）。

数据为合成教学数据，不是拾光集市真实成交，也不代表平台规模。
固定生成顺序与 seed，运行时生成，不落盘；详见 docs/case-shiguang.md §6.9。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 42
N_ROWS = 240
START_DATE = pd.Timestamp("2024-01-01")
END_DATE = pd.Timestamp("2025-06-30")

CONDITIONS = ("八成新", "九成新", "全新")
SWITCH_TYPES = ("青轴", "红轴", "茶轴", "静音红轴")

USAGE_RANGES = {
    "全新": (0, 3),
    "九成新": (2, 24),
    "八成新": (12, 60),
}
CONDITION_BONUS = {"八成新": -12.0, "九成新": 0.0, "全新": 18.0}
SWITCH_BONUS = {"青轴": 0.0, "红轴": 5.0, "茶轴": 3.0, "静音红轴": 10.0}


def _take(rng: np.random.Generator, pool: np.ndarray, n: int) -> np.ndarray:
    """从 pool 中不放回抽 n 个索引。"""
    pool = np.asarray(pool, dtype=int)
    if n > pool.size:
        raise ValueError(f"pool 只有 {pool.size} 个，抽不了 {n} 个")
    return rng.choice(pool, size=n, replace=False)


def _remaining(all_idx: np.ndarray, used: np.ndarray) -> np.ndarray:
    return np.setdiff1d(all_idx, used, assume_unique=False)


def _take_biased(
    rng: np.random.Generator,
    primary: np.ndarray,
    secondary: np.ndarray,
    n_primary: int,
    n_secondary: int,
) -> np.ndarray:
    """按业务字段弱偏置抽样；primary 不够时从 secondary 补足，总数不变。"""
    primary = np.asarray(primary, dtype=int)
    secondary = np.asarray(secondary, dtype=int)
    take_primary = min(n_primary, primary.size)
    if take_primary:
        chosen_primary = _take(rng, primary, take_primary)
    else:
        chosen_primary = np.empty(0, dtype=int)
    need = n_primary - take_primary
    chosen_secondary = _take(rng, secondary, n_secondary + need)
    return np.concatenate([chosen_primary, chosen_secondary])


def make_listings(seed: int = SEED, n_rows: int = N_ROWS) -> pd.DataFrame:
    """生成 240 行合成挂牌表；固定生成顺序见模块 docstring 与 README。"""
    if n_rows != N_ROWS:
        raise ValueError(f"本章样本固定为 {N_ROWS} 行，收到 {n_rows}")

    rng = np.random.default_rng(seed)
    all_idx = np.arange(n_rows)

    # 1. 时间：18 个自然月内的随机上架日；不是订单 created_at。
    day_span = (END_DATE - START_DATE).days + 1
    offsets = rng.integers(0, day_span, size=n_rows)
    dates = START_DATE + pd.to_timedelta(offsets, unit="D")

    # 2. 挂牌价：150–500 元；异常值在注入阶段加。
    listed_price = rng.integers(150, 501, size=n_rows).astype(int)

    # 3. 成色、轴体、配件。
    condition = rng.choice(CONDITIONS, size=n_rows, p=[0.25, 0.50, 0.25])
    switch_type = rng.choice(SWITCH_TYPES, size=n_rows, p=[0.35, 0.30, 0.25, 0.10])
    has_box = rng.choice(("是", "否"), size=n_rows, p=[0.60, 0.40])

    # 4. 使用月数：按成色分档；异常值在注入阶段加。
    usage = np.empty(n_rows, dtype=float)
    for i, value in enumerate(condition):
        lo, hi = USAGE_RANGES[str(value)]
        usage[i] = float(rng.integers(lo, hi + 1))

    # 5. 成交价：教学生成式；参数不是平台规则。
    months = offsets / 30.44
    noise = rng.normal(0, 12, size=n_rows)
    sold_price = np.empty(n_rows, dtype=int)
    for i in range(n_rows):
        value = 0.85 * listed_price[i]
        value += CONDITION_BONUS[str(condition[i])]
        value += SWITCH_BONUS[str(switch_type[i])]
        value += 8.0 if has_box[i] == "是" else 0.0
        value += -0.4 * usage[i] - 0.6 * months[i] + noise[i]
        sold_price[i] = int(np.clip(round(value), 30, 500))

    # 6. 标题：不依赖分词的短文本；含键数，供长度/关键词/数字特征。
    titles: list[str] = []
    for i in range(n_rows):
        keys = (61, 68, 87, 104)[i % 4]
        parts = [f"{condition[i]}{switch_type[i]}{keys}键机械键盘"]
        if has_box[i] == "是" and rng.random() < 0.8:
            parts.append("箱说齐全")
        if rng.random() < 0.15:
            parts.append("限量配色")
        if rng.random() < 0.10:
            parts.append("键帽")
        titles.append(" ".join(parts))

    rows: list[dict[str, object]] = []
    for i in range(n_rows):
        rows.append(
            {
                "listing_id": f"F{i + 1:04d}",
                "listed_price": int(listed_price[i]),
                "sold_price": int(sold_price[i]),
                "condition": str(condition[i]),
                "usage_months": float(usage[i]),
                "switch_type": str(switch_type[i]),
                "has_box": str(has_box[i]),
                "title": titles[i],
                "listed_at": dates[i].strftime("%Y-%m-%d"),
            }
        )

    # 7. 缺失：只落在成色/使用月数/轴体/配件/日期，互不重叠；
    #    按可观察业务字段弱偏置。这些字段参与 sold_price 生成，
    #    所以缺失与 sold_price 可能有弱相关，不按 MCAR 处理。
    switch_values = np.asarray([str(value) for value in switch_type])
    condition_values = np.asarray([str(value) for value in condition])

    primary = all_idx[switch_values == "静音红轴"]
    secondary = all_idx[switch_values != "静音红轴"]
    missing_condition = _take_biased(rng, primary, secondary, 8, 6)

    used = missing_condition
    available = _remaining(all_idx, used)
    primary = available[condition_values[available] == "全新"]
    secondary = available[condition_values[available] != "全新"]
    missing_usage = _take_biased(rng, primary, secondary, 10, 6)

    used = np.concatenate([used, missing_usage])
    available = _remaining(all_idx, used)
    primary = available[condition_values[available] == "八成新"]
    secondary = available[condition_values[available] != "八成新"]
    missing_switch = _take_biased(rng, primary, secondary, 5, 3)

    used = np.concatenate([used, missing_switch])
    available = _remaining(all_idx, used)
    primary = available[condition_values[available] == "八成新"]
    secondary = available[condition_values[available] != "八成新"]
    missing_has_box = _take_biased(rng, primary, secondary, 6, 4)

    used = np.concatenate([used, missing_has_box])
    missing_date = _take(rng, _remaining(all_idx, used), 3)

    for i in missing_condition:
        rows[i]["condition"] = None
    for i in missing_usage:
        rows[i]["usage_months"] = None
    for i in missing_switch:
        rows[i]["switch_type"] = None
    for i in missing_has_box:
        rows[i]["has_box"] = None
    for i in missing_date:
        rows[i]["listed_at"] = None

    # 8. 别名/格式不一致：在非缺失行上注入。
    condition_pool = [i for i in range(n_rows) if rows[i]["condition"] == "九成新"]
    condition_alias = _take(rng, np.asarray(condition_pool, dtype=int), 6)
    for i in condition_alias:
        rows[i]["condition"] = "9成新"

    has_box_pool = [i for i in range(n_rows) if rows[i]["has_box"] is not None]
    has_box_alias = _take(rng, np.asarray(has_box_pool, dtype=int), 7)
    for i in has_box_alias[:4]:
        rows[i]["has_box"] = "Y"
    for i in has_box_alias[4:]:
        rows[i]["has_box"] = "N"

    switch_pool = [i for i in range(n_rows) if rows[i]["switch_type"] is not None]
    switch_space = _take(rng, np.asarray(switch_pool, dtype=int), 5)
    for j, i in enumerate(switch_space):
        rows[i]["switch_type"] = str(rows[i]["switch_type"]) + ("  " if j == 0 else " ")

    date_pool = [i for i in range(n_rows) if rows[i]["listed_at"] is not None]
    date_alias = _take(rng, np.asarray(date_pool, dtype=int), 60)
    for i in date_alias[:30]:
        rows[i]["listed_at"] = pd.Timestamp(str(rows[i]["listed_at"])).strftime("%Y/%m/%d")
    for i in date_alias[30:]:
        rows[i]["listed_at"] = pd.Timestamp(str(rows[i]["listed_at"])).strftime("%Y年%m月%d日")

    # 9. 异常值：价格 9999/9，使用月数 -3/240。
    price_high = _take(rng, all_idx, 1)
    price_low = _take(rng, _remaining(all_idx, price_high), 1)
    rows[int(price_high[0])]["listed_price"] = 9999
    rows[int(price_low[0])]["listed_price"] = 9

    usage_pool = [i for i in range(n_rows) if rows[i]["usage_months"] is not None]
    usage_outliers = _take(rng, np.asarray(usage_pool, dtype=int), 2)
    rows[int(usage_outliers[0])]["usage_months"] = -3.0
    rows[int(usage_outliers[1])]["usage_months"] = 240.0

    # 10. 重复：4 行完全重复 + 2 个同 ID 冲突；都从“无问题行”里选。
    issue_idx: set[int] = set()
    for group in (
        missing_condition,
        missing_usage,
        missing_switch,
        missing_has_box,
        missing_date,
        condition_alias,
        has_box_alias,
        switch_space,
        date_alias,
        price_high,
        price_low,
        usage_outliers,
    ):
        issue_idx.update(int(i) for i in group)
    clean_pool = np.asarray([i for i in all_idx if int(i) not in issue_idx], dtype=int)

    duplicate_pool = _take(rng, clean_pool, 8)
    exact_sources, exact_copies = duplicate_pool[:4], duplicate_pool[4:]
    for src, dst in zip(exact_sources, exact_copies):
        rows[int(dst)] = dict(rows[int(src)])

    conflict_pool = _take(rng, _remaining(clean_pool, duplicate_pool), 4)
    conflict_sources, conflict_copies = conflict_pool[:2], conflict_pool[2:]
    for src, dst in zip(conflict_sources, conflict_copies):
        rows[int(dst)] = dict(rows[int(src)])
        delta = 40 if int(rows[int(src)]["listed_price"]) <= 460 else -40
        rows[int(dst)]["listed_price"] = int(rows[int(src)]["listed_price"]) + delta
        rows[int(dst)]["sold_price"] = max(30, min(500, int(rows[int(src)]["sold_price"]) + delta))

    df = pd.DataFrame(rows)
    df["listing_id"] = df["listing_id"].astype("string")
    for col in ("condition", "switch_type", "has_box", "title", "listed_at"):
        df[col] = df[col].astype("string")
    df["usage_months"] = pd.to_numeric(df["usage_months"], errors="coerce").astype("float64")
    df["listed_price"] = df["listed_price"].astype("int64")
    df["sold_price"] = df["sold_price"].astype("int64")
    return df


if __name__ == "__main__":
    print(make_listings().head(8).to_string(index=False))
