"""Per-channel symmetric weight quantization.

For a weight matrix W, each output column gets its own scale.  Storing W in
``bits`` bits per value shrinks the file; the cost is rounding error.  This is
a teaching implementation of weight-only quantization, not GPTQ/AWQ/GGUF.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class QuantRow:
    bits: int
    bytes_per_param: float
    rel_error: float
    cosine: float


def quantize_per_channel(weight: np.ndarray, bits: int) -> tuple[np.ndarray, np.ndarray]:
    if bits not in (8, 4):
        raise ValueError("only 8-bit and 4-bit are supported")
    qmax = 2 ** (bits - 1) - 1
    amax = np.max(np.abs(weight), axis=0, keepdims=True)
    scale = np.where(amax == 0.0, 1.0, amax / qmax)
    q = np.clip(np.round(weight / scale), -qmax, qmax)
    return q, scale


def dequantize(q: np.ndarray, scale: np.ndarray) -> np.ndarray:
    return q * scale


def relative_error(original: np.ndarray, restored: np.ndarray) -> float:
    denom = np.linalg.norm(original)
    if denom == 0.0:
        return 0.0
    return float(np.linalg.norm(original - restored) / denom)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine between two output vectors (not between weight matrices)."""
    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def build_matrix(size: int = 256, seed: int = 1504) -> np.ndarray:
    """Gaussian weights plus one column outlier, so per-channel scales matter."""
    rng = np.random.default_rng(seed)
    weight = rng.normal(0.0, 0.02, (size, size))
    weight[:, 0] *= 20.0
    return weight


def run(bits_list: list[int] | None = None, size: int = 256, seed: int = 1504) -> list[QuantRow]:
    bits_values = bits_list or [8, 4]
    weight = build_matrix(size=size, seed=seed)
    rng = np.random.default_rng(seed + 1)
    x = rng.normal(size=weight.shape[0])
    reference = weight @ x
    rows: list[QuantRow] = []
    for bits in bits_values:
        q, scale = quantize_per_channel(weight, bits)
        restored = dequantize(q, scale)
        rows.append(
            QuantRow(
                bits=bits,
                bytes_per_param=bits / 8.0,
                rel_error=relative_error(weight, restored),
                cosine=cosine(reference, restored @ x),
            )
        )
    return rows


def size_gb(params: float, bits: int) -> float:
    """Theoretical weight bytes (10^9 bytes per GB), before format overhead."""
    return params * bits / 8.0 / 1e9
