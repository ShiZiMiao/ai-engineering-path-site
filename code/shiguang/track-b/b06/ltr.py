"""b06 Learning to Rank 与 LambdaMART（NumPy 教学最小实现）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
实现最小查询-文档特征、点击标签构造，以及 Pointwise / Pairwise / Listwise 与
LambdaMART 小算例；只在合成夹具上对照 BM25 仅排序与特征 + LTR 的 NDCG@K/MRR。
各范式的损失只作教学最小实现，不替代生产 LTR 库。
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Sequence

import numpy as np

from bm25 import BM25Index
from data import SearchData
from metrics import ranking_summary
from query import tokenize, understand

FEATURE_NAMES = ["bm25", "term_matches", "title_hits", "desc_hits", "doc_len", "quality", "popularity"]
L2 = 1e-4
LAMBDA_ITERATIONS = 8
LAMBDA_LEARNING_RATE = 0.25
TREE_MAX_DEPTH = 2
TREE_MIN_SAMPLES = 5


@dataclass(frozen=True)
class LTRResult:
    """一种排序方法在 eval 查询上的结果。"""

    method: str
    ndcg_at_k: float | None
    mrr: float | None
    recall_at_k: float | None
    train_seconds: float


def sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + float(np.exp(-value)))
    exp_value = float(np.exp(value))
    return exp_value / (1.0 + exp_value)


def doc_text(doc: dict[str, Any]) -> str:
    return f"{doc.get('title', '')} {doc.get('description', '')}"


def build_features(
    data: SearchData,
    docs: Sequence[dict[str, Any]],
    query: dict[str, Any],
    bm25: BM25Index,
) -> np.ndarray:
    """查询-文档对特征（只用文档字段、查询词项与 BM25 分，不含相关性标签/点击标签）。"""
    tokens = understand(query["raw"])["expanded_tokens"]
    token_set = set(tokens)
    rows: list[list[float]] = []
    for doc_idx, doc in enumerate(docs):
        text_tokens = tokenize(doc_text(doc))
        text_set = set(text_tokens)
        title_set = set(tokenize(doc.get("title", "")))
        desc_set = set(tokenize(doc.get("description", "")))
        rows.append(
            [
                float(bm25.score_one(tokens, doc_idx)),
                float(len(token_set & text_set)),
                float(len(token_set & title_set)),
                float(len(token_set & desc_set)),
                float(len(text_tokens)),
                float(doc.get("quality", 0.0)),
                float(doc.get("popularity", 0.0)),
            ]
        )
    return np.asarray(rows, dtype=float)


def click_labels(data: SearchData, query_id: str) -> dict[str, int]:
    """点击标签构造：只取该查询的真实曝光行，clicked 作为 0/1 标签（含位置偏差）。"""
    return {str(row["doc_id"]): int(row["clicked"]) for row in data.click_log if row["query_id"] == query_id}


def _standardize(features: np.ndarray, mean: np.ndarray, std: np.ndarray) -> np.ndarray:
    safe_std = np.where(std > 0, std, 1.0)
    return (features - mean) / safe_std


class PointwiseModel:
    """Pointwise：把每个 (查询, 文档) 当二分类样本，逻辑回归预测点击。"""

    def __init__(self, epochs: int = 300, lr: float = 0.3) -> None:
        self.epochs = epochs
        self.lr = lr
        self.weights: np.ndarray | None = None
        self.mean: np.ndarray | None = None
        self.std: np.ndarray | None = None

    def fit(self, features: np.ndarray, labels: np.ndarray) -> None:
        self.mean = features.mean(axis=0)
        self.std = features.std(axis=0)
        xs = _standardize(features, self.mean, self.std)
        n, d = xs.shape
        weights = np.zeros(d)
        bias = 0.0
        for _ in range(self.epochs):
            logits = xs @ weights + bias
            probs = 1.0 / (1.0 + np.exp(-logits))
            error = probs - labels
            grad_w = xs.T @ error / n + L2 * weights
            grad_b = float(error.mean())
            weights -= self.lr * grad_w
            bias -= self.lr * grad_b
        self.weights = weights
        self.bias = bias

    def scores(self, features: np.ndarray) -> np.ndarray:
        assert self.weights is not None and self.mean is not None and self.std is not None
        return _standardize(features, self.mean, self.std) @ self.weights + self.bias


class PairwiseModel:
    """Pairwise：学同一查询下成对文档的先后偏好（RankNet 风格成对逻辑损失）。"""

    def __init__(self, epochs: int = 200, lr: float = 0.2) -> None:
        self.epochs = epochs
        self.lr = lr
        self.weights: np.ndarray | None = None
        self.mean: np.ndarray | None = None
        self.std: np.ndarray | None = None

    def fit(self, groups: Sequence[tuple[np.ndarray, np.ndarray]]) -> None:
        all_features = np.vstack([features for features, _ in groups])
        self.mean = all_features.mean(axis=0)
        self.std = all_features.std(axis=0)
        pairs_x: list[np.ndarray] = []
        pairs_y: list[int] = []
        for features, labels in groups:
            xs = _standardize(features, self.mean, self.std)
            for i in range(len(labels)):
                for j in range(i + 1, len(labels)):
                    if labels[i] == labels[j]:
                        continue
                    if labels[i] > labels[j]:
                        pairs_x.append(xs[i] - xs[j])
                        pairs_y.append(1)
                    else:
                        pairs_x.append(xs[j] - xs[i])
                        pairs_y.append(1)
        if not pairs_x:
            self.weights = np.zeros(all_features.shape[1])
            return
        diff = np.vstack(pairs_x)
        y = np.asarray(pairs_y, dtype=float)
        n, d = diff.shape
        weights = np.zeros(d)
        for _ in range(self.epochs):
            probs = 1.0 / (1.0 + np.exp(-(diff @ weights)))
            grad = diff.T @ (probs - y) / n + L2 * weights
            weights -= self.lr * grad
        self.weights = weights

    def scores(self, features: np.ndarray) -> np.ndarray:
        assert self.weights is not None and self.mean is not None and self.std is not None
        return _standardize(features, self.mean, self.std) @ self.weights


class ListwiseModel:
    """Listwise：对每个查询的候选列表做 softmax，按点击标签做列表级交叉熵（ListNet 思路）。"""

    def __init__(self, epochs: int = 200, lr: float = 0.2) -> None:
        self.epochs = epochs
        self.lr = lr
        self.weights: np.ndarray | None = None
        self.mean: np.ndarray | None = None
        self.std: np.ndarray | None = None

    def fit(self, groups: Sequence[tuple[np.ndarray, np.ndarray]]) -> None:
        all_features = np.vstack([features for features, _ in groups])
        self.mean = all_features.mean(axis=0)
        self.std = all_features.std(axis=0)
        normalized = [(_standardize(features, self.mean, self.std), labels) for features, labels in groups]
        d = all_features.shape[1]
        weights = np.zeros(d)
        for _ in range(self.epochs):
            grad = np.zeros(d)
            for xs, labels in normalized:
                rel = np.asarray(labels, dtype=float)
                target = rel / rel.sum() if rel.sum() > 0 else np.full(len(rel), 1.0 / len(rel))
                logits = xs @ weights
                logits = logits - logits.max()
                probs = np.exp(logits) / np.exp(logits).sum()
                grad += xs.T @ (probs - target)
            weights -= self.lr * (grad / max(len(normalized), 1) + L2 * weights)
        self.weights = weights

    def scores(self, features: np.ndarray) -> np.ndarray:
        assert self.weights is not None and self.mean is not None and self.std is not None
        return _standardize(features, self.mean, self.std) @ self.weights


class RegressionTree:
    """最小 CART 回归树（仅用于 LambdaMART 拟合 lambda 梯度）。"""

    def __init__(self, max_depth: int = TREE_MAX_DEPTH, min_samples: int = TREE_MIN_SAMPLES) -> None:
        self.max_depth = max_depth
        self.min_samples = min_samples
        self.feature: int | None = None
        self.threshold: float | None = None
        self.value: float = 0.0
        self.left: RegressionTree | None = None
        self.right: RegressionTree | None = None

    def fit(self, features: np.ndarray, targets: np.ndarray, depth: int = 0) -> None:
        self.value = float(targets.mean()) if len(targets) else 0.0
        if depth >= self.max_depth or len(targets) < 2 * self.min_samples:
            return
        best_gain = 0.0
        best_feature = -1
        best_threshold = 0.0
        parent_sse = float(((targets - self.value) ** 2).sum())
        for feature in range(features.shape[1]):
            values = np.unique(features[:, feature])
            if len(values) < 2:
                continue
            for threshold in values[:-1]:
                mask = features[:, feature] <= threshold
                left_n = int(mask.sum())
                right_n = len(targets) - left_n
                if left_n < self.min_samples or right_n < self.min_samples:
                    continue
                left_sse = float(((targets[mask] - targets[mask].mean()) ** 2).sum())
                right_sse = float(((targets[~mask] - targets[~mask].mean()) ** 2).sum())
                gain = parent_sse - left_sse - right_sse
                if gain > best_gain:
                    best_gain = gain
                    best_feature = feature
                    best_threshold = float(threshold)
        if best_feature < 0:
            return
        mask = features[:, best_feature] <= best_threshold
        self.feature = best_feature
        self.threshold = best_threshold
        self.left = RegressionTree(self.max_depth, self.min_samples)
        self.right = RegressionTree(self.max_depth, self.min_samples)
        self.left.fit(features[mask], targets[mask], depth + 1)
        self.right.fit(features[~mask], targets[~mask], depth + 1)

    def predict_one(self, row: np.ndarray) -> float:
        if self.feature is None or self.threshold is None or self.left is None or self.right is None:
            return self.value
        if row[self.feature] <= self.threshold:
            return self.left.predict_one(row)
        return self.right.predict_one(row)

    def predict(self, features: np.ndarray) -> np.ndarray:
        return np.asarray([self.predict_one(row) for row in features], dtype=float)


def _dcg(gains: Sequence[float]) -> float:
    return sum(gain / np.log2(index + 2) for index, gain in enumerate(gains))


def _rank_order(scores: np.ndarray, doc_ids: Sequence[str]) -> list[int]:
    """按分数降序排文档下标；并列时按文档 ID 升序，保证确定性。"""
    return sorted(range(len(doc_ids)), key=lambda idx: (-float(scores[idx]), doc_ids[idx]))


def _lambdas_for_query(scores: np.ndarray, labels: np.ndarray, doc_ids: Sequence[str]) -> np.ndarray:
    """简化 LambdaMART：按当前排序计算每篇文档的 lambda（NDCG 增益差 × sigmoid 概率）。"""
    order = _rank_order(scores, doc_ids)
    rank_by_idx = {doc_idx: rank for rank, doc_idx in enumerate(order, start=1)}
    gains = np.power(2.0, labels) - 1.0
    ideal = np.sort(gains)[::-1]
    idcg = _dcg(ideal)
    if idcg <= 0:
        return np.zeros_like(scores)
    lambdas = np.zeros_like(scores)
    for i in range(len(labels)):
        for j in range(len(labels)):
            if labels[i] <= labels[j]:
                continue
            swap_gain = abs(1.0 / np.log2(rank_by_idx[i] + 1) - 1.0 / np.log2(rank_by_idx[j] + 1))
            delta = (gains[i] - gains[j]) * swap_gain / idcg
            rho = sigmoid(-(scores[i] - scores[j]))
            lambdas[i] += delta * rho
            lambdas[j] -= delta * rho
    return lambdas


class LambdaMARTModel:
    """LambdaMART 小算例：GBDT 回归树拟合 lambda 梯度，按学习率累加迭代更新。"""

    def __init__(
        self,
        iterations: int = LAMBDA_ITERATIONS,
        learning_rate: float = LAMBDA_LEARNING_RATE,
        max_depth: int = TREE_MAX_DEPTH,
    ) -> None:
        self.iterations = iterations
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.trees: list[RegressionTree] = []
        self.initial_scores: list[float] = []

    def fit(self, groups: Sequence[tuple[np.ndarray, np.ndarray, Sequence[str]]]) -> None:
        self.initial_scores = [0.0 for _ in groups]
        for _ in range(self.iterations):
            all_rows: list[np.ndarray] = []
            all_lambdas: list[float] = []
            for group_idx, (features, labels, doc_ids) in enumerate(groups):
                scores = self._scores_for_group(features, group_idx)
                lambdas = _lambdas_for_query(scores, labels, doc_ids)
                all_rows.extend(features)
                all_lambdas.extend(lambdas)
            tree = RegressionTree(max_depth=self.max_depth)
            tree.fit(np.vstack(all_rows), np.asarray(all_lambdas, dtype=float))
            self.trees.append(tree)

    def _scores_for_group(self, features: np.ndarray, group_idx: int) -> np.ndarray:
        scores = np.full(len(features), self.initial_scores[group_idx] if group_idx < len(self.initial_scores) else 0.0)
        for tree in self.trees:
            scores = scores + self.learning_rate * tree.predict(features)
        return scores

    def scores(self, features: np.ndarray, group_idx: int = 0) -> np.ndarray:
        scores = np.full(len(features), self.initial_scores[group_idx] if group_idx < len(self.initial_scores) else 0.0)
        for tree in self.trees:
            scores = scores + self.learning_rate * tree.predict(features)
        return scores


def ranked_docs(scores: np.ndarray, doc_ids: Sequence[str]) -> list[str]:
    """把分数映射成文档 ID 的排序列表（全量小语料，不截断候选；并列按 ID）。"""
    return [doc_ids[idx] for idx in _rank_order(scores, doc_ids)]


def bm25_ranked(data: SearchData, docs: Sequence[dict[str, Any]], query: dict[str, Any], bm25: BM25Index) -> list[str]:
    """BM25 召回顺序：查询理解后的词项打分，返回按分数降序的全量文档 ID。"""
    tokens = understand(query["raw"])["expanded_tokens"]
    scores = np.asarray(bm25.scores(tokens), dtype=float)
    return ranked_docs(scores, [str(doc["doc_id"]) for doc in docs])


def evaluate_ltr(data: SearchData, k: int = 10) -> list[LTRResult]:
    """对照 BM25 仅排序与三种 LTR 与 LambdaMART，在 eval 查询上算 NDCG@K/MRR。"""
    docs = data.docs
    doc_ids = [str(doc["doc_id"]) for doc in docs]
    eval_queries = [query for query in data.queries if query["split"] == "eval"]
    train_queries = [query for query in data.queries if query["split"] == "train"]
    bm25 = BM25Index(docs)

    raw_rankings = {q["query_id"]: bm25_ranked(data, docs, q, bm25) for q in eval_queries}
    results: list[LTRResult] = []

    def _record(method: str, rankings: dict[str, list[str]], elapsed: float) -> None:
        summary = ranking_summary(rankings, data.relevance, k=k)
        results.append(
            LTRResult(
                method=method,
                ndcg_at_k=summary["ndcg_at_k"],
                mrr=summary["mrr"],
                recall_at_k=summary["recall_at_k"],
                train_seconds=round(elapsed, 4),
            )
        )

    _record("bm25_only", raw_rankings, 0.0)

    features_by_query = {q["query_id"]: build_features(data, docs, q, bm25) for q in train_queries + eval_queries}
    doc_index_by_id = {str(doc["doc_id"]): idx for idx, doc in enumerate(docs)}

    # 训练样本：只取 train 查询的曝光行与点击标签（评估查询不进入训练，相关性标签不进特征）。
    point_rows: list[np.ndarray] = []
    point_labels: list[int] = []
    pair_groups: list[tuple[np.ndarray, np.ndarray]] = []
    list_groups: list[tuple[np.ndarray, np.ndarray]] = []
    lm_groups: list[tuple[np.ndarray, np.ndarray, Sequence[str]]] = []
    for query in train_queries:
        qid = query["query_id"]
        features = features_by_query[qid]
        clicks = click_labels(data, qid)
        exposed = sorted(clicks)
        rows = np.vstack([features[doc_index_by_id[doc_id]] for doc_id in exposed])
        labels = np.asarray([clicks[doc_id] for doc_id in exposed], dtype=int)
        point_rows.append(rows)
        point_labels.extend(int(label) for label in labels)
        pair_groups.append((rows, labels))
        list_groups.append((rows, labels))
        lm_groups.append((rows, labels, exposed))

    point_model = PointwiseModel()
    started = time.perf_counter()
    point_model.fit(np.vstack(point_rows), np.asarray(point_labels, dtype=float))
    point_elapsed = time.perf_counter() - started
    point_rankings = {
        q["query_id"]: ranked_docs(point_model.scores(features_by_query[q["query_id"]]), doc_ids) for q in eval_queries
    }
    _record("pointwise", point_rankings, point_elapsed)

    pair_model = PairwiseModel()
    started = time.perf_counter()
    pair_model.fit(pair_groups)
    pair_model_elapsed = time.perf_counter() - started
    pair_rankings = {
        q["query_id"]: ranked_docs(pair_model.scores(features_by_query[q["query_id"]]), doc_ids) for q in eval_queries
    }
    _record("pairwise", pair_rankings, pair_model_elapsed)

    list_model = ListwiseModel()
    started = time.perf_counter()
    list_model.fit(list_groups)
    list_elapsed = time.perf_counter() - started
    list_rankings = {
        q["query_id"]: ranked_docs(list_model.scores(features_by_query[q["query_id"]]), doc_ids) for q in eval_queries
    }
    _record("listwise", list_rankings, list_elapsed)

    lm_model = LambdaMARTModel()
    started = time.perf_counter()
    lm_model.fit(lm_groups)
    lm_elapsed = time.perf_counter() - started
    lm_rankings = {
        q["query_id"]: ranked_docs(lm_model.scores(features_by_query[q["query_id"]], group_idx=0), doc_ids)
        for q in eval_queries
    }
    _record("lambdamart", lm_rankings, lm_elapsed)
    return results
