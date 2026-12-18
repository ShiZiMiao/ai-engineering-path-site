"""消融聚合与 CSV 输出测试。"""

from __future__ import annotations

from ablation import format_summary, run_ablation
from train import TrainConfig


def test_ablation_summary_has_all_configs() -> None:
    base = TrainConfig(
        seed=0,
        n_samples=64,
        in_dim=8,
        hidden=8,
        depth=1,
        batch_size=16,
        epochs=2,
        lr=0.01,
    )
    rows, summary = run_ablation(seeds=(0,), base=base)
    assert len(summary) == 8
    assert len(rows) == 8
    assert all(float(item["train_std"]) == 0.0 for item in summary)
    assert "config" in format_summary(summary)
