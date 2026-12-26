"""config 快照、同 seed 复跑与 smoke test 的测试（CPU，小配置）。"""

from __future__ import annotations

from repro import compare_runs, config_snapshot, run_twice, smoke
from train import TrainConfig


def tiny_config() -> TrainConfig:
    """小配置；复跑只验证管线，不追求收敛。"""
    return TrainConfig(
        seed=9,
        data_seed=9,
        split_seed=7,
        n_samples=64,
        in_dim=8,
        hidden=8,
        depth=2,
        batch_size=16,
        epochs=2,
        lr=0.5,
    )


def test_config_snapshot_has_environment_and_config() -> None:
    snapshot = config_snapshot(tiny_config(), command="pytest")
    assert snapshot["command"] == "pytest"
    assert "environment" in snapshot
    assert "config" in snapshot
    assert snapshot["config"]["seed"] == 9


def test_same_seed_runs_are_close() -> None:
    first, second = run_twice(tiny_config(), epochs=2)
    comparison = compare_runs(first, second, tol=1e-4)
    assert comparison["passed"] is True


def test_smoke_passes() -> None:
    report = smoke(tiny_config())
    assert report["passed"] is True
