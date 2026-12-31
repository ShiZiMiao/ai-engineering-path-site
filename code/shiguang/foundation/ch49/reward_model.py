"""Bradley-Terry preference model for the chapter 13 toy data."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from features import FEATURE_NAMES, feature_vector


def sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


def pair_features(pair: dict[str, object]) -> tuple[np.ndarray, np.ndarray]:
    task_type = str(pair["task_type"])
    prompt = str(pair["prompt"])
    features_a = np.asarray(
        feature_vector(task_type, prompt, str(pair["candidate_a"])), dtype=float
    )
    features_b = np.asarray(
        feature_vector(task_type, prompt, str(pair["candidate_b"])), dtype=float
    )
    if pair["chosen"] == "a":
        return features_a, features_b
    if pair["chosen"] == "b":
        return features_b, features_a
    raise ValueError(f"unknown chosen value: {pair['chosen']}")


def bt_loss_and_grad(
    weights: np.ndarray,
    features_chosen: np.ndarray,
    features_rejected: np.ndarray,
    l2: float,
) -> tuple[float, np.ndarray]:
    diff = features_chosen - features_rejected
    margin = float(weights @ diff)
    loss = float(np.logaddexp(0.0, -margin)) + l2 * float(weights[1:] @ weights[1:])
    grad = -sigmoid(-margin) * diff
    grad[1:] += 2.0 * l2 * weights[1:]
    return loss, grad


def train_reward(
    pairs: list[dict[str, object]],
    epochs: int,
    learning_rate: float,
    l2: float,
) -> tuple[np.ndarray, dict[str, object]]:
    """Fit the BT model with deterministic full-batch gradient descent.

    No random seed is used: the weights start at zero and every epoch sees the
    same full training set.
    """
    train_pairs = [pair for pair in pairs if pair["split"] == "train"]
    if not train_pairs:
        raise ValueError("no training pairs")
    weights = np.zeros(len(FEATURE_NAMES), dtype=float)
    losses: list[float] = []
    for _ in range(epochs):
        total_loss = 0.0
        total_grad = np.zeros_like(weights)
        for pair in train_pairs:
            features_chosen, features_rejected = pair_features(pair)
            loss, grad = bt_loss_and_grad(weights, features_chosen, features_rejected, l2)
            total_loss += loss
            total_grad += grad
        weights -= learning_rate * total_grad / len(train_pairs)
        losses.append(total_loss / len(train_pairs))
    metrics = {
        "train": evaluate(weights, pairs, "train"),
        "val": evaluate(weights, pairs, "val"),
        "test": evaluate(weights, pairs, "test"),
        "loss_first": losses[0],
        "loss_last": losses[-1],
        "epochs": epochs,
        "learning_rate": learning_rate,
        "l2": l2,
    }
    return weights, metrics


def evaluate(weights: np.ndarray, pairs: list[dict[str, object]], split: str) -> dict[str, object]:
    subset = [pair for pair in pairs if pair["split"] == split]
    if not subset:
        return {"n": 0, "accuracy": None, "mean_margin": None}
    correct = 0
    margins: list[float] = []
    for pair in subset:
        features_chosen, features_rejected = pair_features(pair)
        margin = float(weights @ (features_chosen - features_rejected))
        margins.append(margin)
        if margin >= 0:
            correct += 1
    return {
        "n": len(subset),
        "accuracy": correct / len(subset),
        "mean_margin": sum(margins) / len(margins),
    }


def score(weights: np.ndarray, features: list[float]) -> float:
    return float(weights @ np.asarray(features, dtype=float))


def save_model(
    path: Path,
    weights: np.ndarray,
    metrics: dict[str, object],
    config: dict[str, object],
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "feature_names": list(FEATURE_NAMES),
        "weights": [float(value) for value in weights],
        "metrics": metrics,
        "config": config,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_model(path: Path) -> tuple[np.ndarray, dict[str, object]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    weights = np.asarray(payload["weights"], dtype=float)
    return weights, payload


def format_weights(weights: np.ndarray) -> str:
    lines = ["feature        weight", "-------------  --------"]
    for name, value in zip(FEATURE_NAMES, weights):
        lines.append(f"{name:<13}  {float(value):>8.4f}")
    return "\n".join(lines)


def format_metrics(metrics: dict[str, object]) -> str:
    lines = ["split     n    accuracy   mean_margin", "--------  ---  ---------  -----------"]
    for split in ("train", "val", "test"):
        row = metrics[split]
        assert isinstance(row, dict)
        accuracy = row["accuracy"]
        margin = row["mean_margin"]
        accuracy_text = "n/a" if accuracy is None else f"{float(accuracy):.4f}"
        margin_text = "n/a" if margin is None else f"{float(margin):.4f}"
        lines.append(f"{split:<8}  {int(row['n']):>3}  {accuracy_text:>9}  {margin_text:>11}")
    return "\n".join(lines)
