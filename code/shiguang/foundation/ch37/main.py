"""第 1 章命令行入口：训练 XOR/两月牙、单点前向、梯度检查。"""

from __future__ import annotations

import argparse

import numpy as np
from data import moons_data, xor_data
from nn_numpy import (
    forward,
    grad_check,
    hand_params,
    predict,
    train,
)


def load_data(name: str) -> tuple[np.ndarray, np.ndarray]:
    """按名字取数据；xor 是主线，moons 是选做。"""
    if name == "xor":
        return xor_data()
    if name == "moons":
        return moons_data()
    raise ValueError(f"未知数据: {name}")


def cmd_train(args: argparse.Namespace) -> None:
    """训练并打印 loss、四点输出与 accuracy。"""
    x, y = load_data(args.data)
    params, losses = train(
        x,
        y,
        epochs=args.epochs,
        lr=args.lr,
        seed=args.seed,
        n_hidden=args.hidden,
        scale=args.scale,
        zero=args.init == "zero",
    )
    probs, _ = forward(params, x)
    pred = predict(params, x)
    labels = y.astype(int)
    correct = int((pred == labels).sum())
    accuracy = correct / len(x)

    print(
        f"data: {args.data}  n={len(x)}  hidden={args.hidden}  "
        f"init={args.init}  seed={args.seed}  lr={args.lr}"
    )
    print(f"loss: {losses[0]:.4f} -> {losses[-1]:.4f}")
    print("x1 x2  y  p(y=1)  pred")

    head = min(len(x), 8)
    for i in range(head):
        print(
            f"{x[i, 0]:.1f} {x[i, 1]:.1f}  {int(labels[i, 0])}  "
            f"{probs[i, 0]:.4f}  {int(pred[i, 0])}"
        )
    if head < len(x):
        print(f"... ({len(x) - head} more)")

    print(f"accuracy: {accuracy:.2%} ({correct}/{len(x)})")
    if args.data == "xor":
        passed = losses[-1] < 0.01 and correct == len(x)
        if passed:
            print("PASS: loss < 0.01, accuracy 4/4")
        else:
            print("FAIL: loss >= 0.01 或没有 4/4；检查初始化/学习率")
    else:
        passed = losses[-1] < 0.1
        if passed:
            print("PASS: loss < 0.1")
        else:
            print("FAIL: loss >= 0.1；检查初始化/学习率")
    if not passed:
        raise SystemExit(1)


def cmd_predict(args: argparse.Namespace) -> None:
    """用 §4 的手工权重做单点前向，和手算逐项对照。"""
    x = np.array([[args.x[0], args.x[1]]], dtype=float)
    params = hand_params()
    a2, cache = forward(params, x)
    print(f"x = ({x[0, 0]:.1f}, {x[0, 1]:.1f})")
    print(f"z1 = {cache['z1'].ravel()}")
    print(f"a1 = {cache['a1'].ravel()}")
    print(f"z2 = {cache['z2'].ravel()}")
    print(f"a2 = {a2.ravel()}")
    print(f"p(y=1) = {a2[0, 0]:.4f}")


def cmd_grad_check(args: argparse.Namespace) -> None:
    """默认单点检查（与 §5 手算一致）；--all 用四个点取平均。"""
    x, y = xor_data()
    if args.all:
        xb, yb = x, y
        label = "4 points (mean)"
    else:
        xb, yb = x[[1]], y[[1]]
        label = "single point x=(0,1), y=1"

    params = hand_params()
    report = grad_check(params, xb, yb)
    print(f"grad_check: {label}")
    for key, value in report.items():
        print(f"{key}: max relative error = {value:.2e}")
    worst = max(report.values())
    if worst < 1e-6:
        print(f"PASS: all < 1e-6 (worst {worst:.2e})")
    else:
        print(f"FAIL: worst {worst:.2e} >= 1e-6")
        raise SystemExit(1)


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数。"""
    parser = argparse.ArgumentParser(description="第 1 章：从感知机到神经网络")
    sub = parser.add_subparsers(dest="command", required=True)

    train_p = sub.add_parser("train", help="训练一个 2 层网络")
    train_p.add_argument("--epochs", type=int, default=10_000)
    train_p.add_argument("--lr", type=float, default=0.5)
    train_p.add_argument("--seed", type=int, default=7)
    train_p.add_argument("--hidden", type=int, default=2)
    train_p.add_argument("--scale", type=float, default=1.0)
    train_p.add_argument("--init", choices=["random", "zero"], default="random")
    train_p.add_argument("--data", choices=["xor", "moons"], default="xor")
    train_p.set_defaults(func=cmd_train)

    predict_p = sub.add_parser("predict", help="用 §4 手工权重做单点前向")
    predict_p.add_argument("--x", nargs=2, type=float, default=[0.0, 1.0])
    predict_p.set_defaults(func=cmd_predict)

    grad_p = sub.add_parser("grad_check", help="中心差分核对解析梯度")
    grad_p.add_argument("--all", action="store_true", help="用四个点取平均")
    grad_p.set_defaults(func=cmd_grad_check)
    return parser


def main() -> None:
    """入口。"""
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
