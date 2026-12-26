"""b04 在线学习对照：NumPy 最小逻辑回归（在线 SGD vs 周期批量重训）。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
延迟标签必须与预测时记录的特征快照配对：训练统一读预测时快照，不重算当前特征。
教学最小实现，不是生产模型；回链基础册第 30 章，不重推梯度推导。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Sequence

import numpy as np

from features import feature_vector
from metrics import log_loss, roc_auc_score
from registry import FeatureRegistry


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + float(np.exp(-value)))
    exp = float(np.exp(value))
    return exp / (1.0 + exp)


@dataclass
class OnlineLearningResult:
    """一次在线/周期对照的结果；所有读数只作本机复跑演示。"""

    mode: str
    n_samples: int
    update_count: int
    predictions: list[dict[str, Any]] = field(default_factory=list)
    auc: float | None = None
    log_loss: float | None = None


def _predict(weights: np.ndarray, bias: float, vector: Sequence[float]) -> float:
    logit = float(np.dot(weights, np.asarray(vector, dtype=float)) + bias)
    return _sigmoid(logit)


def _sgd_step(
    weights: np.ndarray, bias: float, vector: Sequence[float], label: int, lr: float
) -> tuple[np.ndarray, float]:
    prob = _predict(weights, bias, vector)
    grad = prob - float(label)
    x = np.asarray(vector, dtype=float)
    return weights - lr * grad * x, bias - lr * grad


def _fit_batch(
    rows: np.ndarray,
    labels: Sequence[int],
    *,
    seed: int,
    lr: float,
    epochs: int,
) -> tuple[np.ndarray, float]:
    """在已到达标签的样本上做最小批量逻辑回归（NumPy，固定 seed）。"""
    rng = np.random.default_rng(seed)
    weights = rng.normal(0.0, 0.01, size=rows.shape[1])
    bias = 0.0
    y = np.asarray(labels, dtype=float)
    for _ in range(epochs):
        logits = np.clip(rows @ weights + bias, -30.0, 30.0)
        probs = 1.0 / (1.0 + np.exp(-logits))
        err = probs - y
        weights -= lr * (rows.T @ err) / max(len(rows), 1)
        bias -= lr * float(err.mean())
    return weights, bias


def run_online_learning(
    registry: FeatureRegistry,
    samples: Sequence[dict[str, Any]],
    snapshots: dict[str, dict[str, Any]],
    *,
    mode: str = "online",
    lr: float = 0.2,
    periodic_every: int = 15,
    seed: int = 5210,
    batch_epochs: int = 20,
) -> OnlineLearningResult:
    """按时间线回放样本：预测前先用当时已到达的标签更新模型。

    - 每个样本在 sample_time 用当前模型打分，特征来自预测时快照；
    - 预测只使用当前模型和预测时快照；标签在 label_time 到达后才用于更新
      （online：每条到达标签做一步 SGD；periodic：每 N 条已到达标签用当前全部已到达标签重训一次）；
    - 延迟标签配对的是预测时快照（校验 snapshot.at == sample_time），不重算当前特征。
    """
    if mode not in ("online", "periodic"):
        raise ValueError(f"未知 mode：{mode}")
    ordered = sorted(samples, key=lambda row: (int(row["sample_time"]), str(row["sample_id"])))
    labels_by_arrival = sorted(samples, key=lambda row: (int(row["label_time"]), str(row["sample_id"])))
    labels_on_hand: list[tuple[list[float], int]] = []
    label_cursor = 0

    n_features = len(registry.all())
    weights = np.zeros(n_features)
    bias = 0.0
    update_count = 0
    arrived_since_retrain = 0
    predictions: list[dict[str, Any]] = []

    for sample in ordered:
        sample_time = int(sample["sample_time"])
        sample_id = str(sample["sample_id"])
        snap = snapshots.get(sample_id)
        if snap is None:
            raise KeyError(f"样本缺少预测时快照：{sample_id}")
        if int(snap["at"]) != sample_time:
            raise ValueError(f"特征快照时点与样本时点不一致：{sample_id}")

        # 1) 标签到达：只用 label_time <= sample_time 的标签，配预测时快照，不重算特征
        #    update_count 计更新动作：online 为每条到达标签一次 SGD；periodic 为每满 N 条重训一次
        while (
            label_cursor < len(labels_by_arrival) and int(labels_by_arrival[label_cursor]["label_time"]) <= sample_time
        ):
            arrived = labels_by_arrival[label_cursor]
            arrived_id = str(arrived["sample_id"])
            arrived_snap = snapshots.get(arrived_id)
            if arrived_snap is None:
                raise KeyError(f"延迟标签缺少预测时快照：{arrived_id}")
            if int(arrived_snap["at"]) != int(arrived["sample_time"]):
                raise ValueError(f"特征快照时点与预测时点不一致：{arrived_id}")
            vector = feature_vector(registry, arrived_snap["values"])
            labels_on_hand.append((vector, int(arrived["label"])))
            label_cursor += 1
            if mode == "online":
                weights, bias = _sgd_step(weights, bias, vector, int(arrived["label"]), lr)
                update_count += 1
            else:
                arrived_since_retrain += 1
                if arrived_since_retrain >= periodic_every:
                    rows = np.asarray([item[0] for item in labels_on_hand], dtype=float)
                    labels = [item[1] for item in labels_on_hand]
                    weights, bias = _fit_batch(rows, labels, seed=seed, lr=lr, epochs=batch_epochs)
                    update_count += 1
                    arrived_since_retrain = 0

        # 2) 预测：当前模型 + 预测时快照
        vector = feature_vector(registry, snap["values"])
        prob = _predict(weights, bias, vector)
        predictions.append(
            {
                "sample_id": sample_id,
                "sample_time": sample_time,
                "label_time": int(sample["label_time"]),
                "label": int(sample["label"]),
                "prob": prob,
                "snapshot_at": int(snap["at"]),
            }
        )

    labels_all = [row["label"] for row in predictions]
    probs_all = [row["prob"] for row in predictions]
    return OnlineLearningResult(
        mode=mode,
        n_samples=len(predictions),
        update_count=update_count,
        predictions=predictions,
        auc=roc_auc_score(labels_all, probs_all),
        log_loss=log_loss(labels_all, probs_all),
    )


def snapshot_consistency_check(result: OnlineLearningResult) -> dict[str, Any]:
    """核对每次预测使用的都是预测时快照：snapshot_at == sample_time <= label_time。"""
    violations = [
        row["sample_id"]
        for row in result.predictions
        if not (row["snapshot_at"] == row["sample_time"] and row["sample_time"] <= row["label_time"])
    ]
    return {
        "n_predictions": len(result.predictions),
        "violations": len(violations),
        "snapshot_pairing_ok": not violations,
    }
