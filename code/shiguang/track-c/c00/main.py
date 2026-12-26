"""C0 数学补强参考实现 CLI。

命令：matrices / gradcheck / spectrum / constraints / sgd / softmax / kl /
figures / check。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from gradcheck import gradient_report
from info_numeric import (
    cross_entropy,
    kl_divergence,
    kl_grad_logits,
    log_softmax,
    log_sum_exp,
    naive_softmax,
    precision_demo,
    stable_softmax,
)
from matrix_calc import (
    B_DEMO,
    MSE_B,
    MSE_W,
    MSE_X,
    MSE_Y,
    QUADRATIC_2D_HESSIAN,
    W_DEMO,
    X_DEMO,
    cross_entropy_from_logits,
    cross_entropy_grad_logits,
    linear_backward,
    linear_forward,
    mse_linear_loss_grad,
)
from optim_basics import (
    batch_gradient_stats,
    convex_examples,
    solve_lagrange_equality,
)
from spectrum import (
    condition_number,
    eig_2x2_symmetric,
    gd_quadratic_rate,
    lora_ratio,
    low_rank_error,
    singular_summary,
    steps_to_reduce,
)

ROOT = Path(__file__).resolve().parent


def cmd_matrices(_args: argparse.Namespace) -> None:
    z = linear_forward(W_DEMO, X_DEMO, B_DEMO)
    p = stable_softmax(z)
    grad_z = cross_entropy_grad_logits(z, 0)
    grad_x, grad_w, grad_b = linear_backward(W_DEMO, X_DEMO, grad_z)
    loss, grad_mse_w, grad_mse_b, y_hat, residual = mse_linear_loss_grad(MSE_W, MSE_X, MSE_B, MSE_Y)
    print(f"W={W_DEMO.tolist()} x={X_DEMO.tolist()} b={B_DEMO.tolist()}")
    print(f"z = {np.round(z, 4)}  dz/dx shape = {W_DEMO.shape}")
    print(f"p = {np.round(p, 4)}")
    print(f"cross_entropy(y=0) = {cross_entropy_from_logits(z, 0):.4f}")
    print(f"dL/dz = {np.round(grad_z, 4)}")
    print(f"dL/dx = {np.round(grad_x, 4)}")
    print(f"dL/dW = {np.round(grad_w, 4)}")
    print(f"dL/db = {np.round(grad_b, 4)}")
    print(f"MSE: y_hat={y_hat:.1f} resid={residual:.1f} loss={loss:.2f}")
    print(f"MSE grad_w={np.round(grad_mse_w, 4)} grad_b={grad_mse_b:.2f}")


def cmd_gradcheck(_args: argparse.Namespace) -> None:
    def f_logits(x: np.ndarray) -> float:
        return cross_entropy_from_logits(linear_forward(W_DEMO, x, B_DEMO), 0)

    grad_x, _, _ = linear_backward(
        W_DEMO, X_DEMO, cross_entropy_grad_logits(linear_forward(W_DEMO, X_DEMO, B_DEMO), 0)
    )
    report = gradient_report(f_logits, X_DEMO, grad_x)
    print(f"linear+CE grad_x analytic={np.round(report['analytic'], 4)}")
    print(f"numeric={np.round(report['numeric'], 4)}")
    print(f"max_error={report['max_error']:.3e} h={report['h']}")

    def f_mse(w: np.ndarray) -> float:
        return mse_linear_loss_grad(w, MSE_X, MSE_B, MSE_Y)[0]

    _, grad_mse_w, _, _, _ = mse_linear_loss_grad(MSE_W, MSE_X, MSE_B, MSE_Y)
    report_mse = gradient_report(f_mse, MSE_W, grad_mse_w)
    print(f"MSE grad_w analytic={np.round(report_mse['analytic'], 4)}")
    print(f"max_error={report_mse['max_error']:.3e} h={report_mse['h']}")


def cmd_spectrum(_args: argparse.Namespace) -> None:
    a = np.array([[3.0, 1.0], [1.0, 3.0]])
    eig = eig_2x2_symmetric(3.0, 1.0, 3.0)
    summary = singular_summary(a)
    lr = low_rank_error(a, 1)
    print(f"A = {a.tolist()}")
    print(f"eig = {np.round(eig, 4).tolist()}")
    print(f"singular_values = {np.round(summary['singular_values'], 4).tolist()}")
    print(f"cond(A) = {summary['cond']:.4f}")
    print(f"rank1 fro_rel = {lr['frobenius_rel']:.4f} fro_abs = {lr['frobenius_abs']:.4f}")
    h_eig = np.linalg.eigvalsh(QUADRATIC_2D_HESSIAN)
    print(f"Hessian eig = {np.round(h_eig, 4).tolist()}")
    print(f"Hessian cond = {condition_number(QUADRATIC_2D_HESSIAN):.4f}")
    for kappa in (5.0, 50.0):
        print(
            f"kappa={kappa:.0f}: rate={gd_quadratic_rate(kappa):.4f} "
            f"steps_to_10x={steps_to_reduce(kappa)}"
        )
    print(f"lora d=1024 k=1024 r=8 ratio={lora_ratio(1024, 1024, 8):.6f}")


def cmd_constraints(_args: argparse.Namespace) -> None:
    for name, _h, convex in convex_examples():
        print(f"{name}: convex_at_point={convex}")
    print(f"lagrange linear system: {solve_lagrange_equality()}")


def cmd_sgd(_args: argparse.Namespace) -> None:
    stats = batch_gradient_stats()
    print(f"full_grad={stats['full_grad']:.4f}")
    print(
        f"batch=16: mean={stats['batch_mean']:.4f} "
        f"std={stats['batch_std']:.4f} theoretical={stats['theoretical_std']:.4f}"
    )


def cmd_softmax(_args: argparse.Namespace) -> None:
    z = np.array([1000.0, 1001.0, 1002.0])
    with np.errstate(over="ignore", invalid="ignore"):
        naive = naive_softmax(z)
    stable = stable_softmax(z)
    ls = log_softmax(z)
    print(f"naive={naive}")
    print(f"stable={np.round(stable, 4)}")
    print(f"log_sum_exp={log_sum_exp(z):.4f}")
    print(f"log_softmax={np.round(ls, 4)}")
    print(f"cross_entropy(y=2)={-ls[2]:.4f}")
    demo = precision_demo()
    print(f"precision: {demo}")


def cmd_kl(_args: argparse.Namespace) -> None:
    p = np.array([0.9, 0.05, 0.05])
    q = np.array([0.2, 0.4, 0.4])
    z = np.log(q)
    print(f"H(p)={float(-np.sum(p * np.log(p))):.4f} H(p,q)={cross_entropy(p, q):.4f}")
    print(f"KL(p||q)={kl_divergence(p, q):.4f} KL(q||p)={kl_divergence(q, p):.4f}")
    print(f"KL grad at z=log(q): {np.round(kl_grad_logits(p, z), 6)}")


def figures_output_dir(root: Path) -> Path:
    """仓库内运行写入书内图目录；浅路径或不在仓库内时回退 exports/。"""
    if len(root.parents) > 3:
        book_dir = root.parents[3] / "book" / "track-c" / "assets" / "images" / "c0"
        if book_dir.parent.exists():
            return book_dir
    return root / "exports"


def cmd_figures(_args: argparse.Namespace) -> None:
    from make_figures import write_all

    paths = write_all(figures_output_dir(ROOT))
    for path in paths:
        print(f"wrote {path}")


def cmd_check(_args: argparse.Namespace) -> None:
    z = linear_forward(W_DEMO, X_DEMO, B_DEMO)
    assert np.allclose(z, [-1.4, -2.3])
    assert np.isclose(cross_entropy_from_logits(z, 0), 0.3412, atol=1e-3)
    _, grad_mse_w, grad_mse_b, y_hat, _ = mse_linear_loss_grad(MSE_W, MSE_X, MSE_B, MSE_Y)
    assert np.isclose(y_hat, -0.4)
    assert np.allclose(grad_mse_w, [-2.8, -5.6])
    assert np.isclose(grad_mse_b, -2.8)
    assert np.allclose(eig_2x2_symmetric(3.0, 1.0, 3.0), [2.0, 4.0])
    assert np.isclose(condition_number(np.array([[3.0, 1.0], [1.0, 3.0]])), 2.0)
    lr = low_rank_error(np.array([[3.0, 1.0], [1.0, 3.0]]), 1)
    assert np.isclose(lr["frobenius_rel"], 0.4472, atol=1e-3)
    assert np.isclose(solve_lagrange_equality()["f"], 0.5)
    lse = log_sum_exp([1000.0, 1001.0, 1002.0])
    assert np.isclose(lse, 1002.4076, atol=1e-3)
    p = np.array([0.9, 0.05, 0.05])
    q = np.array([0.2, 0.4, 0.4])
    assert np.isclose(kl_divergence(p, q), 1.1457, atol=1e-3)
    assert np.isclose(kl_divergence(q, p), 1.3627, atol=1e-3)
    s = stable_softmax([1000.0, 1001.0, 1002.0])
    assert np.isclose(s.sum(), 1.0)
    print("check ok")


COMMANDS = {
    "matrices": cmd_matrices,
    "gradcheck": cmd_gradcheck,
    "spectrum": cmd_spectrum,
    "constraints": cmd_constraints,
    "sgd": cmd_sgd,
    "softmax": cmd_softmax,
    "kl": cmd_kl,
    "figures": cmd_figures,
    "check": cmd_check,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="C0 数学补强参考实现")
    parser.add_argument("command", choices=sorted(COMMANDS))
    args = parser.parse_args()
    COMMANDS[args.command](args)


if __name__ == "__main__":
    main()
