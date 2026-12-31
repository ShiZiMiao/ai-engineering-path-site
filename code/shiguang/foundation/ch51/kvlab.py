"""KV cache lab: compute the same attention with and without a cache.

The model is a one-layer causal attention with random weights.  The point is
not quality but the accounting: without a cache every decode step re-projects
the whole prefix; with a cache each step projects one position and reads the
stored K/V.  The two paths must return the same vectors.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

D_MODEL = 32


def make_weights(seed: int, d_model: int = D_MODEL) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)
    scale = 1.0 / np.sqrt(d_model)
    return {
        "wq": rng.normal(0.0, scale, (d_model, d_model)),
        "wk": rng.normal(0.0, scale, (d_model, d_model)),
        "wv": rng.normal(0.0, scale, (d_model, d_model)),
        "wo": rng.normal(0.0, scale, (d_model, d_model)),
    }


def _softmax(x: np.ndarray) -> np.ndarray:
    z = x - np.max(x)
    e = np.exp(z)
    return e / np.sum(e)


def step_uncached(prefix: np.ndarray, w: dict[str, np.ndarray]) -> np.ndarray:
    """Re-project the whole prefix, then keep the last position's output."""
    q = prefix @ w["wq"]
    k = prefix @ w["wk"]
    v = prefix @ w["wv"]
    scores = (k @ q[-1]) / np.sqrt(prefix.shape[1])
    ctx = _softmax(scores) @ v
    return ctx @ w["wo"]


def step_cached(
    x_t: np.ndarray,
    k_cache: np.ndarray,
    v_cache: np.ndarray,
    w: dict[str, np.ndarray],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Project one position, append its K/V, then attend over the cache."""
    q = x_t @ w["wq"]
    k = x_t @ w["wk"]
    v = x_t @ w["wv"]
    k_new = np.vstack([k_cache, k])
    v_new = np.vstack([v_cache, v])
    scores = (k_new @ q) / np.sqrt(x_t.shape[0])
    ctx = _softmax(scores) @ v_new
    return ctx @ w["wo"], k_new, v_new


@dataclass
class KVRow:
    length: int
    uncached_positions: int  # max positions in one step (the last step); step t uses t+1
    cached_positions: int
    uncached_total: int
    cached_total: int
    uncached_ms: float
    cached_ms: float

    @property
    def ratio(self) -> float:
        return self.uncached_total / self.cached_total


def run(lengths: list[int], seed: int = 1503) -> tuple[list[KVRow], bool]:
    rng = np.random.default_rng(seed)
    weights = make_weights(seed)
    rows: list[KVRow] = []
    identical = True
    for length in lengths:
        if length <= 0:
            raise ValueError("length must be positive")
        x = rng.normal(size=(length, D_MODEL))

        start = time.perf_counter()
        uncached = [step_uncached(x[: t + 1], weights) for t in range(length)]
        uncached_ms = (time.perf_counter() - start) * 1000.0

        start = time.perf_counter()
        k_cache = np.zeros((0, D_MODEL))
        v_cache = np.zeros((0, D_MODEL))
        cached: list[np.ndarray] = []
        for t in range(length):
            out, k_cache, v_cache = step_cached(x[t], k_cache, v_cache, weights)
            cached.append(out)
        cached_ms = (time.perf_counter() - start) * 1000.0

        if not np.allclose(np.array(uncached), np.array(cached), atol=1e-6):
            identical = False
        rows.append(
            KVRow(
                length=length,
                uncached_positions=length,
                cached_positions=1,
                uncached_total=length * (length + 1) // 2,
                cached_total=length,
                uncached_ms=uncached_ms,
                cached_ms=cached_ms,
            )
        )
    return rows, identical


def kv_bytes(layers: int, d_model: int, seq: int, batch: int, bytes_per_value: int) -> int:
    """K and V for every layer: 2 * layers * d_model * seq * batch * bytes."""
    return 2 * layers * d_model * seq * batch * bytes_per_value
