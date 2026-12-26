"""b08 评分卡与可解释性：分箱、WOE/IV、最小逻辑回归评分卡、拒绝推断与分数贡献。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
WOE 约定：WOE = ln(坏占比 / 好占比)，IV = Σ(坏占比 − 好占比) × WOE；
评分卡为教学最小实现（WOE 线性打分 + 逻辑回归），不是生产风控模型。
SHAP 业务解释只做分数贡献与口径边界（相关≠因果、解释是模型行为），
用线性贡献或对少量特征精确计算 Shapley 值并做相加性检查；不引入 SHAP 库，公式回链基础册第 31 章。
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Callable, Sequence

EPS = 1e-6
N_BINS = 4


def bin_edges(values: Sequence[float], n_bins: int = N_BINS) -> list[float]:
    """分箱边界：唯一取值少（二值/离散计数/规则分）时按取值中点建箱；连续特征按分位切并去重。

    唯一取值 ≤ n_bins 时返回 len(unique)-1 个中点边界，让每个取值单独成箱，避免图/规则类稀疏特征
    出现 [1,1,1] 这种重复边界把 1 和 12 放进同一箱。
    """
    ordered_unique = sorted(set(float(value) for value in values))
    if len(ordered_unique) <= 1:
        return []
    if len(ordered_unique) <= n_bins:
        return [round((left + right) / 2.0, 6) for left, right in zip(ordered_unique, ordered_unique[1:])]
    ordered = sorted(float(value) for value in values)
    edges: list[float] = []
    for index in range(1, n_bins):
        position = index * len(ordered) // n_bins
        edge = ordered[min(position, len(ordered) - 1)]
        if not edges or edge > edges[-1]:
            edges.append(edge)
    return edges


def assign_bin(value: float, edges: Sequence[float]) -> int:
    """左闭右开分箱：value < edges[0] 为 0，依次类推；大于等于最后一个边界为最后一箱。"""
    for index, edge in enumerate(edges):
        if float(value) < float(edge):
            return index
    return len(edges)


def woe_iv(
    labels: Sequence[int],
    values: Sequence[float],
    edges: Sequence[float],
    sample_weights: Sequence[float] | None = None,
) -> dict[str, Any]:
    """按分箱算 WOE = ln(坏占比/好占比) 与 IV = Σ(坏占比−好占比)×WOE。

    给出 sample_weights 时，坏/好占比按样本权重加权求和（拒绝推断的分层重加权对照也用加权 WOE/IV）。
    """
    if not labels or len(labels) != len(values):
        raise ValueError("WOE/IV 需要非空且等长的 labels 与 values")
    weights = [1.0] * len(labels) if sample_weights is None else [float(weight) for weight in sample_weights]
    good_total = sum(weight for label, weight in zip(labels, weights) if int(label) == 0)
    bad_total = sum(weight for label, weight in zip(labels, weights) if int(label) == 1)
    n_bins = len(edges) + 1
    good_counts = [0.0] * n_bins
    bad_counts = [0.0] * n_bins
    for label, value, weight in zip(labels, values, weights):
        bucket = assign_bin(float(value), edges)
        if int(label) == 1:
            bad_counts[bucket] += weight
        else:
            good_counts[bucket] += weight
    rows: list[dict[str, Any]] = []
    iv = 0.0
    for bucket in range(n_bins):
        good_rate = max(good_counts[bucket] / good_total, EPS) if good_total else EPS
        bad_rate = max(bad_counts[bucket] / bad_total, EPS) if bad_total else EPS
        woe = math.log(bad_rate / good_rate)
        contribution = (bad_rate - good_rate) * woe
        iv += contribution
        rows.append(
            {
                "bin": bucket,
                "good": round(good_counts[bucket], 6),
                "bad": round(bad_counts[bucket], 6),
                "good_rate": round(good_rate, 6),
                "bad_rate": round(bad_rate, 6),
                "woe": round(woe, 6),
                "iv_contribution": round(contribution, 6),
            }
        )
    return {
        "bins": rows,
        "iv": round(iv, 6),
        "n_bins": n_bins,
        "good_total": round(good_total, 6),
        "bad_total": round(bad_total, 6),
    }


def fit_scorecard(
    labels: Sequence[int],
    feature_columns: dict[str, Sequence[float]],
    n_bins: int = N_BINS,
    sample_weights: Sequence[float] | None = None,
) -> dict[str, Any]:
    """对每个特征分箱并算 WOE/IV，拼成 WOE 线性评分卡（权重由最小逻辑回归拟合并按 IV 展示）。

    sample_weights 为 None 时每行权重 1（仅获批样本训练对照）；给出时按样本权重拟合
    （拒绝推断的分层重加权对照）。
    """
    if not feature_columns:
        raise ValueError("评分卡至少需要一个特征")
    sample_weights = [1.0] * len(labels) if sample_weights is None else [float(weight) for weight in sample_weights]
    columns: dict[str, dict[str, Any]] = {}
    design_rows: list[list[float]] = [[] for _ in labels]
    for name, values in feature_columns.items():
        values_list = [float(value) for value in values]
        edges = bin_edges(values_list, n_bins) if n_bins > 1 else []
        table = woe_iv(labels, values_list, edges, sample_weights=sample_weights)
        lookup = [row["woe"] for row in table["bins"]]
        columns[name] = {"edges": edges, "woe": lookup, "iv": table["iv"], "bins": table["bins"]}
        for index, value in enumerate(values_list):
            design_rows[index].append(lookup[assign_bin(value, edges)])
    weights = _fit_logistic(design_rows, labels, sample_weights)
    intercept = weights[0]
    feature_weights = {name: round(float(weight), 6) for name, weight in zip(columns, weights[1:])}
    return {
        "n_bins": n_bins,
        "columns": columns,
        "intercept": round(float(intercept), 6),
        "weights": feature_weights,
        "iv_by_feature": {name: columns[name]["iv"] for name in columns},
        "weighted_training": sample_weights is not None and any(weight != 1.0 for weight in sample_weights),
    }


def _fit_logistic(
    design_rows: Sequence[Sequence[float]],
    labels: Sequence[int],
    sample_weights: Sequence[float] | None = None,
) -> list[float]:
    """最小逻辑回归（批量梯度下降 + L2），返回 [截距, 权重...]；教学最小实现，不重推训练（基础册第 30 章）。

    sample_weights 默认全 1；拒绝推断对照用分层权重。
    """
    n_features = len(design_rows[0]) if design_rows else 0
    beta = [0.0] * (n_features + 1)
    learning_rate = 0.3
    l2 = 0.05
    weights = [1.0] * len(design_rows) if sample_weights is None else [float(w) for w in sample_weights]
    weight_total = max(sum(weights), 1e-12)
    for _ in range(200):
        gradient = [0.0] * (n_features + 1)
        for row, label, row_weight in zip(design_rows, labels, weights):
            z = beta[0] + sum(weight * value for weight, value in zip(beta[1:], row))
            p = 1.0 / (1.0 + math.exp(-z)) if z >= 0 else math.exp(z) / (1.0 + math.exp(z))
            diff = (p - float(label)) * row_weight
            gradient[0] += diff
            for j in range(n_features):
                gradient[j + 1] += diff * row[j]
        beta[0] -= learning_rate * gradient[0] / weight_total
        for j in range(n_features):
            beta[j + 1] -= learning_rate * (gradient[j + 1] / weight_total + l2 * beta[j + 1])
    return beta


def score_scorecard(
    scorecard: dict[str, Any],
    accounts: list[dict[str, Any]],
    features: dict[str, dict[str, float]],
) -> dict[str, float]:
    """给每个账户算分数（WOE 加权和 + 截距经 sigmoid，输出 0–1 风险分）。"""
    scores: dict[str, float] = {}
    for account in accounts:
        account_id = str(account["account_id"])
        row = features.get(account_id, {})
        z = float(scorecard["intercept"])
        for name, weight in scorecard["weights"].items():
            column = scorecard["columns"][name]
            value = float(row.get(name, 0.0))
            bucket = assign_bin(value, column["edges"])
            z += float(weight) * float(column["woe"][bucket])
        scores[account_id] = 1.0 / (1.0 + math.exp(-z)) if z >= 0 else math.exp(z) / (1.0 + math.exp(z))
    return scores


def rejection_inference(
    accounts: list[dict[str, Any]],
    reviews: list[dict[str, Any]],
    features: dict[str, dict[str, float]] | None = None,
    feature_names: Sequence[str] = (),
    train_ids: set[str] | None = None,
    eval_ids: set[str] | None = None,
    review_k: int = 10,
) -> dict[str, Any]:
    """拒绝推断的教学对照：仅获批样本训练 vs 按“新/老账户”分层重加权（写清假设）。

    假设：审批标签只在获批账户上观察到；被拒账户的真实风险近似由获批样本中同层（新/老账户）的
    坏样本率代表；重加权把获批样本按 1 / 获批率 放大，避免模型只学“好审批”的那批账户。
    给出 features/feature_names 时，两套模型都在 train 段获批样本上训练、在 eval 段（val/test
    带标签账户）上评估一次。
    """
    from metrics import average_precision, topk_metrics

    approved_labels: dict[str, int] = {}
    rejected_accounts: set[str] = set()
    for record in reviews:
        if int(record["approved"]) == 1 and int(record["review_flag"]) in (0, 1):
            approved_labels[str(record["account_id"])] = int(record["review_flag"])
        elif int(record["approved"]) == 0:
            rejected_accounts.add(str(record["account_id"]))
    strata: dict[str, dict[str, int]] = {"new": {"approved": 0, "rejected": 0}, "old": {"approved": 0, "rejected": 0}}
    stratum_of: dict[str, str] = {}
    for account in accounts:
        account_id = str(account["account_id"])
        key = "new" if int(account["is_new"]) == 1 else "old"
        stratum_of[account_id] = key
        if account_id in approved_labels:
            strata[key]["approved"] += 1
        elif account_id in rejected_accounts:
            strata[key]["rejected"] += 1
    weights: dict[str, float] = {}
    for key, counts in strata.items():
        total = counts["approved"] + counts["rejected"]
        approval_rate = counts["approved"] / total if total else 0.0
        weights[key] = round(1.0 / approval_rate, 6) if approval_rate > 0 else 1.0
    approved_bad_rates = {
        key: round(
            sum(1 for account_id, label in approved_labels.items() if label == 1 and stratum_of.get(account_id) == key)
            / max(strata[key]["approved"], 1),
            6,
        )
        for key in strata
    }
    train_pool = [account_id for account_id in approved_labels if (train_ids is None or account_id in train_ids)]
    eval_pool = [account_id for account_id in approved_labels if (eval_ids is None or account_id in eval_ids)]
    comparison: dict[str, Any] = {"note": "未提供特征/标签，跳过两套模型对照"}
    if features is not None and train_pool and eval_pool and feature_names:
        design = {
            name: [float(features[account_id].get(name, 0.0)) for account_id in train_pool] for name in feature_names
        }
        labels = [int(approved_labels[account_id]) for account_id in train_pool]
        reweighted = [weights[stratum_of.get(account_id, "old")] for account_id in train_pool]
        plain_model = fit_scorecard(labels, design)
        weighted_model = fit_scorecard(labels, design, sample_weights=reweighted)
        eval_labels = [int(approved_labels[account_id]) for account_id in eval_pool]
        plain_scores = score_scorecard(plain_model, [{"account_id": account_id} for account_id in eval_pool], features)
        weighted_scores = score_scorecard(
            weighted_model, [{"account_id": account_id} for account_id in eval_pool], features
        )
        plain_values = [plain_scores[account_id] for account_id in eval_pool]
        weighted_values = [weighted_scores[account_id] for account_id in eval_pool]
        plain_ap = average_precision(eval_labels, plain_values)
        weighted_ap = average_precision(eval_labels, weighted_values)

        def _summary(model: dict[str, Any], values: list[float], ap: float | None) -> dict[str, Any]:
            return {
                "intercept": model["intercept"],
                "weights": model["weights"],
                "average_precision": round(ap, 6) if ap is not None else None,
                "topk": topk_metrics(eval_labels, values, review_k),
            }

        comparison = {
            "train_n": len(train_pool),
            "eval_n": len(eval_pool),
            "plain_approved_only": _summary(plain_model, plain_values, plain_ap),
            "reweighted_by_stratum": _summary(weighted_model, weighted_values, weighted_ap),
            "delta_average_precision": (
                round(weighted_ap - plain_ap, 6) if (plain_ap is not None and weighted_ap is not None) else None
            ),
            "note": "两套模型都只在 train 获批样本上训练；重加权版按 1/获批率 放大样本权重；评估在 val/test 带标签账户上做一次",
        }
    return {
        "approved_count": len(approved_labels),
        "rejected_count": len(rejected_accounts),
        "strata": strata,
        "reweight_by_stratum": weights,
        "approved_bad_rate_by_stratum": approved_bad_rates,
        "comparison": comparison,
        "note": "教学对照假设：被拒样本真实风险用同层获批样本坏率近似；缺失标签不是真值，不能按正/负例硬填",
    }


def linear_contributions(beta: Sequence[float], row: Sequence[float], feature_names: Sequence[str]) -> dict[str, float]:
    """线性模型（logit 空间）的分数贡献：weight × value，各项加截距等于 logit。"""
    z = float(beta[0])
    terms: dict[str, float] = {}
    for name, weight, value in zip(feature_names, beta[1:], row):
        term = float(weight) * float(value)
        terms[name] = round(term, 6)
        z += term
    terms["intercept"] = round(float(beta[0]), 6)
    terms["total_logit"] = round(z, 6)
    return terms


def exact_shapley(
    predict_logit: Callable[[Sequence[float]], float],
    row: Sequence[float],
    feature_names: Sequence[str],
    baseline: Sequence[float] | None = None,
) -> dict[str, Any]:
    """对小特征集精确计算 Shapley 值：对特征子集求边际贡献的加权平均；附相加性检查。"""
    n_features = len(feature_names)
    base = list(baseline) if baseline is not None else [0.0] * n_features
    reference = [float(value) for value in base]
    actual = [float(value) for value in row]
    values: dict[str, float] = {}
    for name in feature_names:
        values[name] = 0.0
    factorial = [math.factorial(index) for index in range(n_features + 1)]
    for size in range(n_features):
        weight = factorial[size] * factorial[n_features - size - 1] / factorial[n_features]
        for subset in itertools.combinations(range(n_features), size):
            subset_set = set(subset)
            base_point = [actual[j] if j in subset_set else reference[j] for j in range(n_features)]
            base_value = float(predict_logit(base_point))
            for j in range(n_features):
                if j in subset_set:
                    continue
                with_j = list(base_point)
                with_j[j] = actual[j]
                marginal = float(predict_logit(with_j)) - base_value
                values[feature_names[j]] += weight * marginal
    contributions = {name: round(values[name], 6) for name in feature_names}
    total = round(sum(contributions.values()), 6)
    expected = round(float(predict_logit(actual)) - float(predict_logit(reference)), 6)
    return {
        "contributions": contributions,
        "sum_contributions": total,
        "expected_difference": expected,
        "additivity_ok": abs(total - expected) < 1e-4,
        "baseline": reference,
        "row": actual,
    }
