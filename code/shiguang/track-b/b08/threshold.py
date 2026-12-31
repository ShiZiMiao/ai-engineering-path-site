"""b08 类别不平衡与阈值：PR-AUC、top-k 复核容量、验证集代价阈值与测试段一次性评估。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
正例极少时不能只看 Accuracy；阈值只能在验证集（val）上按代价与复核容量选，测试段（test）只评一次。
“复核容量”是硬约束：人工每天最多复核 k 条，进复核清单的人数不超过 k；
代价在“进入清单的前 k 条”内计算（漏报=未进清单的正例，误报=进清单的负例）。
校准与阈值不是一回事（校准方法回链上一章《广告算法》，本章不重推 Platt/Isotonic）。
"""

from __future__ import annotations

from typing import Any, Sequence

from metrics import average_precision, cost_at_threshold, topk_metrics

THRESHOLD_GRID = [round(index * 0.01, 2) for index in range(0, 101)]


def evaluate_scores(
    labels: Sequence[int],
    scores: Sequence[float],
    threshold: float,
    review_k: int,
    cost_fn: float,
    cost_fp: float,
) -> dict[str, Any]:
    """一组标签/分数在给定阈值与复核容量下的读数（不平衡指标 + top-k + 容量内代价）。

    复核清单 = 分数 ≥ 阈值里分数最高的前 review_k 条；cost 在该清单内计算。
    top-k 指标始终按“分数最高的前 review_k 条”算，与阈值无关。
    """
    cost = cost_at_threshold(labels, scores, threshold, cost_fn, cost_fp, review_capacity=review_k)
    reviewed_of = cost["reviewed"]
    total = len(labels)
    positives = sum(1 for label in labels if int(label) == 1)
    # 超阈值候选（未截断）：above_threshold 用它的计数做分母
    above = [index for index, score in enumerate(scores) if float(score) >= float(threshold)]
    above_tp = sum(1 for index in above if int(labels[index]) == 1)
    # 复核清单 = 分数 ≥ 阈值里分数最高的前 review_k 条（容量内）
    candidates = sorted(above, key=lambda index: -float(scores[index]))[: max(int(review_k), 0)]
    reviewed = set(candidates)
    reviewed_tp = sum(1 for index in reviewed if int(labels[index]) == 1)
    reviewed_fp = sum(1 for index in reviewed if int(labels[index]) == 0)
    reviewed_tn = total - positives - reviewed_fp
    topk = topk_metrics(labels, scores, review_k)
    return {
        "n": total,
        "positives": positives,
        "positive_rate": round(positives / total, 6) if total else None,
        "threshold": float(threshold),
        "review_capacity_k": int(review_k),
        "above_threshold": len(above),
        "reviewed": reviewed_of,
        "accuracy": round((reviewed_tp + reviewed_tn) / total, 6) if total else None,
        "precision_above_threshold": round(above_tp / len(above), 6) if above else None,
        "recall_above_threshold": round(above_tp / positives, 6) if positives else None,
        "precision_in_capacity": round(reviewed_tp / len(reviewed), 6) if reviewed else None,
        "recall_in_capacity": round(reviewed_tp / positives, 6) if positives else None,
        "average_precision": (round(value, 6) if (value := average_precision(labels, scores)) is not None else None),
        "topk": topk,
        "cost": cost,
    }


def select_threshold_on_val(
    labels: Sequence[int],
    scores: Sequence[float],
    review_k: int,
    cost_fn: float,
    cost_fp: float,
) -> dict[str, Any]:
    """在验证集上按“容量内总代价”选阈值；并列时取更靠后的阈值（更保守、复核更少）。

    复核人数上限为 review_k：阈值只会限制“谁能进清单”，不会让清单超过 k。
    """
    best: dict[str, Any] | None = None
    curve: list[dict[str, Any]] = []
    for threshold in THRESHOLD_GRID:
        cost = cost_at_threshold(labels, scores, threshold, cost_fn, cost_fp, review_capacity=review_k)
        point = {
            "threshold": threshold,
            "reviewed": int(cost["reviewed"]),
            "missed": int(cost["missed"]),
            "false_alarm": int(cost["false_alarm"]),
            "total_cost": round(float(cost["total_cost"]), 6),
        }
        curve.append(point)
        if best is None or point["total_cost"] <= best["total_cost"]:
            best = point
    best_point = next(point for point in curve if point is best)
    return {
        "selected_on_val": best,
        "n_grid": len(curve),
        "cost_curve": curve,
        "min_cost_thresholds": [
            point["threshold"] for point in curve if point["total_cost"] == best_point["total_cost"]
        ],
        "review_capacity_k": int(review_k),
        "note": "阈值只在验证集上按漏报/误报代价与复核容量选；复核人数不超过 k；测试段只评估一次",
    }
