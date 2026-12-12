"""第 26 章参考实现 CLI。

命令：pricing / derivative / chain / descent / lr / contour / gradcheck /
figures / check。
"""

from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np

from derivatives import check_gradient, numerical_derivative, numerical_gradient
from descent import DescentTrace, gradient_descent_1d, gradient_descent_2d
from losses import (
    mse_1d,
    mse_grad_1d,
    quadratic_1d,
    quadratic_2d,
    quadratic_grad_1d,
    quadratic_grad_2d,
)
from pricing import (
    optimal_k,
    pricing_grad_raw,
    pricing_grad_scaled,
    pricing_loss_raw,
    pricing_loss_scaled,
    pricing_summary,
)

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "exports"
X3 = np.array([1.0, 2.0, 3.0])
Y3 = np.array([2.2, 3.8, 6.1])


def _book_assets() -> Path | None:
    if len(ROOT.parents) < 3:
        return None
    candidate = ROOT.parents[2] / "book" / "assets" / "images" / "ch26"
    return candidate if candidate.exists() else None


def _direction(gradient: float) -> str:
    if math.isclose(gradient, 0.0, abs_tol=1e-12):
        return "at minimum"
    return "increase k" if gradient < 0 else "decrease k"


def _print_trace(label: str, trace: DescentTrace, digits: int = 6) -> None:
    last = trace.params[-1]
    values = ", ".join(f"{value:.{digits}f}" for value in last)
    loss = trace.losses[-1]
    loss_text = f"{loss:.6f}" if 1e-4 <= abs(loss) < 1e6 else f"{loss:.3e}"
    print(
        f"{label}: params=({values}) loss={loss_text} "
        f"iterations={len(trace.params) - 1} converged={trace.converged} "
        f"stop={trace.stop_reason}"
    )


def cmd_pricing(_args: argparse.Namespace) -> None:
    design = pricing_summary(1.0)
    print(
        "design: base=260.00 target=280.00 "
        f"k*={design['optimal_k']:.6f} markup={design['markup'] * 100:.2f}%"
    )
    print(
        "note=280 is the final listing price after the ops suggestion; "
        "not the initial 300; not a transaction price"
    )
    print("k      L_raw       dL_raw/dk    L_scaled    dL_scaled/dk  direction")
    for k in (0.95, 1.00, 1.05, optimal_k(), 1.10):
        item = pricing_summary(k)
        print(
            f"{k:.4f} {item['raw_loss']:>10.4f} {item['raw_grad']:>12.4f} "
            f"{item['scaled_loss']:>11.6f} {item['scaled_grad']:>13.6f} "
            f"{_direction(item['scaled_grad'])}"
        )
    print(
        "note=raw loss is in yuan^2; scaled loss divides by 260^2. "
        "Multiplying a loss by a positive constant does not change the minimizer, "
        "but it changes the gradient scale and the learning rate you need."
    )


def cmd_derivative(_args: argparse.Namespace) -> None:
    print("f(k) = (k - 3)^2")
    for point in (1.0, 3.0, 5.0):
        analytic = quadratic_grad_1d(point)
        numeric = numerical_derivative(quadratic_1d, point)
        print(
            f"f'({point:.1f}) analytic={analytic:.6f} numerical={numeric:.6f} "
            f"error={abs(analytic - numeric):.2e}"
        )
    print("note=negative slope -> increase k lowers the loss; positive slope -> decrease k")


def cmd_chain(_args: argparse.Namespace) -> None:
    print("MSE with prediction y_hat = k * x")
    print(" i    x      y    residual  2*residual*x")
    residuals = 1.0 * X3 - Y3
    terms = 2.0 * residuals * X3
    for index, (x, y, residual, term) in enumerate(zip(X3, Y3, residuals, terms)):
        print(f"{index:>2} {x:>5.1f} {y:>5.1f} {residual:>11.6f} {term:>14.6f}")
    print(
        f"L(1)={mse_1d(1.0, X3, Y3):.6f} "
        f"grad(1)={mse_grad_1d(1.0, X3, Y3):.6f} "
        f"optimal_k={float(np.sum(X3 * Y3) / np.sum(X3 * X3)):.6f}"
    )
    numeric = numerical_derivative(lambda k: mse_1d(k, X3, Y3), 1.0)
    print(f"numeric_grad(1)={numeric:.6f} error={abs(numeric - mse_grad_1d(1.0, X3, Y3)):.2e}")
    print("note=3 (x, y) points are constructed teaching points, not order/product data")


def cmd_descent(_args: argparse.Namespace) -> None:
    print("1D: f(k) = (k - 3)^2, start k=0")
    for lr in (0.01, 0.10, 1.10):
        trace = gradient_descent_1d(
            quadratic_grad_1d,
            0.0,
            lr,
            quadratic_1d,
            max_iter=100,
            tol=1e-8,
        )
        _print_trace(f"alpha={lr:.2f}", trace)

    print("pricing scaled: L(k) = (k - 280/260)^2, start k=1")
    trace = gradient_descent_1d(
        pricing_grad_scaled,
        1.0,
        0.10,
        pricing_loss_scaled,
        max_iter=100,
        tol=1e-8,
    )
    _print_trace("alpha=0.10", trace)


def cmd_lr(_args: argparse.Namespace) -> None:
    print("learning-rate sweep on f(k) = (k - 3)^2, start k=0, max_iter=100")
    print("alpha    final_k      final_loss   iterations  converged  stop")
    for lr in (0.001, 0.01, 0.05, 0.10, 0.50, 0.90, 1.00, 1.10):
        trace = gradient_descent_1d(
            quadratic_grad_1d,
            0.0,
            lr,
            quadratic_1d,
            max_iter=100,
            tol=1e-8,
        )
        print(
            f"{lr:>5.3f} {trace.params[-1][0]:>11.6f} {trace.losses[-1]:>12.3e} "
            f"{len(trace.params) - 1:>10}  {str(trace.converged):>10}  {trace.stop_reason}"
        )
    print("note=for this quadratic the stability boundary is alpha < 1; alpha=1 oscillates")


