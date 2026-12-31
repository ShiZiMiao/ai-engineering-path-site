"""Attribute extraction, linear probing, and the confound ablation."""

from __future__ import annotations

from typing import Any

import torch
from torch import nn

from clip import (
    CLIPModel,
    encode_images,
    predict_attributes,
    zero_shot_report,
    zero_shot_scores,
)
from metrics import accuracy, confusion


def _split(rows: list[dict[str, Any]], name: str) -> list[dict[str, Any]]:
    return [row for row in rows if row["split"] == name]


def _labels(config: dict[str, Any]) -> dict[str, list[str]]:
    return {
        "category": config["categories"],
        "color": config["colors"],
        "condition": config["conditions"],
    }


def _encode(model: CLIPModel, rows: list[dict[str, Any]], config: dict[str, Any]) -> torch.Tensor:
    return encode_images(model, rows, int(config["image_size"]))


def _fit_heads(
    train_x: torch.Tensor,
    train_rows: list[dict[str, Any]],
    labels: dict[str, list[str]],
    steps: int,
) -> dict[str, nn.Linear]:
    heads: dict[str, nn.Linear] = {}
    for key, values in labels.items():
        head = nn.Linear(train_x.shape[1], len(values))
        optimizer = torch.optim.Adam(head.parameters(), lr=0.01)
        index = {value: i for i, value in enumerate(values)}
        target = torch.tensor([index[row[key]] for row in train_rows], dtype=torch.long)
        for _ in range(steps):
            logits = head(train_x)
            loss = nn.functional.cross_entropy(logits, target)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        heads[key] = head
    return heads


def _evaluate_heads(
    heads: dict[str, nn.Linear],
    labels: dict[str, list[str]],
    feature_rows: list[dict[str, Any]],
    features: torch.Tensor,
) -> dict[str, Any]:
    pred: dict[str, list[str]] = {}
    with torch.no_grad():
        for key, head in heads.items():
            ids = head(features).argmax(dim=1).tolist()
            pred[key] = [labels[key][i] for i in ids]
    result = {
        f"{key}_accuracy": accuracy(pred[key], [r[key] for r in feature_rows]) for key in labels
    }
    true_joint = [f"{r['category']}|{r['color']}|{r['condition']}" for r in feature_rows]
    pred_joint = [
        f"{c}|{col}|{cond}"
        for c, col, cond in zip(pred["category"], pred["color"], pred["condition"])
    ]
    result["joint_accuracy"] = accuracy(pred_joint, true_joint)
    return result


def linear_probe(
    model: CLIPModel,
    rows: list[dict[str, Any]],
    config: dict[str, Any],
    seed: int = 1903,
    steps: int = 300,
    train_sizes: tuple[int, ...] = (60, 120, 240, 360),
) -> dict[str, Any]:
    """Freeze the image encoder; train heads at several label counts."""
    torch.manual_seed(seed)
    train_rows = _split(rows, "train")
    val_rows = _split(rows, "val")
    test_rows = _split(rows, "test")
    with torch.no_grad():
        train_x = _encode(model, train_rows, config)
        val_x = _encode(model, val_rows, config)
        test_x = _encode(model, test_rows, config)
    labels = _labels(config)
    order = torch.randperm(len(train_rows), generator=torch.Generator().manual_seed(seed))
    result: dict[str, Any] = {"by_size": {}}
    for size in train_sizes:
        take = min(int(size), len(train_rows))
        index = order[:take]
        subset_rows = [train_rows[i] for i in index.tolist()]
        heads = _fit_heads(train_x[index], subset_rows, labels, steps)
        result["by_size"][str(take)] = {
            "val": _evaluate_heads(heads, labels, val_rows, val_x),
            "test": _evaluate_heads(heads, labels, test_rows, test_x),
        }
    full_key = str(min(max(train_sizes), len(train_rows)))
    full = result["by_size"].get(full_key, list(result["by_size"].values())[-1])
    result["val"] = full["val"]
    result["test"] = full["test"]
    return result


def attribute_report(
    model: CLIPModel, rows: list[dict[str, Any]], vocab: list[str], config: dict[str, Any]
) -> dict[str, Any]:
    """Zero-shot per-dimension table and confusion matrices on test rows."""
    test_rows = _split(rows, "test")
    report = zero_shot_report(model, test_rows, vocab, config)
    best = report["templates"][0]
    labels = _labels(config)
    true = {key: [row[key] for row in test_rows] for key in labels}
    pred_joint = best["joint_predictions"]
    scores, candidates = zero_shot_scores(model, test_rows, vocab, config, 0)
    pred = predict_attributes(scores, candidates, config)
    matrices = {}
    for key, values in labels.items():
        matrices[key] = confusion(pred[key], true[key], values).tolist()
    joint_labels = [
        f"{category}|{color}|{condition}"
        for category in config["categories"]
        for color in config["colors"]
        for condition in config["conditions"]
    ]
    true_joint = [f"{r['category']}|{r['color']}|{r['condition']}" for r in test_rows]
    joint_matrix = confusion(pred_joint, true_joint, joint_labels).tolist()
    return {
        "template": best["template"],
        "category_accuracy": best["category_accuracy"],
        "color_accuracy": best["color_accuracy"],
        "condition_accuracy": best["condition_accuracy"],
        "joint_accuracy": best["joint_accuracy"],
        "confusion": matrices,
        "joint_labels": joint_labels,
        "joint_confusion": joint_matrix,
        "joint_predictions": pred_joint,
        "true_combos": true_joint,
    }


def confound_report(
    balanced: CLIPModel,
    confound: CLIPModel,
    rows: list[dict[str, Any]],
    vocab: list[str],
    config: dict[str, Any],
) -> dict[str, Any]:
    """Compare balanced vs confound training on red non-keyboard test images."""
    subset = [
        row
        for row in rows
        if row["split"] == "test" and row["color"] == "红色" and row["category"] != "键盘"
    ]
    if not subset:
        return {"images": 0, "note": "no red non-keyboard test image"}
    balanced_report = zero_shot_report(balanced, subset, vocab, config)["templates"][0]
    confound_report_ = zero_shot_report(confound, subset, vocab, config)["templates"][0]
    return {
        "images": len(subset),
        "balanced": {
            k: balanced_report[k]
            for k in ("category_accuracy", "color_accuracy", "condition_accuracy", "joint_accuracy")
        },
        "confound": {
            k: confound_report_[k]
            for k in ("category_accuracy", "color_accuracy", "condition_accuracy", "joint_accuracy")
        },
        "note": "single ablation; not a significance test",
    }
