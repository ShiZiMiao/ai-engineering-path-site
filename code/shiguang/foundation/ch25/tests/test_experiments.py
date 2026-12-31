from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from experiments import (
    ABConfig,
    assign_groups,
    decide,
    peeking_simulation,
    power_simulation,
    simulate_ab,
    summarize_ab,
)


def test_config_validation() -> None:
    with pytest.raises(ValueError):
        ABConfig(n_per_arm=0)
    with pytest.raises(ValueError):
        ABConfig(p_control=1.2)
    with pytest.raises(ValueError):
        ABConfig(seed=-1)


def test_assign_groups_exact_sizes() -> None:
    config = ABConfig(n_per_arm=50)
    labels = assign_groups(config, np.random.default_rng(42))
    assert labels.size == 100
    assert int((labels == 0).sum()) == 50
    assert int((labels == 1).sum()) == 50


def test_simulate_ab_shape_and_reproducibility() -> None:
    config = ABConfig(n_per_arm=200, seed=7)
    first = simulate_ab(config)
    second = simulate_ab(config)
    assert len(first) == 400
    assert first["group"].value_counts().to_dict() == {"control": 200, "treatment": 200}
    assert first["listing_id"].is_unique
    assert not first.isna().any().any()
    pd.testing.assert_frame_equal(first, second)
    other = simulate_ab(ABConfig(n_per_arm=200, seed=8))
    assert not first.equals(other)


def test_summarize_ab_fixed_table() -> None:
    control = [0] * 90 + [1] * 10
    treatment = [0] * 87 + [1] * 13
    data = pd.DataFrame(
        {
            "group": ["control"] * 100 + ["treatment"] * 100,
            "converted": control + treatment,
        }
    )
    summary = summarize_ab(data)
    assert summary["p_control"] == pytest.approx(0.10)
    assert summary["p_treatment"] == pytest.approx(0.13)
    assert summary["diff"] == pytest.approx(0.03)
    assert summary["relative_lift"] == pytest.approx(0.30)
    assert summary["ci_low"] < summary["diff"] < summary["ci_high"]
    assert 0.0 <= summary["p_value"] <= 1.0


def test_decide() -> None:
    assert "not_significant" in decide({"p_value": 0.20, "ci_low": 0.001})
    assert "ship_pending_guardrail" in decide({"p_value": 0.01, "ci_low": 0.02})
    assert "ship" in decide({"p_value": 0.01, "ci_low": 0.02}, guardrail_ok=True)
    assert "guardrail_regression" in decide({"p_value": 0.01, "ci_low": 0.02}, guardrail_ok=False)
    assert "below_threshold" in decide({"p_value": 0.01, "ci_low": 0.001})


def test_peeking_and_power_small() -> None:
    peeking = peeking_simulation(n_per_arm=500, look_every=100, trials=20, seed=42)
    assert 0.0 <= peeking["false_positive_rate"] <= 1.0
    power = power_simulation(n_per_arm=500, trials=20, seed=42)
    assert 0.0 <= power["power"] <= 1.0


def test_invalid_dataframe() -> None:
    with pytest.raises(ValueError):
        summarize_ab(pd.DataFrame({"group": ["control"], "converted": [2]}))
    with pytest.raises(ValueError):
        summarize_ab(pd.DataFrame({"group": ["other"], "converted": [1]}))