def cmd_contour(_args: argparse.Namespace) -> None:
    start = np.array([-1.0, -1.0])
    initial_grad = quadratic_grad_2d(start)
    print(
        f"loss: L(a,b) = (a - 1)^2 + 5(b - 2)^2; start=({start[0]:.1f}, {start[1]:.1f}); alpha=0.05"
    )
    print(f"gradient at start = [{initial_grad[0]:.4f}, {initial_grad[1]:.4f}]")
    trace = gradient_descent_2d(
        quadratic_grad_2d,
        start,
        0.05,
        quadratic_2d,
        max_iter=200,
        tol=1e-8,
    )
    _print_trace("result", trace)
    print("note=b has the larger curvature, so it reaches 2 first; a moves slowly")


def cmd_gradcheck(_args: argparse.Namespace) -> None:
    analytic_1d = quadratic_grad_1d(1.0)
    numeric_1d = numerical_derivative(quadratic_1d, 1.0)
    print(
        f"1D: analytic={analytic_1d:.6f} numerical={numeric_1d:.6f} "
        f"error={abs(analytic_1d - numeric_1d):.2e}"
    )

    point = np.array([-1.0, -1.0])
    analytic_2d = quadratic_grad_2d(point)
    numeric_2d = numerical_gradient(quadratic_2d, point)
    print(
        f"2D: analytic={np.round(analytic_2d, 6)} numerical={np.round(numeric_2d, 6)} "
        f"error={np.max(np.abs(analytic_2d - numeric_2d)):.2e}"
    )

    analytic_mse = mse_grad_1d(1.0, X3, Y3)
    numeric_mse = numerical_derivative(lambda k: mse_1d(k, X3, Y3), 1.0)
    print(
        f"MSE: analytic={analytic_mse:.6f} numerical={numeric_mse:.6f} "
        f"error={abs(analytic_mse - numeric_mse):.2e} "
        f"ok={check_gradient([analytic_mse], [numeric_mse])}"
    )


def cmd_figures(_args: argparse.Namespace) -> None:
    from make_figures import generate_all

    EXPORTS.mkdir(exist_ok=True)
    for path in generate_all(EXPORTS, _book_assets()):
        print(path)


def cmd_check(_args: argparse.Namespace) -> None:
    if not math.isclose(quadratic_1d(1.0), 4.0):
        raise AssertionError("quadratic_1d changed")
    if not math.isclose(quadratic_grad_1d(1.0), -4.0):
        raise AssertionError("quadratic_grad_1d changed")
    if not math.isclose(numerical_derivative(quadratic_1d, 1.0), -4.0, abs_tol=1e-6):
        raise AssertionError("numerical_derivative changed")

    if not math.isclose(pricing_loss_raw(1.0), 400.0):
        raise AssertionError("pricing raw loss changed")
    if not math.isclose(pricing_grad_raw(1.0), -10400.0):
        raise AssertionError("pricing raw gradient changed")
    if not math.isclose(optimal_k(), 280.0 / 260.0):
        raise AssertionError("pricing optimal k changed")

    if not math.isclose(mse_1d(1.0, X3, Y3), 14.29 / 3.0):
        raise AssertionError("MSE changed")
    if not math.isclose(mse_grad_1d(1.0, X3, Y3), -9.4):
        raise AssertionError("MSE gradient changed")

    point = np.array([-1.0, -1.0])
    if not np.allclose(quadratic_grad_2d(point), [-4.0, -30.0]):
        raise AssertionError("2D gradient changed")
    if not check_gradient(quadratic_grad_2d(point), numerical_gradient(quadratic_2d, point)):
        raise AssertionError("2D gradient check failed")

    trace = gradient_descent_1d(
        quadratic_grad_1d,
        0.0,
        0.10,
        quadratic_1d,
        max_iter=100,
        tol=1e-8,
    )
    if not trace.converged or abs(trace.params[-1][0] - 3.0) > 1e-6:
        raise AssertionError(f"1D descent did not converge: {trace}")

    bad = gradient_descent_1d(
        quadratic_grad_1d,
        0.0,
        1.10,
        quadratic_1d,
        max_iter=100,
        tol=1e-8,
    )
    if bad.converged or bad.stop_reason != "diverged":
        raise AssertionError(f"large learning rate should diverge: {bad}")

    trace_2d = gradient_descent_2d(
        quadratic_grad_2d,
        point,
        0.05,
        quadratic_2d,
        max_iter=200,
        tol=1e-8,
    )
    if not trace_2d.converged:
        raise AssertionError(f"2D descent did not converge: {trace_2d}")
    if abs(trace_2d.params[-1][0] - 1.0) > 1e-6 or abs(trace_2d.params[-1][1] - 2.0) > 1e-6:
        raise AssertionError(f"2D descent ended at the wrong point: {trace_2d.params[-1]}")

    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = [
        ("pricing", cmd_pricing),
        ("derivative", cmd_derivative),
        ("chain", cmd_chain),
        ("descent", cmd_descent),
        ("lr", cmd_lr),
        ("contour", cmd_contour),
        ("gradcheck", cmd_gradcheck),
        ("figures", cmd_figures),
        ("check", cmd_check),
    ]
    for name, function in commands:
        subparser = subparsers.add_parser(name)
        subparser.set_defaults(function=function)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.function(args)


if __name__ == "__main__":
    main()
