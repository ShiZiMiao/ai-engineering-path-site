"""b08 指标适配：公共评测包只读别名加载；PR-AUC、PSI、top-k 复核容量与代价本地补充。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
`code/shiguang/common/evaluation/metrics.py` 是分类/排序指标唯一真源：本文件按文件路径
以别名 common_eval_metrics 只读加载 roc_auc_score 与 classification_metrics，不复制、不改写。
PR-AUC（基础册第 29 章与《评测体系》未提供可直接复用实现）、PSI、top-k 复核容量
与代价曲线在本文件本地补充；WOE/IV 在 `scorecard.py`（那里依赖分箱边界与标签），不在本文件。
阈值/代价/PR 基础口径回链基础册第 29 章与《评测体系》，不重推定义。
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Sequence

COMMON_EVALUATION = Path(__file__).resolve().parents[2] / "common" / "evaluation"
COMMON_METRICS_PATH = COMMON_EVALUATION / "metrics.py"


def _load_common_metrics() -> ModuleType:
    """按文件路径只读加载公共评测包 metrics.py，起别名避免与本文件冲突。"""
    if "common_eval_metrics" in sys.modules:
        return sys.modules["common_eval_metrics"]
    spec = importlib.util.spec_from_file_location("common_eval_metrics", COMMON_METRICS_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载公共评测包：{COMMON_METRICS_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["common_eval_metrics"] = module
    spec.loader.exec_module(module)
    return module


_common = _load_common_metrics()
MetricError = _common.MetricError
roc_auc_score = _common.roc_auc_score
classification_metrics = _common.classification_metrics

__all__ = [
    "COMMON_EVALUATION",
    "MetricError",
    "average_precision",
    "classification_summary",
    "cost_at_threshold",
    "psi",
    "roc_auc_score",
    "topk_metrics",
]


def average_precision(labels: Sequence[int], scores: Sequence[float]) -> float | None:
    """PR-AUC 的平均精度写法：按分数降序，累加每次命中时的精度与召回增量。"""
    if not labels:
        raise MetricError("输入为空，无法计算 PR-AUC")
    positives = sum(1 for label in labels if int(label) == 1)
    if positives == 0:
        return None
    order = sorted(range(len(scores)), key=lambda index: -float(scores[index]))
    hits = 0
    total = 0.0
    for rank, index in enumerate(order, start=1):
        if int(labels[index]) == 1:
            hits += 1
            total += hits / rank
    return total / positives


def classification_summary(labels: Sequence[int], probs: Sequence[float], threshold: float) -> dict[str, Any]:
    """只读调用公共包 classification_metrics（契约只做角色映射与阈值），再加 PR-AUC。"""
    if not labels:
        raise MetricError("输入为空，无法计算分类读数")
    rows = [{"label": str(int(y)), "score": f"{float(p):.12f}"} for y, p in zip(labels, probs)]
    contract = {"label_col": "label", "score_col": "score", "thresholds": {"classification_threshold": threshold}}
    result = classification_metrics(rows, contract)
    return {
        "n": result["n"],
        "threshold": threshold,
        "confusion": result["confusion"],
        "metrics": {**result["metrics"], "average_precision": average_precision(labels, probs)},
    }


def topk_metrics(labels: Sequence[int], scores: Sequence[float], k: int) -> dict[str, Any]:
    """复核容量为 k 时的读数：精确率@K、Recall@K、捕获率（查到的正例 / 全部正例）。

    取分数最高的前 K 条为复核清单；K 超过样本数时取全部。捕获率与 Recall@K 在
    “清单=前 K 条”的口径下数值相同，都表示查到的正例占全部正例的比例。
    """
    if k <= 0:
        return {"k": int(k), "precision_at_k": None, "recall_at_k": None, "capture_rate": None}
    order = sorted(range(len(scores)), key=lambda index: -float(scores[index]))
    selected = order[: min(int(k), len(order))]
    positives = sum(1 for label in labels if int(label) == 1)
    found = sum(1 for index in selected if int(labels[index]) == 1)
    return {
        "k": int(len(selected)),
        "precision_at_k": found / len(selected) if selected else None,
        "recall_at_k": found / positives if positives else None,
        "capture_rate": found / positives if positives else None,
    }


def cost_at_threshold(
    labels: Sequence[int],
    scores: Sequence[float],
    threshold: float,
    cost_false_negative: float,
    cost_false_positive: float,
    review_capacity: int | None = None,
) -> dict[str, Any]:
    """按代价算阈值代价：漏报（分数 < 阈值或超出复核容量、未复核的正例）与误报（进入复核清单的负例）。

    给出 review_capacity 时，只有分数 ≥ 阈值里分数最高的前 k 条能进人工复核清单；
    其余候选不进复核（正例记为漏报，负例不计误报）。复核人数不超过 k。
    """
    candidates = [index for index, score in enumerate(scores) if float(score) >= float(threshold)]
    if review_capacity is not None:
        candidates = sorted(candidates, key=lambda index: -float(scores[index]))[: max(int(review_capacity), 0)]
    reviewed = set(candidates)
    missed = 0
    false_alarm = 0
    for index, label in enumerate(labels):
        if int(label) == 1 and index not in reviewed:
            missed += 1
        if int(label) == 0 and index in reviewed:
            false_alarm += 1
    total_cost = missed * float(cost_false_negative) + false_alarm * float(cost_false_positive)
    return {
        "threshold": float(threshold),
        "reviewed": len(reviewed),
        "missed": missed,
        "false_alarm": false_alarm,
        "total_cost": total_cost,
        "mean_cost": total_cost / max(len(labels), 1),
    }


def _smoothed_rate(count: int, total: int, epsilon: float = 1e-6) -> float:
    return max(count / total if total else 0.0, epsilon)


def psi(baseline_counts: Sequence[int], current_counts: Sequence[int], epsilon: float = 1e-6) -> dict[str, Any]:
    """PSI = Σ(当前占比 − 基线占比) × ln(当前占比 ÷ 基线占比)；空桶占比用 epsilon 平滑。"""
    base_total = sum(int(value) for value in baseline_counts)
    curr_total = sum(int(value) for value in current_counts)
    if base_total == 0 or curr_total == 0:
        raise MetricError("PSI 需要非空的基线段与当前段计数")
    if len(baseline_counts) != len(current_counts):
        raise MetricError("PSI 的基线/当前分箱数必须一致")
    terms: list[float] = []
    for base_count, curr_count in zip(baseline_counts, current_counts):
        base_rate = _smoothed_rate(int(base_count), base_total, epsilon)
        curr_rate = _smoothed_rate(int(curr_count), curr_total, epsilon)
        terms.append((curr_rate - base_rate) * math.log(curr_rate / base_rate))
    return {"psi": float(sum(terms)), "n_bins": len(terms), "base_total": base_total, "current_total": curr_total}
