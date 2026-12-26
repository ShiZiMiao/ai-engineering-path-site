"""b07 指标适配：只读复用公共评测包的分类指标；校准分箱/LogLoss/竞价与预算对照指标本地补充。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
`code/shiguang/common/evaluation/metrics.py` 是分类/排序指标唯一真源：本文件按文件路径
以别名 common_eval_metrics 只读加载 roc_auc_score 与 classification_metrics，不复制、不改写。
公共包未提供可直接复用的适配（LogLoss、等宽校准分箱读数、曝光集中度/多样性）在本文件本地补充；
可靠性分箱与 Brier 回链基础册第 29 章 L3，ECE 定义见《评测体系》“指标落地：阈值、置信区间与成本”一节
（基础册第 29 章未讲 ECE）；公共 `calibration.py` 只作口径参考，不复制。
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Mapping, Sequence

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
    "auc_metrics",
    "calibration_bins",
    "calibration_summary",
    "classification_summary",
    "exposure_concentration",
    "log_loss",
    "roc_auc_score",
]


def log_loss(labels: Sequence[int], probs: Sequence[float], eps: float = 1e-12) -> float:
    """二分类 LogLoss：对预测概率裁剪到 [eps, 1-eps] 后取平均负对数似然。"""
    if not labels:
        raise MetricError("输入为空，无法计算 LogLoss")
    clipped = [min(max(float(p), eps), 1.0 - eps) for p in probs]
    return -sum(y * math.log(p) + (1 - y) * math.log(1 - p) for y, p in zip(labels, clipped)) / len(labels)


def auc_metrics(labels: Sequence[int], probs: Sequence[float]) -> dict[str, Any]:
    """只读调用公共包 roc_auc_score；单一类别时返回 None 并给出原因。"""
    auc = roc_auc_score(labels, probs)
    return {"roc_auc": auc, "roc_auc_unavailable": None if auc is not None else "只有一个类别，ROC-AUC 无定义"}


def classification_summary(labels: Sequence[int], probs: Sequence[float], threshold: float) -> dict[str, Any]:
    """只读调用公共包 classification_metrics（契约只做角色映射与阈值），再加 LogLoss。"""
    if not labels:
        raise MetricError("输入为空，无法计算分类读数")
    rows = [{"label": str(int(y)), "score": f"{float(p):.12f}"} for y, p in zip(labels, probs)]
    contract = {"label_col": "label", "score_col": "score", "thresholds": {"classification_threshold": threshold}}
    result = classification_metrics(rows, contract)
    return {
        "n": result["n"],
        "threshold": threshold,
        "confusion": result["confusion"],
        "metrics": {**result["metrics"], "log_loss": log_loss(labels, probs)},
        "unavailable": result.get("unavailable", {}),
    }


def calibration_bins(labels: Sequence[int], probs: Sequence[float], n_bins: int = 10) -> dict[str, Any]:
    """等宽分箱的可靠性读数：每箱计数、平均预测概率、实际正例率、ECE 与 Brier。

    可靠性分箱与 Brier 回链基础册第 29 章 L3，ECE 见《评测体系》；空箱跳过并在 empty_bins 记下标；
    分箱数 n_bins 由调用方给定，不提供默认值之外的静默默认。
    """
    if n_bins <= 0:
        raise MetricError("n_bins 必须是正整数")
    if not labels or len(labels) != len(probs):
        raise MetricError("labels 与 probs 必须非空且等长")
    n = len(labels)
    buckets: list[list[int]] = [[] for _ in range(n_bins)]
    for index, prob in enumerate(probs):
        if not 0.0 <= float(prob) <= 1.0:
            raise MetricError(f"第 {index + 1} 个预测值 {prob!r} 不在 [0, 1]，不能当概率分箱")
        buckets[min(int(float(prob) * n_bins), n_bins - 1)].append(index)
    bins: list[dict[str, Any]] = []
    empty_bins: list[int] = []
    ece = 0.0
    for bucket_index, indices in enumerate(buckets):
        if not indices:
            empty_bins.append(bucket_index)
            bins.append(
                {
                    "bin": bucket_index,
                    "range_low": bucket_index / n_bins,
                    "range_high": (bucket_index + 1) / n_bins,
                    "count": 0,
                    "mean_pred": None,
                    "actual_rate": None,
                }
            )
            continue
        mean_pred = sum(float(probs[i]) for i in indices) / len(indices)
        actual_rate = sum(int(labels[i]) for i in indices) / len(indices)
        ece += len(indices) / n * abs(mean_pred - actual_rate)
        bins.append(
            {
                "bin": bucket_index,
                "range_low": bucket_index / n_bins,
                "range_high": (bucket_index + 1) / n_bins,
                "count": len(indices),
                "mean_pred": round(mean_pred, 6),
                "actual_rate": round(actual_rate, 6),
            }
        )
    brier = sum((float(p) - int(y)) ** 2 for y, p in zip(labels, probs)) / n
    return {
        "n": n,
        "n_bins": n_bins,
        "bins": bins,
        "empty_bins": empty_bins,
        "ece": round(ece, 6),
        "brier": round(brier, 6),
    }


def calibration_summary(labels: Sequence[int], probs: Sequence[float], n_bins: int = 10) -> dict[str, Any]:
    """一场校准对照的汇总读数：校准分箱 + ECE/Brier + LogLoss + AUC（不重推定义）。"""
    binned = calibration_bins(labels, probs, n_bins=n_bins)
    return {
        **binned,
        "log_loss": round(log_loss(labels, probs), 6),
        **auc_metrics(labels, probs),
        "mean_pred": round(sum(float(p) for p in probs) / len(probs), 6) if probs else None,
        "actual_rate": round(sum(int(y) for y in labels) / len(labels), 6) if labels else None,
    }


def exposure_concentration(exposures_by_ad: Mapping[str, int]) -> dict[str, Any]:
    """曝光集中度：HHI（Herfindahl-Hirschman Index，各广告曝光份额平方和）、
    Top1/Top3 份额（曝光最多的 1 个 / 3 个广告合计占比）与有曝光的广告数。"""
    counts = {ad_id: int(count) for ad_id, count in exposures_by_ad.items() if count > 0}
    total = sum(counts.values())
    if total <= 0:
        return {"total": 0, "hhi": None, "top1_share": None, "top3_share": None, "active_ads": 0}
    shares = sorted((count / total for count in counts.values()), reverse=True)
    return {
        "total": total,
        "hhi": round(sum(share**2 for share in shares), 6),
        "top1_share": round(shares[0], 6),
        "top3_share": round(sum(shares[:3]), 6),
        "active_ads": len(counts),
    }
