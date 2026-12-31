"""Attribute classifier used as a proxy metric for generated images."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from config import ARTIFACTS_DIR, BACKGROUNDS, CATEGORIES, COLORS, RESULTS_DIR, SEEDS
from data import load_split_arrays
from metrics import accuracy, confusion

DIMS = ("category", "color", "background")
VALUES = {"category": CATEGORIES, "color": COLORS, "background": BACKGROUNDS}


class AttributeCNN(nn.Module):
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
        self.heads = nn.ModuleList([nn.Linear(64, len(VALUES[dimension])) for dimension in DIMS])

    def forward(self, images: torch.Tensor) -> list[torch.Tensor]:
        features = self.trunk(images)
        return [head(features) for head in self.heads]


def _tensor(images: np.ndarray) -> torch.Tensor:
    return torch.from_numpy(images).permute(0, 3, 1, 2).float()


def _labels(split_data: dict[str, Any]) -> list[torch.Tensor]:
    return [torch.tensor(split_data["labels"][dimension], dtype=torch.long) for dimension in DIMS]


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _predict(
    model: AttributeCNN, images: torch.Tensor, batch_size: int = 128
) -> list[tuple[int, ...]]:
    model.eval()
    rows: list[tuple[int, ...]] = []
    with torch.no_grad():
        for start in range(0, images.shape[0], batch_size):
            logits = model(images[start : start + batch_size])
            predictions = [torch.argmax(logit, dim=1).tolist() for logit in logits]
            rows.extend(
                tuple(int(values[i]) for values in predictions) for i in range(len(predictions[0]))
            )
    return rows


def _report(
    model: AttributeCNN, images: torch.Tensor, labels: list[torch.Tensor]
) -> dict[str, Any]:
    predictions = _predict(model, images)
    report: dict[str, Any] = {}
    for index, dimension in enumerate(DIMS):
        truth = labels[index].tolist()
        pred = [row[index] for row in predictions]
        report[dimension] = {
            "accuracy": accuracy(truth, pred),
            "confusion": confusion(truth, pred, len(VALUES[dimension])),
            "labels": VALUES[dimension],
        }
    report["joint_accuracy"] = sum(
        int(tuple(int(truth[i].item()) for truth in labels) == predictions[i])
        for i in range(len(predictions))
    ) / max(len(predictions), 1)
    return report


def train_classifier(
    data_dir: Path,
    seed: int = SEEDS["classifier"],
    epochs: int = 30,
    batch_size: int = 64,
    lr: float = 1e-3,
    out_dir: Path = ARTIFACTS_DIR,
    results_dir: Path = RESULTS_DIR,
) -> dict[str, Any]:
    """Train the proxy classifier on real synthetic train images, report real val."""
    started = time.perf_counter()
    torch.manual_seed(seed)
    np.random.seed(seed)
    out_dir = Path(out_dir)
    results_dir = Path(results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)
    train_data = load_split_arrays(data_dir, "train")
    val_data = load_split_arrays(data_dir, "val")
    train_images = _tensor(train_data["images"])
    train_labels = _labels(train_data)
    val_images = _tensor(val_data["images"])
    val_labels = _labels(val_data)
    model = AttributeCNN()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    generator = torch.Generator().manual_seed(seed)
    for _ in range(epochs):
        model.train()
        order = torch.randperm(train_images.shape[0], generator=generator)
        for start in range(0, train_images.shape[0], batch_size):
            indices = order[start : start + batch_size]
            logits = model(train_images[indices])
            loss = sum(
                F.cross_entropy(logit, label[indices]) for logit, label in zip(logits, train_labels)
            )
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    report = _report(model, val_images, val_labels)
    report["seed"] = seed
    report["epochs"] = epochs
    report["train_seconds"] = time.perf_counter() - started
    torch.save(
        {
            "model": model.state_dict(),
            "labels": {"categories": CATEGORIES, "colors": COLORS, "backgrounds": BACKGROUNDS},
        },
        out_dir / "classifier.pt",
    )
    _write_json(results_dir / "classifier.json", report)
    return report


def load_classifier(
    checkpoint_path: Path = ARTIFACTS_DIR / "classifier.pt", device: str | torch.device = "cpu"
) -> AttributeCNN:
    model = AttributeCNN()
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    model.load_state_dict(checkpoint["model"])
    model.to(torch.device(device))
    model.eval()
    return model


def classify_images(
    model: AttributeCNN, images: torch.Tensor, device: str | torch.device = "cpu"
) -> list[tuple[int, ...]]:
    return _predict(model.to(torch.device(device)), images)
