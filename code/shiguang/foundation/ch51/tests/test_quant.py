from __future__ import annotations

import numpy as np

import quantlab


def test_more_bits_mean_less_error() -> None:
    rows = quantlab.run([8, 4], size=64, seed=1504)
    by_bits = {row.bits: row for row in rows}
    assert by_bits[8].rel_error < by_bits[4].rel_error
    assert by_bits[8].bytes_per_param == 1.0
    assert by_bits[4].bytes_per_param == 0.5


def test_cosine_is_a_similarity() -> None:
    rows = quantlab.run([8, 4], size=64, seed=1504)
    for row in rows:
        assert -1.0 <= row.cosine <= 1.0


def test_zero_matrix_is_safe() -> None:
    weight = np.zeros((4, 4))
    q, scale = quantlab.quantize_per_channel(weight, 4)
    restored = quantlab.dequantize(q, scale)
    assert np.allclose(restored, 0.0)
    assert np.isfinite(scale).all()


def test_size_gb_examples() -> None:
    assert quantlab.size_gb(7e9, 16) == 14.0
    assert quantlab.size_gb(7e9, 8) == 7.0
    assert quantlab.size_gb(7e9, 4) == 3.5
