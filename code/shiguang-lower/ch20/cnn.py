"""Multi-head CNN for P3 attributes: category, color, condition."""

from __future__ import annotations

import json
import random
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from config import CATEGORIES, CNN_CONFIG, COLORS, CONDITIONS, IMAGE_SIZE, SEEDS
from data import load_gold, load_image, load_images, load_items
from metrics import (
    accuracy,
    confusion,
    item_consistency,
    joint_exact,
    per_class_recall,
    wilson_interval,
)

DIMS = ("category", "color", "condition")


class MultiHeadCNN(nn.Module):
    """Three convolution blocks + global average pooling + three heads."""

    def __init__(self) -> None:
        super().__init__()
        self.trunk = nn.Sequential(
            nn.Conv2d(3, 16, kernel_size=3, padding=1),
            nn.BatchNorm2d(16),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
        )
        self.head_category = nn.Linear(64, len(CATEGORIES))
        self.head_color = nn.Linear(64, len(COLORS))
        self.head_condition = nn.Linear(64, len(CONDITIONS))

    def forward(self, images: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
        features = self.trunk(images)
        return (
            self.head_category(features),
            self.head_color(features),
            self.head_condition(features),
        )


def _index(values: list[str]) -> dict[str, int]:
    return {value: index for index, value in enumerate(values)}


LABELS = {
    "category": CATEGORIES,
    "color": COLORS,
    "condition": CONDITIONS,
}


def load_split(data_dir: Path, split: str, gold_path: Path | None = None) -> dict[str, Any]:
    """Load image paths and labels for one split.

    Labels come from ``annotation.csv`` gold when ``gold_path`` is given;
    otherwise they fall back to the generator truth in ``items.csv``.
    """
    images = [row for row in load_images(data_dir) if row["split"] == split]
    items = {row["item_id"]: row for row in load_items(data_dir)}
    gold = load_gold(gold_path) if gold_path is not None else {}
    rows: list[dict[str, str]] = []
    paths: list[str] = []
    labels = {dim: [] for dim in DIMS}
    for image in images:
        item = items[image["item_id"]]
        label_source = gold.get(image["image_id"], item)
        row = {
            "image_id": image["image_id"],
            "item_id": image["item_id"],
            "split": split,
            **{dim: label_source[dim] for dim in DIMS},
            "text": label_source.get("text", ""),
        }
        rows.append(row)
        paths.append(image["path"])
        for dim in DIMS:
            labels[dim].append(_index(LABELS[dim])[label_source[dim]])
    return {"rows": rows, "paths": paths, "labels": labels}


def _tensor(paths: list[str]) -> torch.Tensor:
    images = np.stack([load_image(path, IMAGE_SIZE) for path in paths])
    images = images.astype(np.float32) / 255.0
    return torch.from_numpy(images).permute(0, 3, 1, 2)


def _augment(batch: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Brightness/contrast + pad-and-crop; no horizontal flip (text would reverse)."""
    out = []
    for image in batch:
        padded = np.pad(image, ((4, 4), (4, 4), (0, 0)), mode="edge")
        y = int(rng.integers(0, 9))
        x = int(rng.integers(0, 9))
        crop = padded[y : y + IMAGE_SIZE, x : x + IMAGE_SIZE]
        brightness = rng.uniform(0.9, 1.1)
        contrast = rng.uniform(0.9, 1.1)
        aug = np.clip((crop.astype(np.float32) - 128.0) * contrast + 128.0, 0, 255)
        aug = np.clip(aug * brightness, 0, 255)
        out.append(aug.astype(np.uint8))
    return np.stack(out)


def _batches(n: int, batch_size: int, rng: np.random.Generator) -> list[np.ndarray]:
    order = rng.permutation(n)
    return [order[start : start + batch_size] for start in range(0, n, batch_size)]


def _predict(model: nn.Module, paths: list[str], batch_size: int = 64) -> list[dict[str, str]]:
    model.eval()
    rows: list[dict[str, str]] = []
    with torch.no_grad():
        for start in range(0, len(paths), batch_size):
            tensor = _tensor(paths[start : start + batch_size])
            logits = model(tensor)
            probs = [torch.softmax(logit, dim=1) for logit in logits]
            for i in range(tensor.shape[0]):
                row = {}
                for dim, prob in zip(DIMS, probs):
                    index = int(torch.argmax(prob[i]).item())
                    row[dim] = LABELS[dim][index]
                    row[f"conf_{dim}"] = float(prob[i][index].item())
                row["confidence"] = min(row[f"conf_{dim}"] for dim in DIMS)
                rows.append(row)
    return rows


def train_one(
    data_dir: Path,
    seed: int,
    epochs: int = CNN_CONFIG["epochs"],
    subset_items: list[str] | None = None,
    lr: float = CNN_CONFIG["lr"],
    batch_size: int = CNN_CONFIG["batch_size"],
    gold_path: Path | None = None,
    evaluate_test: bool = False,
    smoke: bool = False,
) -> dict[str, Any]:
    """Train one model; select the epoch by val joint; evaluate test only on request."""
    started = time.perf_counter()
    torch.manual_seed(seed)
    random.seed(seed)
    rng = np.random.default_rng(seed)
    train = load_split(data_dir, "train", gold_path)
    val = load_split(data_dir, "val", gold_path)
    if subset_items is not None:
        keep = set(subset_items)
        indices = [i for i, row in enumerate(train["rows"]) if row["item_id"] in keep]
        train = {
            "rows": [train["rows"][i] for i in indices],
            "paths": [train["paths"][i] for i in indices],
            "labels": {dim: [train["labels"][dim][i] for i in indices] for dim in DIMS},
        }
    model = MultiHeadCNN()
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=lr, weight_decay=CNN_CONFIG["weight_decay"]
    )
    train_images = _tensor(train["paths"])
    y_train = {dim: torch.tensor(train["labels"][dim], dtype=torch.long) for dim in DIMS}
    best_state = None
    best_val = -1.0
    history: list[dict[str, float]] = []
    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        batches = _batches(len(train["paths"]), batch_size, rng)
        for batch_indices in batches:
            idx = torch.as_tensor(batch_indices, dtype=torch.long)
            batch = (train_images[idx].permute(0, 2, 3, 1).numpy() * 255.0).astype(np.uint8)
            augmented = _augment(batch, rng)
            tensor = torch.from_numpy(augmented).permute(0, 3, 1, 2).float() / 255.0
            optimizer.zero_grad()
            logits = model(tensor)
            targets = [y_train[dim][idx] for dim in DIMS]
            loss = sum(F.cross_entropy(logit, target) for logit, target in zip(logits, targets))
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item())
        val_pred = _predict(model, val["paths"])
        val_joint = joint_exact(val["rows"], val_pred, DIMS)
        history.append(
            {
                "epoch": float(epoch),
                "train_loss": total_loss / max(1, len(batches)),
                "val_joint": val_joint,
            }
        )
        if val_joint > best_val:
            best_val = val_joint
            best_state = {key: value.detach().clone() for key, value in model.state_dict().items()}
    if best_state is not None:
        model.load_state_dict(best_state)
    val_pred = _predict(model, val["paths"])
    val_joint = joint_exact(val["rows"], val_pred, DIMS)
    val_hits = sum(
        1 for row, pred in zip(val["rows"], val_pred) if all(pred[dim] == row[dim] for dim in DIMS)
    )
    val_low, val_high = wilson_interval(val_hits, len(val["rows"]))
    metrics = {
        "seed": seed,
        "epochs": epochs,
        "train_items": len({row["item_id"] for row in train["rows"]}),
        "train_images": len(train["rows"]),
        "best_val_joint": best_val,
        "val_joint": val_joint,
        "val_joint_ci": [val_low, val_high],
        "val_n": len(val["rows"]),
        "train_seconds": time.perf_counter() - started,
        "history": history,
        "per_dim": {
            dim: accuracy([row[dim] for row in val["rows"]], [p[dim] for p in val_pred])
            for dim in DIMS
        },
        "per_class_recall": {
            dim: per_class_recall(
                [row[dim] for row in val["rows"]], [p[dim] for p in val_pred], LABELS[dim]
            )
            for dim in DIMS
        },
        "confusion": {
            dim: confusion(
                [row[dim] for row in val["rows"]], [p[dim] for p in val_pred], LABELS[dim]
            )
            for dim in DIMS
        },
        "item_consistency": item_consistency(val["rows"], val_pred),
        "predictions": val_pred,
    }
    if evaluate_test:
        test = load_split(data_dir, "test", gold_path)
        test_pred = _predict(model, test["paths"])
        test_joint = joint_exact(test["rows"], test_pred, DIMS)
        hits = sum(
            1
            for row, pred in zip(test["rows"], test_pred)
            if all(pred[dim] == row[dim] for dim in DIMS)
        )
        low, high = wilson_interval(hits, len(test["rows"]))
        metrics["test_joint"] = test_joint
        metrics["test_joint_ci"] = [low, high]
        metrics["test_n"] = len(test["rows"])
    else:
        metrics["test_joint"] = None
        metrics["test_joint_ci"] = None
        metrics["test_n"] = 0
    if smoke:
        metrics["smoke"] = True
    return {"model": model, "metrics": metrics}


def save_artifacts(model: nn.Module, artifacts_dir: Path, seed: int) -> None:
    artifacts_dir = Path(artifacts_dir)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "state_dict": model.state_dict(),
        "config": {
            "image_size": IMAGE_SIZE,
            "seed": seed,
            "encoder": "multi_head_cnn",
        },
        "labels": {"categories": CATEGORIES, "colors": COLORS, "conditions": CONDITIONS},
    }
    torch.save(payload, artifacts_dir / "model.pt")
    (artifacts_dir / "config.json").write_text(
        json.dumps(payload["config"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (artifacts_dir / "labels.json").write_text(
        json.dumps(payload["labels"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def load_artifacts(artifacts_dir: Path) -> tuple[nn.Module, dict[str, Any]]:
    artifacts_dir = Path(artifacts_dir)
    try:
        payload = torch.load(artifacts_dir / "model.pt", map_location="cpu", weights_only=False)
    except TypeError:
        payload = torch.load(artifacts_dir / "model.pt", map_location="cpu")
    model = MultiHeadCNN()
    model.load_state_dict(payload["state_dict"])
    model.eval()
    return model, payload


def predict_paths(artifacts_dir: Path, paths: list[str]) -> list[dict[str, str]]:
    model, _ = load_artifacts(artifacts_dir)
    return _predict(model, paths)


def predict_model(model: nn.Module, paths: list[str]) -> list[dict[str, str]]:
    """Predict with an already-loaded model; useful for timing loops."""
    return _predict(model, paths)


def balanced_subset(item_ids: list[str], item_map: dict[str, dict[str, str]], k: int) -> list[str]:
    """Pick roughly k items, round-robin across categories, deterministic."""
    by_category: dict[str, list[str]] = {}
    for item_id in sorted(item_ids):
        by_category.setdefault(item_map[item_id]["category"], []).append(item_id)
    selected: list[str] = []
    index = 0
    while len(selected) < min(k, len(item_ids)):
        for category in CATEGORIES:
            pool = by_category.get(category, [])
            if index < len(pool) and len(selected) < k:
                selected.append(pool[index])
        index += 1
        if index > max(len(pool) for pool in by_category.values()):
            break
    return sorted(selected)


def run_train(
    data_dir: Path,
    results_dir: Path,
    artifacts_dir: Path,
    seeds: list[int] | None = None,
    epochs: int = CNN_CONFIG["epochs"],
    subset_items: list[str] | None = None,
    gold_path: Path | None = None,
    smoke: bool = False,
) -> dict[str, Any]:
    seeds = seeds or [SEEDS["train"][0]]
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    runs = []
    first_model = None
    for seed in seeds:
        result = train_one(
            data_dir,
            seed=seed,
            epochs=epochs,
            subset_items=subset_items,
            gold_path=gold_path,
            evaluate_test=False,
            smoke=smoke,
        )
        runs.append(result["metrics"])
        if first_model is None:
            first_model = result["model"]
    if first_model is not None and not smoke:
        save_artifacts(first_model, artifacts_dir, seeds[0])
    payload = {
        "seeds": seeds,
        "epochs": epochs,
        "runs": [
            {
                key: value
                for key, value in run.items()
                if key not in {"predictions", "confusion", "history"}
            }
            for run in runs
        ],
    }
    (results_dir / "train.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return payload
