from __future__ import annotations

import math

from train import TrainConfig, gradient_norms, train_classifier, train_tagger


def test_gradient_norms() -> None:
    rows = gradient_norms(lengths=(5, 10), seed=747)
    assert len(rows) == 4
    assert {row["kind"] for row in rows} == {"rnn", "lstm"}
    assert all(math.isfinite(float(row["grad_norm"])) for row in rows)


def test_classifier_smoke() -> None:
    result = train_classifier("rnn", TrainConfig(epochs=1, batch_size=64, seed=727))
    assert len(result["history"]) == 1
    assert result["parameters"] > 0
    assert 0.0 <= float(result["val"]["accuracy"]) <= 1.0


def test_tagger_smoke() -> None:
    result = train_tagger(TrainConfig(epochs=1, batch_size=64, seed=737))
    assert len(result["history"]) == 1
    assert result["parameters"] > 0
    assert 0.0 <= float(result["val"]["span_micro"]["f1"]) <= 1.0
