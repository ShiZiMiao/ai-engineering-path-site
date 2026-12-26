"""b03 CTR 最小模型：NumPy 教学实现 LR 与 FM（L2 必做）。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
教学最小实现，不是生产模型；不对模型优劣下结论、不报排名。
不引入 PyTorch；Wide & Deep / DeepFM / DCN 只在正文 L1 讲结构与取舍。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from metrics import ctr_log_loss, roc_auc_score

__all__ = ["FM", "FeatureIndexer", "LogisticRegression", "evaluate_ctr"]


def _sigmoid(values: np.ndarray) -> np.ndarray:
    clipped = np.clip(values, -30.0, 30.0)
    return 1.0 / (1.0 + np.exp(-clipped))


def _to_indices(rows: Sequence[dict[str, str]], indexer: "FeatureIndexer") -> list[list[int]]:
    return [indexer.transform(row) for row in rows]


class FeatureIndexer:
    """把稀疏类别特征映射成 0..n_fields-1 的字段与 0..n_cats-1 的类别索引。"""

    def __init__(self, fields: Sequence[str]) -> None:
        if not fields:
            raise ValueError("fields 不能为空")
        self.fields = list(fields)
        self._maps: dict[str, dict[str, int]] = {field: {} for field in self.fields}
        self._offset: dict[str, int] = {}
        self.n_cats = 0

    def fit(self, rows: Sequence[dict[str, str]]) -> "FeatureIndexer":
        for field in self.fields:
            values = sorted({str(row[field]) for row in rows})
            self._maps[field] = {value: idx for idx, value in enumerate(values)}
        offset = 0
        for field in self.fields:
            self._offset[field] = offset
            offset += max(len(self._maps[field]), 1)
        self.n_cats = offset
        return self

    def transform(self, row: dict[str, str]) -> list[int]:
        indices: list[int] = []
        for field in self.fields:
            mapping = self._maps.get(field, {})
            value = str(row.get(field, ""))
            if value in mapping:
                indices.append(self._offset[field] + mapping[value])
        return indices


@dataclass
class LogisticRegression:
    """CTR 逻辑回归基线（NumPy 最小实现；回链基础册第 30 章，不重讲训练循环）。"""

    seed: int = 5102
    lr: float = 0.5
    epochs: int = 60
    l2: float = 0.01
    weights: np.ndarray | None = None
    bias: float = 0.0
    train_seconds: float | None = None

    def fit(self, rows: Sequence[dict[str, str]], indexer: FeatureIndexer) -> "LogisticRegression":
        import time

        rng = np.random.default_rng(self.seed)
        self.weights = rng.normal(0.0, 0.01, size=indexer.n_cats)
        self.bias = 0.0
        indices = _to_indices(rows, indexer)
        labels = np.array([int(row["clicked"]) for row in rows], dtype=float)
        start = time.perf_counter()
        for _ in range(self.epochs):
            logits = np.array([self.bias + float(self.weights[idx].sum()) for idx in indices])
            probs = _sigmoid(logits)
            residual = probs - labels
            grad = self.l2 * self.weights
            for row_idx, idx in enumerate(indices):
                grad[idx] += residual[row_idx]
            self.weights -= self.lr * grad / len(indices)
            self.bias -= self.lr * float(residual.mean())
        self.train_seconds = time.perf_counter() - start
        return self

    def predict_proba(self, rows: Sequence[dict[str, str]], indexer: FeatureIndexer) -> np.ndarray:
        if self.weights is None:
            raise ValueError("模型未训练")
        logits = np.array(
            [self.bias + float(self.weights[idx].sum()) for idx in _to_indices(rows, indexer)],
            dtype=float,
        )
        return _sigmoid(logits)


@dataclass
class FM:
    """因子分解机（二阶特征交叉，NumPy 最小实现）；k 为隐向量维度。"""

    n_factors: int = 4
    seed: int = 5103
    lr: float = 0.3
    epochs: int = 50
    l2: float = 0.01
    w: np.ndarray | None = None
    v: np.ndarray | None = None
    bias: float = 0.0
    train_seconds: float | None = None

    def fit(self, rows: Sequence[dict[str, str]], indexer: FeatureIndexer) -> "FM":
        import time

        rng = np.random.default_rng(self.seed)
        self.w = np.zeros(indexer.n_cats)
        self.v = rng.normal(0.0, 0.05, size=(indexer.n_cats, self.n_factors))
        self.bias = 0.0
        indices = _to_indices(rows, indexer)
        labels = np.array([int(row["clicked"]) for row in rows], dtype=float)
        start = time.perf_counter()
        for _ in range(self.epochs):
            grad_w = self.l2 * self.w
            grad_v = self.l2 * self.v
            bias_grad = 0.0
            for row_idx, idx in enumerate(indices):
                if not idx:
                    continue
                linear = float(self.w[idx].sum())
                v_sum = self.v[idx].sum(axis=0)
                pairwise = 0.5 * float((v_sum**2 - (self.v[idx] ** 2).sum(axis=0)).sum())
                prob = float(_sigmoid(np.array([self.bias + linear + pairwise]))[0])
                residual = prob - labels[row_idx]
                bias_grad += residual
                for cat in idx:
                    grad_w[cat] += residual
                    grad_v[cat] += residual * (v_sum - self.v[cat])
            self.w -= self.lr * grad_w / len(indices)
            self.v -= self.lr * grad_v / len(indices)
            self.bias -= self.lr * bias_grad / len(indices)
        self.train_seconds = time.perf_counter() - start
        return self

    def predict_proba(self, rows: Sequence[dict[str, str]], indexer: FeatureIndexer) -> np.ndarray:
        if self.w is None or self.v is None:
            raise ValueError("模型未训练")
        logits: list[float] = []
        for idx in _to_indices(rows, indexer):
            if not idx:
                logits.append(self.bias)
                continue
            linear = float(self.w[idx].sum())
            v_sum = self.v[idx].sum(axis=0)
            pairwise = 0.5 * float((v_sum**2 - (self.v[idx] ** 2).sum(axis=0)).sum())
            logits.append(self.bias + linear + pairwise)
        return _sigmoid(np.array(logits, dtype=float))


def evaluate_ctr(
    model: Any,
    train_rows: Sequence[dict[str, str]],
    val_rows: Sequence[dict[str, str]],
    fields: Sequence[str],
) -> dict[str, Any]:
    """在同一合成 CTR 夹具上训练并评估 LR/FM；返回 AUC、LogLoss 与训练耗时。"""
    indexer = FeatureIndexer(fields).fit(train_rows)
    model.fit(train_rows, indexer)
    probs = [float(p) for p in model.predict_proba(val_rows, indexer)]
    labels = [int(row["clicked"]) for row in val_rows]
    auc = roc_auc_score(labels, probs)
    return {
        "model": type(model).__name__,
        "n_train": len(train_rows),
        "n_val": len(val_rows),
        "auc": auc,
        "log_loss": ctr_log_loss(labels, probs),
        "train_seconds": model.train_seconds,
        "seed": model.seed,
    }
