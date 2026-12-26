from __future__ import annotations

import math

import pytest

from information import cross_entropy, entropy, kl_divergence


def test_entropy_values() -> None:
    assert entropy([0.5, 0.5]) == pytest.approx(1.0)
    assert entropy([0.8, 0.2]) == pytest.approx(0.721928, abs=1e-6)
    assert entropy([1.0, 0.0]) == pytest.approx(0.0)
    assert entropy([0.8, 0.2], base=math.e) == pytest.approx(0.500402, abs=1e-6)


def test_cross_entropy_and_kl() -> None:
    assert cross_entropy([0.8, 0.2], [0.5, 0.5]) == pytest.approx(1.0)
    assert kl_divergence([0.8, 0.2], [0.5, 0.5]) == pytest.approx(0.278072, abs=1e-6)
    assert kl_divergence([0.8, 0.2], [0.8, 0.2]) == pytest.approx(0.0, abs=1e-12)


def test_kl_is_asymmetric() -> None:
    forward = kl_divergence([0.8, 0.2], [0.5, 0.5])
    backward = kl_divergence([0.5, 0.5], [0.8, 0.2])
    assert forward != pytest.approx(backward)


def test_invalid_distributions() -> None:
    with pytest.raises(ValueError):
        entropy([0.8, 0.3])
    with pytest.raises(ValueError):
        entropy([-0.1, 1.1])
    with pytest.raises(ValueError):
        cross_entropy([0.8, 0.2], [0.0, 1.0])
