from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

import info_numeric as info
from main import (
    cmd_constraints,
    cmd_gradcheck,
    cmd_kl,
    cmd_matrices,
    cmd_softmax,
    cmd_spectrum,
    figures_output_dir,
)
from matrix_calc import (
    B_DEMO,
    MSE_B,
    MSE_W,
    MSE_X,
    MSE_Y,
    W_DEMO,
    X_DEMO,
    cross_entropy_from_logits,
    cross_entropy_grad_logits,
    linear_backward,
    linear_forward,
    mse_linear_loss_grad,
)


def test_linear_forward_shape_and_value() -> None:
    z = linear_forward(W_DEMO, X_DEMO, B_DEMO)
    assert z.shape == (2,)
    assert np.allclose(z, [-1.4, -2.3])


def test_linear_backward_shapes() -> None:
    z = linear_forward(W_DEMO, X_DEMO, B_DEMO)
    g = cross_entropy_grad_logits(z, 0)
    grad_x, grad_w, grad_b = linear_backward(W_DEMO, X_DEMO, g)
    assert grad_x.shape == X_DEMO.shape
    assert grad_w.shape == W_DEMO.shape
    assert grad_b.shape == g.shape
    assert np.allclose(grad_b, g)


def test_softmax_cross_entropy_grad_matches_numeric() -> None:
    def f(x: np.ndarray) -> float:
        return cross_entropy_from_logits(linear_forward(W_DEMO, x, B_DEMO), 0)

    z = linear_forward(W_DEMO, X_DEMO, B_DEMO)
    g = cross_entropy_grad_logits(z, 0)
    analytic = W_DEMO.T @ g
    h = 1e-6
    numeric = np.zeros_like(X_DEMO)
    for i in range(X_DEMO.size):
        step = np.zeros_like(X_DEMO)
        step[i] = h
        numeric[i] = (f(X_DEMO + step) - f(X_DEMO - step)) / (2 * h)
    assert np.allclose(analytic, numeric, atol=1e-5)


def test_mse_grad() -> None:
    loss, grad_w, grad_b, y_hat, residual = mse_linear_loss_grad(MSE_W, MSE_X, MSE_B, MSE_Y)
    assert np.isclose(y_hat, -0.4)
    assert np.isclose(loss, 1.96)
    assert np.isclose(residual, -1.4)
    assert np.allclose(grad_w, [-2.8, -5.6])
    assert np.isclose(grad_b, -2.8)


def test_cross_entropy_value() -> None:
    z = linear_forward(W_DEMO, X_DEMO, B_DEMO)
    assert np.isclose(cross_entropy_from_logits(z, 0), 0.3412, atol=1e-3)


def test_log_sum_exp_matches_naive_small() -> None:
    z = np.array([0.2, -1.0, 0.5])
    assert np.isclose(info.log_sum_exp(z), np.log(np.sum(np.exp(z))))


def test_stable_softmax_sums_to_one() -> None:
    s = info.stable_softmax(np.array([1000.0, 1001.0, 1002.0]))
    assert np.isclose(s.sum(), 1.0)
    assert np.all(np.isfinite(s))
    assert np.isclose(s[2], 0.6652, atol=1e-3)


def test_naive_softmax_overflows() -> None:
    with np.errstate(over="ignore", invalid="ignore"):
        out = info.naive_softmax(np.array([1000.0, 1001.0, 1002.0]))
    assert np.any(~np.isfinite(out))


def test_kl_values_and_asymmetry() -> None:
    p = np.array([0.9, 0.05, 0.05])
    q = np.array([0.2, 0.4, 0.4])
    assert np.isclose(info.kl_divergence(p, q), 1.1457, atol=1e-3)
    assert np.isclose(info.kl_divergence(q, p), 1.3627, atol=1e-3)
    assert info.kl_divergence(p, p) < 1e-12
    assert np.isclose(info.cross_entropy(p, q), 1.5401, atol=1e-3)


def test_kl_grad_is_zero_at_q() -> None:
    p = np.array([0.9, 0.05, 0.05])
    grad_p = info.kl_grad_logits(p, np.log(p))
    assert np.allclose(grad_p, 0.0, atol=1e-9)


def test_kl_grad_at_log_q() -> None:
    p = np.array([0.9, 0.05, 0.05])
    q = np.array([0.2, 0.4, 0.4])
    grad = info.kl_grad_logits(p, np.log(q))
    assert np.allclose(grad, q - p, atol=1e-9)


def test_precision_demo() -> None:
    demo = info.precision_demo()
    assert demo["float16_exp12"] == "inf"
    assert demo["float32_exp100"] == "inf"
    assert demo["float16_2048_add_1"] == "2048.0"
    assert float(demo["float32_1e8_add_1"]) == 1e8


def test_cli_smoke(capsys: pytest.CaptureFixture[str]) -> None:
    for cmd in (
        cmd_matrices,
        cmd_gradcheck,
        cmd_spectrum,
        cmd_constraints,
        cmd_softmax,
        cmd_kl,
    ):
        cmd(None)  # type: ignore[arg-type]
    captured = capsys.readouterr()
    assert "Traceback" not in captured.err
    assert "z =" in captured.out


def test_figures_output_dir_falls_back_for_true_shallow_path() -> None:
    # 父目录 ≤3 层（如复制到 D:\practice\c00）：不能访问 parents[3]，直接回退 exports/
    shallow = Path("practice") / "c00"
    assert len(shallow.parents) <= 3
    assert figures_output_dir(shallow) == shallow / "exports"


def test_figures_output_dir_falls_back_outside_repo_deep_path(tmp_path: Path) -> None:
    # 仓库外但父目录 >3 层：book_dir 不存在时回退 exports/
    outside = tmp_path / "c00"
    outside.mkdir()
    assert len(outside.parents) > 3
    assert figures_output_dir(outside) == outside / "exports"


def test_figures_output_dir_uses_book_dir_in_repo_layout(tmp_path: Path) -> None:
    images = tmp_path / "book" / "track-c" / "assets" / "images"
    images.mkdir(parents=True)
    deep = tmp_path / "code" / "shiguang" / "track-c" / "c00"
    deep.mkdir(parents=True)
    assert figures_output_dir(deep) == images / "c0"
