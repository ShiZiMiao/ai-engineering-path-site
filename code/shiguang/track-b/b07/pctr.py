"""b07 最小 pCTR/pCVR 预估基线：分桶加权统计 + 层次平滑（NumPy/纯 Python 教学实现）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
只在广告岗位语境做最小预估：只用曝光前可得特征（广告 ID、广告类目与页面类目是否匹配）
做分桶统计，按样本量向父级桶平滑；不重推逻辑回归/FM 或特征交叉（基础册第 30 章与
《推荐系统全链路》已讲），不是生产广告预估模型，也不含点击/转化标签或任何后验字段作为特征。

最小基线故意只用广告与类目匹配两个特征（广告位、时段等特征回链《推荐系统全链路》
《特征平台与实时特征》）：`data.py` 的训练段流量集中在高点击广告位、近期/评估段更均衡，
按历史日志估出的原始分因此系统性偏高，正好用来演示“为什么必须做概率校准”。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from metrics import auc_metrics, log_loss

CTR_AD_PRIOR_WEIGHT = 20.0
CTR_CELL_PRIOR_WEIGHT = 10.0
CVR_AD_PRIOR_WEIGHT = 10.0
CVR_CELL_PRIOR_WEIGHT = 10.0
FEATURE_NAMES = ["ad_id", "match"]


@dataclass(frozen=True)
class RateTable:
    """分层平滑比率表：每个键保存 (正例数, 样本数, 估计概率)。"""

    global_rate: float
    cell: dict[tuple[str, ...], tuple[int, int, float]]
    n_rows: int


def _match(row: dict[str, Any]) -> int:
    return 1 if str(row.get("ad_category")) == str(row.get("page_category")) else 0


def _shrink(positive: int, total: int, parent: float, weight: float) -> float:
    """向父级概率平滑：样本少时更靠近父级，样本多时更靠近观测比率。"""
    return (positive + weight * parent) / (total + weight) if total + weight > 0 else parent


def _fit_rate(
    rows: Sequence[dict[str, Any]],
    label_col: str,
    ad_weight: float,
    cell_weight: float,
) -> RateTable:
    """通用两层平滑：全局 → 广告 → (广告, 类目匹配)。"""
    if not rows:
        raise ValueError("训练日志为空，无法拟合概率表")
    labels = [int(row.get(label_col, 0)) for row in rows]
    global_rate = sum(labels) / len(labels)
    ad_stats: dict[tuple[str, ...], list[int]] = {}
    cell_stats: dict[tuple[str, ...], list[int]] = {}
    for row, label in zip(rows, labels):
        ad_id = str(row["ad_id"])
        match = str(_match(row))
        for bucket, key in ((ad_stats, (ad_id,)), (cell_stats, (ad_id, match))):
            entry = bucket.setdefault(key, [0, 0])
            entry[0] += label
            entry[1] += 1
    ad_rate = {key: _shrink(positive, total, global_rate, ad_weight) for key, (positive, total) in ad_stats.items()}
    cell: dict[tuple[str, ...], tuple[int, int, float]] = {}
    for key, (positive, total) in cell_stats.items():
        parent = ad_rate.get((key[0],), global_rate)
        cell[key] = (positive, total, _shrink(positive, total, parent, cell_weight))
    return RateTable(global_rate=global_rate, cell=cell, n_rows=len(rows))


def fit_ctr(rows: Sequence[dict[str, Any]]) -> RateTable:
    """pCTR 分层统计：全局 → 广告 → (广告, 类目匹配)。"""
    return _fit_rate(rows, "clicked", CTR_AD_PRIOR_WEIGHT, CTR_CELL_PRIOR_WEIGHT)


def fit_cvr(clicked_rows: Sequence[dict[str, Any]]) -> RateTable:
    """pCVR 分层统计：只在点击日志上拟合。

    转化稀疏且可能延迟到达：这里只定义“点击后是否转化”的观察窗口，
    不展开延迟标签与采样策略（回链《特征平台与实时特征》《推荐模型进阶》）。
    """
    return _fit_rate(clicked_rows, "converted", CVR_AD_PRIOR_WEIGHT, CVR_CELL_PRIOR_WEIGHT)


def _lookup(table: RateTable, ad_id: str, match: int) -> float:
    """先取 (广告, 类目匹配) 单元；未见过时退回全局率。"""
    entry = table.cell.get((ad_id, str(match)))
    return entry[2] if entry is not None else table.global_rate


def predict_pctr(table: RateTable, row: dict[str, Any]) -> float:
    """用曝光前特征查表得到 pCTR；未见过的键退回全局率。"""
    return float(_lookup(table, str(row["ad_id"]), _match(row)))


def predict_pcvr(table: RateTable, row: dict[str, Any]) -> float:
    """用曝光前特征查表得到 pCVR；未见过的键退回全局率。"""
    return float(_lookup(table, str(row["ad_id"]), _match(row)))


def predict_pctr_pair(table: RateTable, ad_id: str, match: int) -> float:
    """给竞价候选用的查表入口：只用 ad_id 与类目是否匹配。"""
    return float(_lookup(table, str(ad_id), int(match)))


def predict_pcvr_pair(table: RateTable, ad_id: str, match: int) -> float:
    """给竞价候选用的查表入口：只用 ad_id 与类目是否匹配。"""
    return float(_lookup(table, str(ad_id), int(match)))


def score_rows(rows: Sequence[dict[str, Any]], ctr_table: RateTable, cvr_table: RateTable) -> list[dict[str, Any]]:
    """给每条日志打分，输出 pCTR 与 pCVR（原始分，未校准）。"""
    scored: list[dict[str, Any]] = []
    for row in rows:
        scored.append(
            {
                **row,
                "pctr_raw": round(predict_pctr(ctr_table, row), 6),
                "pcvr_raw": round(predict_pcvr(cvr_table, row), 6),
            }
        )
    return scored


def evaluate_pctr(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """pCTR 预估读数：AUC、LogLoss、平均预测与实际点击率（不重推指标定义）。"""
    if not rows:
        return {"n": 0, "mean_pred": None, "actual_rate": None, "log_loss": None, "roc_auc": None}
    labels = [int(row["clicked"]) for row in rows]
    probs = [float(row["pctr_raw"]) for row in rows]
    return {
        "n": len(rows),
        "positives": sum(labels),
        "mean_pred": round(sum(probs) / len(probs), 6),
        "actual_rate": round(sum(labels) / len(labels), 6),
        "log_loss": round(log_loss(labels, probs), 6),
        **auc_metrics(labels, probs),
    }


def evaluate_pcvr(clicked_rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """pCVR 预估读数：只在点击样本上评估；转化极稀疏时 AUC 可能无定义。"""
    if not clicked_rows:
        return {"n": 0, "positives": 0, "mean_pred": None, "actual_rate": None, "log_loss": None, "roc_auc": None}
    labels = [int(row["converted"]) for row in clicked_rows]
    probs = [float(row["pcvr_raw"]) for row in clicked_rows]
    return {
        "n": len(clicked_rows),
        "positives": sum(labels),
        "mean_pred": round(sum(probs) / len(probs), 6),
        "actual_rate": round(sum(labels) / len(labels), 6),
        "log_loss": round(log_loss(labels, probs), 6),
        **auc_metrics(labels, probs),
    }
