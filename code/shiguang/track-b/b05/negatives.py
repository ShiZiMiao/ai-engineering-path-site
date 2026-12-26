"""b05 负样本采样策略与诊断（教学最小实现）。

合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。
四类负样本来源：随机、曝光未点击、Batch 内负样本、热门打压；
假负例清洗是对前三类负样本过滤已点击/同品类项后合并成 cleaned，不是独立来源。
并做采样偏差诊断与时间窗一致性检查（train 过去 / val 未来，未来泄漏计数）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from data import HORIZON_SECONDS, TRAIN_CUTOFF

STRATEGIES = ("random", "exposure_unclicked", "in_batch", "popularity_downsample", "cleaned")

__all__ = [
    "STRATEGIES",
    "NegativeSet",
    "build_negatives",
    "clean_false_negatives",
    "nominal_vs_effective",
    "time_window_check",
]


@dataclass(frozen=True)
class NegativeSet:
    """一次负样本构造的结果：正样本对、四类负样本对与 cleaned（前三类清洗后合并）、假负例清洗计数。"""

    positives: list[tuple[str, str, int]]
    negatives: dict[str, list[tuple[str, str, int]]]
    false_negatives_removed: dict[str, int]


def _pairs(exposures: Sequence[dict[str, Any]], split: str, clicked: int) -> list[tuple[str, str, int]]:
    return [
        (str(row["user_id"]), str(row["item_id"]), int(row["exposure_time"]))
        for row in exposures
        if row["split"] == split and int(row["clicked"]) == clicked
    ]


def _clicked_before(exposures: Sequence[dict[str, Any]], cutoff: int) -> dict[str, set[str]]:
    """cutoff 之前每个用户点击过的商品（用于识别假负例）。"""
    clicked: dict[str, set[str]] = {}
    for row in exposures:
        if int(row["exposure_time"]) <= cutoff and int(row["clicked"]) == 1:
            clicked.setdefault(str(row["user_id"]), set()).add(str(row["item_id"]))
    return clicked


def clean_false_negatives(
    negatives: Sequence[tuple[str, str, int]],
    exposures: Sequence[dict[str, Any]],
    category_by_item: dict[str, int],
    cutoff: int = TRAIN_CUTOFF,
) -> tuple[list[tuple[str, str, int]], int]:
    """假负例清洗：去掉“用户 cutoff 之前已点击过的商品”与“同品类（同族）商品”。

    返回 (清洗后的负样本对, 被去掉的条数)。只做过滤，不做降权。
    """
    clicked = _clicked_before(exposures, cutoff)
    clicked_categories: dict[str, set[int]] = {}
    for user_id, item_ids in clicked.items():
        clicked_categories[user_id] = {category_by_item[item_id] for item_id in item_ids if item_id in category_by_item}
    kept: list[tuple[str, str, int]] = []
    removed = 0
    for user_id, item_id, t in negatives:
        if item_id in clicked.get(user_id, set()):
            removed += 1
            continue
        if category_by_item.get(item_id) in clicked_categories.get(user_id, set()):
            removed += 1
            continue
        kept.append((user_id, item_id, t))
    return kept, removed


def build_negatives(
    exposures: Sequence[dict[str, Any]],
    items: Sequence[dict[str, Any]],
    users: Sequence[dict[str, Any]],
    split: str,
    seed: int = 5302,
) -> NegativeSet:
    """在指定切分上构造正样本、四类负样本与 cleaned（前三类清洗后合并）；负样本时点与正样本同一时间窗。"""
    rng = np.random.default_rng(seed)
    user_ids = [str(row["user_id"]) for row in users]
    item_ids = [str(row["item_id"]) for row in items]
    category_by_item = {str(row["item_id"]): int(row["category"]) for row in items}
    popularity = {str(row["item_id"]): float(row["popularity"]) for row in items}

    positives = _pairs(exposures, split, clicked=1)
    unclicked = _pairs(exposures, split, clicked=0)
    cutoff = TRAIN_CUTOFF if split == "train" else HORIZON_SECONDS

    # 1) 随机负样本：从全库随机抽（均匀），每个正样本抽满 2 条（抽到正商品则重抽）；负样本沿用正样本时间戳。
    random_negatives: list[tuple[str, str, int]] = []
    for user_id, pos_item, t in positives:
        drawn = 0
        while drawn < 2:
            neg_item = item_ids[int(rng.integers(0, len(item_ids)))]
            if neg_item == pos_item:
                continue
            random_negatives.append((user_id, neg_item, t))
            drawn += 1

    # 2) 曝光未点击负样本：真实曝光但没点的记录，全部保留。
    exposure_negatives = list(unclicked)
    if len(exposure_negatives) < len(positives):
        need = len(positives) - len(exposure_negatives)
        for _ in range(need):
            user_id = user_ids[int(rng.integers(0, len(user_ids)))]
            neg_item = item_ids[int(rng.integers(0, len(item_ids)))]
            exposure_negatives.append((user_id, neg_item, 0))

    # 3) Batch 内负样本：同一 batch 其他正样本对应的商品当负例（批大小 4）。
    batch_negatives: list[tuple[str, str, int]] = []
    for i, (user_id, pos_item, t) in enumerate(positives):
        for offset in range(1, 4):
            if len(positives) <= 1:
                break
            other_item = positives[(i + offset) % len(positives)][1]
            if other_item != pos_item:
                batch_negatives.append((user_id, other_item, t))

    # 4) 热门打压：按 1/popularity 重采样物品（每个物品被抽到的机会拉平），降低热门商品成为负样本的概率。
    #    只做负样本重采样，未做 logQ 校正；因此只压低负样本集合热门占比，不保证 top-K hot_share 下降。
    weights = np.array([1.0 / max(popularity[item_id], 1e-9) for item_id in item_ids])
    weights = weights / weights.sum()
    popularity_negatives: list[tuple[str, str, int]] = []
    for user_id, pos_item, t in positives:
        drawn = 0
        while drawn < 2:
            neg_item = item_ids[int(rng.choice(len(item_ids), p=weights))]
            if neg_item == pos_item:
                continue
            popularity_negatives.append((user_id, neg_item, t))
            drawn += 1

    # 5) 假负例清洗：对随机、曝光未点击与 batch 内负样本过滤已点击与同品类项，再合并成 cleaned 集合。
    cleaned_parts: list[tuple[str, str, int]] = []
    removed_counts: dict[str, int] = {}
    for name, pairs in (
        ("random", random_negatives),
        ("exposure_unclicked", exposure_negatives),
        ("in_batch", batch_negatives),
    ):
        kept, removed = clean_false_negatives(pairs, exposures, category_by_item, cutoff=cutoff)
        cleaned_parts.extend(kept)
        removed_counts[name] = removed

    return NegativeSet(
        positives=positives,
        negatives={
            "random": random_negatives,
            "exposure_unclicked": exposure_negatives,
            "in_batch": batch_negatives,
            "popularity_downsample": popularity_negatives,
            "cleaned": cleaned_parts,
        },
        false_negatives_removed=removed_counts,
    )


def nominal_vs_effective(
    negatives: dict[str, list[tuple[str, str, int]]],
    items: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """采样偏差诊断：各策略负样本的规模、覆盖商品数与热门商品占比（只作合成演示）。"""
    popularity = {str(row["item_id"]): float(row["popularity"]) for row in items}
    sorted_items = sorted(popularity, key=lambda item_id: (-popularity[item_id], item_id))
    top_n = max(1, len(sorted_items) // 5)
    hot_items = set(sorted_items[:top_n])
    stats: dict[str, Any] = {}
    for name, pairs in sorted(negatives.items()):
        hot_ratio = sum(1 for _, item_id, _ in pairs if item_id in hot_items) / len(pairs) if pairs else 0.0
        stats[name] = {
            "n_negatives": len(pairs),
            "distinct_items": len({item_id for _, item_id, _ in pairs}),
            "hot_item_share": round(hot_ratio, 4),
            "users_with_negatives": len({user_id for user_id, _, _ in pairs}),
        }
    return {
        "hot_definition": f"top {top_n} items by popularity",
        "hot_items": sorted(hot_items),
        "strategies": stats,
        "note": "合成演示统计；不是平台日志读数",
    }


def time_window_check(
    exposures: Sequence[dict[str, Any]],
    positives: Sequence[tuple[str, str, int]],
    negatives: dict[str, list[tuple[str, str, int]]],
    split: str = "train",
) -> dict[str, Any]:
    """时间窗一致性检查：负样本时点必须落在所选切分的时间窗内；另查 train 转化标签不晚于切点。"""
    train_times = [int(row["exposure_time"]) for row in exposures if row["split"] == "train"]
    val_times = [int(row["exposure_time"]) for row in exposures if row["split"] == "val"]
    train_max = max(train_times, default=0)
    val_min = min(val_times, default=0)
    pos_times = [t for _, _, t in positives]
    window_start = 0 if split == "train" else TRAIN_CUTOFF
    window_end = TRAIN_CUTOFF if split == "train" else HORIZON_SECONDS
    future_leaks = 0
    for pairs in negatives.values():
        for _user_id, _item_id, t in pairs:
            # t=0 是非曝光记录的补位时间戳，不算泄漏；其余记录必须落在所选切分的时间窗内。
            if t > 0 and not (window_start <= t < window_end):
                future_leaks += 1
    label_future = sum(
        1
        for row in exposures
        if row["split"] == "train"
        and int(row["clicked"]) == 1
        and int(row["convert_known"]) == 1
        and row["convert_time"] is not None
        and int(row["convert_time"]) > TRAIN_CUTOFF
    )
    return {
        "split": split,
        "window_start": window_start,
        "window_end": window_end,
        "train_cutoff_seconds": TRAIN_CUTOFF,
        "train_max_exposure_time": train_max,
        "val_min_exposure_time": val_min,
        "train_before_val": bool(train_times)
        and bool(val_times)
        and train_max < TRAIN_CUTOFF
        and val_min >= TRAIN_CUTOFF
        and train_max < val_min,
        "positive_time_span": [min(pos_times) if pos_times else None, max(pos_times) if pos_times else None],
        "future_leak_count": future_leaks,
        "train_label_future_count": label_future,
        "time_window_aligned": future_leaks == 0 and label_future == 0,
    }
