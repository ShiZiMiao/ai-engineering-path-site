"""训练循环、早停、裁剪与 eval 行为测试（CPU，小配置）。"""

from __future__ import annotations

import math

import torch
from model import RecipeMLP
from train import TrainConfig, run_training


def tiny_config() -> TrainConfig:
    """小到秒级的配置；测试只验证管线与语义。"""
    return TrainConfig(
        seed=3,
        data_seed=3,
        split_seed=7,
        n_samples=64,
        in_dim=8,
        hidden=8,
        depth=1,
        batch_size=16,
        epochs=3,
        lr=0.01,
    )


def test_baseline_runs_and_updates_params() -> None:
    result = run_training(tiny_config())
    assert len(result["history"]) == 3
    assert math.isfinite(float(result["final_train_loss"]))
    assert math.isfinite(float(result["final_val_loss"]))
    assert float(result["param_delta_max"]) > 0.0


def test_early_stopping_restores_best() -> None:
    config = TrainConfig(
        **{
            **tiny_config().to_dict(),
            "epochs": 20,
            "early_patience": 1,
        }
    )
    result = run_training(config)
    assert bool(result["restored"])
    assert int(result["best_epoch"]) <= int(result["stopped_epoch"])
    assert int(result["stopped_epoch"]) <= 20


def test_grad_clip_keeps_readings_finite() -> None:
    config = TrainConfig(
        **{
            **tiny_config().to_dict(),
            "epochs": 2,
            "grad_clip": 1.0,
        }
    )
    result = run_training(config)
    assert math.isfinite(float(result["last_grad_norm"]))
    assert result["status"] == "ok"


def test_dropout_eval_is_deterministic() -> None:
    torch.manual_seed(0)
    model = RecipeMLP(in_dim=8, hidden=16, depth=2, dropout=0.5)
    model.eval()
    x = torch.randn(8, 8)
    with torch.no_grad():
        first = model(x)
        second = model(x)
    assert torch.allclose(first, second)
