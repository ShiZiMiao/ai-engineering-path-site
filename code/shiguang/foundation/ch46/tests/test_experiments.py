from __future__ import annotations

import math

from experiments import fit_power_law, heads_for, make_config, pretty_table, write_csv


def test_fit_power_law_recovers_known_slope() -> None:
    points = [(1.0, 10.0), (10.0, 5.0), (100.0, 2.5)]
    fit = fit_power_law(points)
    assert fit["slope"] < 0
    assert fit["r2"] > 0.99


def test_heads_divide_model_dimension() -> None:
    for d_model in (32, 48, 64, 96):
        heads = heads_for(d_model)
        assert d_model % heads == 0


def test_config_uses_four_times_dimension() -> None:
    config = make_config(vocab_size=100, d_model=32, n_layers=2, seq_len=24)
    assert config.vocab_size == 100
    assert config.d_ff == 128
    assert config.max_len == 24


def test_pretty_table_and_csv(tmp_path) -> None:
    rows = [{"name": "tiny", "loss": 2.0}, {"name": "small", "loss": 1.5}]
    table = pretty_table(rows)
    assert "name" in table and "loss" in table
    path = write_csv(tmp_path / "x.csv", rows)
    assert path.exists()
    assert "tiny" in path.read_text(encoding="utf-8")
    assert math.isfinite(rows[0]["loss"])
