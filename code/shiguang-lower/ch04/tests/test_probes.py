"""三个探针的返回值与读数测试（CPU，小配置）。"""

from __future__ import annotations

import math

from data import inject_label_nan, inject_nan, make_debug_data
from probes import (
    activation_grad_report,
    data_health,
    initial_loss_report,
    lr_probe,
    overfit_one_batch,
)
from train import TrainConfig


def tiny_config() -> TrainConfig:
    """小配置；测试不追求收敛，只看读数结构。"""
    return TrainConfig(
        seed=5,
        data_seed=5,
        split_seed=7,
        n_samples=64,
        in_dim=8,
        hidden=8,
        depth=2,
        batch_size=16,
        epochs=2,
        lr=0.5,
    )


def test_initial_loss_report_fields() -> None:
    report = initial_loss_report(tiny_config(), "none")
    assert math.isfinite(float(report["initial_loss"]))
    assert 0.0 <= float(report["baseline"]) <= 1.0
    assert "x_std_mean" in report["health"]
    assert int(report["health"]["nan_count"]) == 0


def test_data_health_counts_labels_and_constant_columns() -> None:
    x, y = make_debug_data(32, 8, seed=3)
    x[:, 1] = 1.0
    x = inject_nan(x, n_rows=1)
    y = inject_label_nan(y, n_rows=1)
    health = data_health(x, y)
    assert health["label_nan_count"] == 1.0
    assert health["constant_columns"] >= 1
    assert health["row_count_match"] is True


def test_overfit_one_batch_returns_readings() -> None:
    report = overfit_one_batch(tiny_config(), "none", steps=3, batch_size=8)
    assert "final_loss" in report
    assert "param_delta_min" in report
    assert len(report["losses"]) <= 3


def test_overfit_healthy_passes_and_misalign_fails() -> None:
    config = TrainConfig(seed=404)
    healthy = overfit_one_batch(config, "none", steps=200, batch_size=16)
    bad = overfit_one_batch(config, "misalign", steps=200, batch_size=16)
    assert healthy["passed"] is True
    assert bad["passed"] is False


def test_lr_probe_returns_one_row_per_lr() -> None:
    rows = lr_probe(tiny_config(), (0.01, 0.1), steps=2, samples=32)
    assert len(rows) == 2
    assert [row["lr"] for row in rows] == [0.01, 0.1]
    assert all("param_delta_max" in row for row in rows)


def test_activation_grad_report_fields() -> None:
    report = activation_grad_report(tiny_config(), "none")
    assert report["batch_label_mean"] == 0.5
    assert 0.0 <= float(report["activation"]["mean"]) <= 1.0
    assert float(report["activation"]["std"]) >= 0.0
    assert "grad_norms" in report
