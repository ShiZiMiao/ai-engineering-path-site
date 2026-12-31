"""训练/验证的软件测试：读数有限、混淆矩阵形状、smoke 配置可跑。"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
from data import make_loaders
from model import SmallCNN
from train import TrainConfig, evaluate, format_result, run_training


def test_evaluate_returns_finite_metrics() -> None:
    _, val_loader, _ = make_loaders(
        batch_size=2,
        n_per_class=6,
        train_per_class=4,
        val_per_class=1,
        test_per_class=1,
        seed=1,
        data_seed=1,
        split_seed=2,
    )
    model = SmallCNN()
    metrics = evaluate(model, val_loader, nn.CrossEntropyLoss(), device=torch.device("cpu"))
    assert math.isfinite(float(metrics["loss"]))
    assert 0.0 <= float(metrics["accuracy"]) <= 1.0
    assert len(metrics["per_class"]) == 3
    confusion = metrics["confusion"]
    assert isinstance(confusion, list)
    assert sum(sum(row) for row in confusion) == len(val_loader.dataset)


def test_run_training_tiny_config() -> None:
    config = TrainConfig(
        seed=0,
        data_seed=0,
        split_seed=1,
        n_per_class=6,
        train_per_class=4,
        val_per_class=1,
        test_per_class=1,
        model="cnn",
        augment="basic",
        batch_size=2,
        epochs=1,
        lr=1e-3,
    )
    result = run_training(config, evaluate_test=True)
    assert result["params"] == 6_243
    assert math.isfinite(float(result["val_loss"]))
    assert 0.0 <= float(result["val_acc"]) <= 1.0
    assert 0.0 <= float(result["test_acc"]) <= 1.0
    assert "model=cnn" in format_result(result)
