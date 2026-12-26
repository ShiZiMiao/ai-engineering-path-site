"""第 31 章 L3：从零实现 CART 的一次分裂与深度 2 小树。

只服务 §3.1 的诊断，不进入统一验收；完整工程实现仍用 sklearn。
"""

from __future__ import annotations

import numpy as np

Tree = dict[str, object]


def gini(y: np.ndarray) -> float:
    """二分类 Gini：1 − Σ p_k²；叶越纯，值越小。"""
    values = np.asarray(y, dtype=int)
    if len(values) == 0:
        return 0.0
    p1 = float(values.mean())
    return float(1.0 - p1**2 - (1.0 - p1) ** 2)


def variance(y: np.ndarray) -> float:
    """回归叶的方差（MSE）；叶内目标越集中，值越小。"""
    values = np.asarray(y, dtype=float)
    if len(values) == 0:
        return 0.0
    return float(np.var(values))


def _impurity(y: np.ndarray, criterion: str) -> float:
    if criterion == "gini":
        return gini(y)
    if criterion == "variance":
        return variance(y)
    raise ValueError(f"unknown criterion: {criterion}")


def best_split(
    x: np.ndarray,
    y: np.ndarray,
    criterion: str = "gini",
    min_samples_leaf: int = 1,
) -> dict[str, float]:
    """枚举排序后的相邻中点，返回加权不纯度最低的一刀。"""
    features = np.asarray(x, dtype=float)
    target = np.asarray(y)
    if features.ndim == 1:
        features = features.reshape(-1, 1)
    n_rows, n_features = features.shape
    parent = _impurity(target, criterion)
    best: dict[str, float] = {
        "feature": -1.0,
        "threshold": float("nan"),
        "impurity": parent,
        "gain": 0.0,
    }

    for feature in range(n_features):
        order = np.argsort(features[:, feature], kind="mergesort")
        x_sorted = features[order, feature]
        y_sorted = target[order]
        for i in range(min_samples_leaf, n_rows - min_samples_leaf + 1):
            if x_sorted[i] == x_sorted[i - 1]:
                continue
            left = y_sorted[:i]
            right = y_sorted[i:]
            weighted = (len(left) * _impurity(left, criterion)) / n_rows
            weighted += (len(right) * _impurity(right, criterion)) / n_rows
            gain = parent - weighted
            if gain > best["gain"]:
                best = {
                    "feature": float(feature),
                    "threshold": float((x_sorted[i - 1] + x_sorted[i]) / 2.0),
                    "impurity": float(weighted),
                    "gain": float(gain),
                }
    return best


def grow_tree(
    x: np.ndarray,
    y: np.ndarray,
    depth: int = 0,
    max_depth: int = 2,
    criterion: str = "gini",
    min_samples_leaf: int = 1,
) -> Tree:
    """递归长到 max_depth；叶节点返回预测值。"""
    target = np.asarray(y)
    prediction = float(target.mean()) if criterion == "variance" else int(round(target.mean()))
    leaf: Tree = {"leaf": True, "prediction": prediction, "n": int(len(target))}
    if depth >= max_depth or len(target) < 2 * min_samples_leaf:
        return leaf
    split = best_split(x, target, criterion=criterion, min_samples_leaf=min_samples_leaf)
    if split["gain"] <= 0.0 or split["feature"] < 0:
        return leaf

    feature = int(split["feature"])
    mask = np.asarray(x, dtype=float)[:, feature] <= split["threshold"]
    if mask.sum() < min_samples_leaf or (~mask).sum() < min_samples_leaf:
        return leaf
    return {
        "leaf": False,
        "feature": feature,
        "threshold": split["threshold"],
        "prediction": prediction,
        "n": int(len(target)),
        "left": grow_tree(
            np.asarray(x)[mask],
            target[mask],
            depth + 1,
            max_depth,
            criterion,
            min_samples_leaf,
        ),
        "right": grow_tree(
            np.asarray(x)[~mask],
            target[~mask],
            depth + 1,
            max_depth,
            criterion,
            min_samples_leaf,
        ),
    }


def predict_one(tree: Tree, row: np.ndarray) -> float:
    """按树走一行；叶节点返回预测。"""
    node = tree
    while not bool(node["leaf"]):
        feature = int(node["feature"])
        threshold = float(node["threshold"])
        node = node["left"] if row[feature] <= threshold else node["right"]  # type: ignore[index]
    return float(node["prediction"])


def predict_tree(tree: Tree, x: np.ndarray) -> np.ndarray:
    """对多行逐行走树；教学实现，不做向量化。"""
    return np.asarray([predict_one(tree, row) for row in np.asarray(x, dtype=float)])
