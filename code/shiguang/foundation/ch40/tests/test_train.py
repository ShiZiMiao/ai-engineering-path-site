"""训练循环、故障注入与读数测试（CPU，小配置）。"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
from model import DebugMLP, zero_init
from train import TrainConfig, run_training


def tiny_config() -> TrainConfig:
    """小到秒级的配置；测试只验证管线与故障语义。"""
    return TrainConfig(
        seed=3,
        data_seed=3,
        split_seed=7,
        n_samples=64,
        in_dim=8,
        hidden=8,
        depth=2,
        batch_size=16,
        epochs=2,
        lr=0.5,
    )


def test_baseline_runs_and_updates_params() -> None:
    result = run_training(tiny_config(), "none")
    assert len(result["history"]) == 2
    assert math.isfinite(float(result["initial_loss"]))
    assert math.isfinite(float(result["final_train_loss"]))
    assert bool(result["params_changed"])


def test_nan_bug_stops_on_nonfinite_loss() -> None:
    result = run_training(tiny_config(), "nan")
    assert result["status"] == "nan"
    assert not math.isfinite(float(result["final_train_loss"]))


def test_zero_init_has_zero_first_step_gradient() -> None:
    torch.manual_seed(3)
    model = DebugMLP(in_dim=8, hidden=8, depth=2)
    zero_init(model)
    x = torch.randn(4, 8)
    y = torch.tensor([[0.0], [1.0], [0.0], [1.0]])
    loss = nn.BCEWithLogitsLoss()(model(x), y)
    loss.backward()
    assert model.net[0].weight.grad is not None
    assert float(model.net[0].weight.grad.abs().max()) == 0.0


def test_partial_optimizer_leaves_first_layer_untouched() -> None:
    result = run_training(tiny_config(), "partial-optimizer")
    deltas = result["param_deltas"]
    assert float(deltas["net.0.weight"]) == 0.0
    assert float(deltas["net.4.weight"]) > 0.0
