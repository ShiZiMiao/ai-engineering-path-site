from __future__ import annotations

import math

from train import TrainConfig, train_classifier


def test_one_epoch_smoke() -> None:
    config = TrainConfig(epochs=1, batch_size=64, seed=727)
    result = train_classifier(config, use_test=False)

    assert result["parameters"] == 106755
    assert result["data"]["tickets"] == 720
    assert result["data"]["train"] == 432
    assert result["val"]["count"] == 144
    assert len(result["history"]) == 1
    assert math.isfinite(float(result["val"]["loss"]))
    assert result["test"] is None
