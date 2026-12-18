"""显存账本公式测试。"""

from __future__ import annotations

from vram import (
    DTYPE_BYTES,
    estimate_activation_bytes,
    estimate_training_bytes,
    format_bytes,
)


def test_dtype_bytes() -> None:
    assert DTYPE_BYTES["fp32"] == 4
    assert DTYPE_BYTES["fp16"] == 2
    assert DTYPE_BYTES["bf16"] == 2


def test_activation_bytes_scales_with_batch() -> None:
    small = estimate_activation_bytes(8, 1024, 3)
    large = estimate_activation_bytes(512, 1024, 3)
    assert large == small * 64


def test_amp_halves_activation_not_model_state() -> None:
    full = estimate_training_bytes(1_000_000, 128, 1024, 3, activation_dtype="fp32")
    amp = estimate_training_bytes(1_000_000, 128, 1024, 3, activation_dtype="fp16")
    assert amp["params"] == full["params"]
    assert amp["grads"] == full["grads"]
    assert amp["optimizer"] == full["optimizer"]
    assert amp["activations"] == full["activations"] // 2


def test_adam_has_two_state_tensors() -> None:
    sgd = estimate_training_bytes(1_000_000, 8, 1024, 3, optimizer="sgd")
    adam = estimate_training_bytes(1_000_000, 8, 1024, 3, optimizer="adam")
    assert sgd["optimizer"] == 0
    assert adam["optimizer"] == adam["params"] * 2


def test_total_is_sum_plus_overhead() -> None:
    ledger = estimate_training_bytes(2_166_785, 128, 1024, 3)
    subtotal = sum(ledger[key] for key in ("params", "grads", "optimizer", "activations"))
    assert ledger["total"] == subtotal + ledger["overhead"]


def test_format_bytes() -> None:
    assert format_bytes(1024) == "1.0 KB"
    assert format_bytes(1024**2) == "1.0 MB"
    assert format_bytes(1024**3) == "1.0 GB"
