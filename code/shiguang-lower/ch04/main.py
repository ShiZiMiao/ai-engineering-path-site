"""第 4 章命令行入口。

子命令：
  baseline       完整基线训练与读数
  init-loss      初始 loss、随机基线与数据体检
  overfit-batch  固定一个 batch，看能否过拟合
  lr-probe       五档 lr 的短跑读数
  activation-report 首层激活/梯度/参数 delta
  symptom        单条故障或十种故障的 atlas
  repro          同 seed 两次运行的复现检查
  smoke          小数据 1 epoch 的训练 smoke test
"""

from __future__ import annotations

import argparse
import csv
import math
from dataclasses import asdict, replace
from pathlib import Path

from bugs import BUG_CHOICES, BUG_NAMES, BUGS
from probes import activation_grad_report, initial_loss_report, lr_probe, overfit_one_batch
from repro import compare_runs, config_snapshot, environment_line, run_twice, save_json, smoke
from train import TrainConfig, run_training


def _parse_floats(text: str) -> tuple[float, ...]:
    """解析逗号分隔的浮点数；校验非空、正数。"""
    try:
        values = tuple(float(part.strip()) for part in text.split(",") if part.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError("列表必须是逗号分隔的数字") from exc
    if not values or any(value <= 0.0 for value in values):
        raise argparse.ArgumentTypeError("列表必须是非空正数")
    return values


def _config_from_args(args: argparse.Namespace) -> TrainConfig:
    """从 CLI 参数构造本章配置。"""
    return TrainConfig(
        seed=args.seed,
        n_samples=args.samples,
        batch_size=args.batch_size,
        epochs=args.epochs,
        lr=args.lr,
        hidden=args.hidden,
        depth=args.depth,
        standardize=not args.no_standardize,
    )


def _add_common(parser: argparse.ArgumentParser) -> None:
    """baseline/init-loss/overfit/lr-probe 共用的模型与数据参数。"""
    parser.add_argument("--seed", type=int, default=404)
    parser.add_argument("--samples", type=int, default=1024)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--epochs", type=int, default=300)
    parser.add_argument("--lr", type=float, default=0.5)
    parser.add_argument("--hidden", type=int, default=32)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--no-standardize", action="store_true")


def _min_loss(history: list[dict[str, float]]) -> float:
    """历史里最小的有限 train loss；没有就返回 nan。"""
    values = [
        float(item["train_loss"]) for item in history if math.isfinite(float(item["train_loss"]))
    ]
    return min(values) if values else float("nan")


def _print_result(result: dict[str, object]) -> None:
    """打印最终读数；字段与 DATA_NOTES/README 保持一致。"""
    print(
        f"initial_loss={float(result['initial_loss']):.4f}  "
        f"final_train={float(result['final_train_loss']):.4f}  "
        f"final_val={float(result['final_val_loss']):.4f}  "
        f"val_acc={float(result['val_acc']):.3f}"
    )
    print(
        f"grad_norm={float(result['grad_norm']):.4e}  "
        f"param_delta_min={float(result['param_delta_min']):.4e}  "
        f"param_delta_max={float(result['param_delta_max']):.4e}  "
        f"status={result['status']}"
    )
    print(f"environment: {environment_line()}")


def cmd_baseline(args: argparse.Namespace) -> None:
    """完整基线训练；打印周期性读数和最终汇总。"""
    config = _config_from_args(args)
    print(f"config: {asdict(config)}")
    print(f"environment: {environment_line()}")
    result = run_training(config, "none")
    for item in result["history"]:
        epoch = int(item["epoch"])
        if epoch % args.log_every == 0 or epoch == config.epochs:
            print(
                f"epoch={epoch:3d}  train={float(item['train_loss']):.4f}  "
                f"val={float(item['val_loss']):.4f}  val_acc={float(item['val_acc']):.3f}"
            )
    _print_result(result)
    command = (
        f"python main.py baseline --seed {args.seed} --samples {args.samples} "
        f"--epochs {args.epochs} --batch-size {args.batch_size} --lr {args.lr}"
    )
    snapshot = config_snapshot(config, command=command)
    save_json(args.config_json, snapshot)
    print(f"wrote: {args.config_json}")
    if args.csv is not None:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=["epoch", "train_loss", "val_loss", "val_acc"],
            )
            writer.writeheader()
            writer.writerows(result["history"])
        print(f"wrote: {args.csv}")


def cmd_init_loss(args: argparse.Namespace) -> None:
    """初始 loss 与数据体检；不训练。"""
    config = _config_from_args(args)
    report = initial_loss_report(config, args.bug)
    print(f"bug={args.bug}")
    print(
        f"initial_loss={float(report['initial_loss']):.4f}  "
        f"baseline={float(report['baseline']):.4f}  "
        f"ln2={float(report['ln2']):.4f}  gap={float(report['gap']):+.4f}  "
        f"batch_label_mean={float(report['batch_label_mean']):.3f}"
    )
    health = report["health"]
    print(
        f"label_mean={health['label_mean']:.3f}  x_mean={health['x_mean']:.3f}  "
        f"x_std_mean={health['x_std_mean']:.3f}  x_std_min={health['x_std_min']:.3f}"
    )
    print(
        f"nan_count={int(health['nan_count'])}  inf_count={int(health['inf_count'])}  "
        f"label_nan_count={int(health['label_nan_count'])}  "
        f"label_inf_count={int(health['label_inf_count'])}"
    )
    print(
        f"constant_columns={health['constant_columns']}  "
        f"duplicate_columns={health['duplicate_columns']}  "
        f"row_count_match={health['row_count_match']}"
    )
    print(f"n_params={report['n_params']}")
    print("note: 初始 loss 是参考线；偏离说明起点/数据/损失接线有问题，不是模型质量。")


def cmd_overfit_batch(args: argparse.Namespace) -> None:
    """固定一个 batch 训练；看模型能不能把这几条背下来。"""
    config = _config_from_args(args)
    report = overfit_one_batch(
        config,
        args.bug,
        steps=args.steps,
        batch_size=args.batch_size,
        lr=args.lr,
    )
    losses = report["losses"]
    print(
        f"bug={args.bug}  batch={args.batch_size}  steps={args.steps}  "
        f"batch_label_mean={float(report['batch_label_mean']):.3f}  "
        f"initial={float(report['initial_loss']):.4f}  acc={float(report['acc']):.3f}"
    )
    every = max(1, args.steps // 10)
    for index, value in enumerate(losses, start=1):
        if index % every == 0 or index == len(losses):
            print(f"step={index:3d}  loss={float(value):.4f}")
    print(
        f"final={float(report['final_loss']):.4f}  "
        f"param_delta_min={float(report['param_delta_min']):.4e}  "
        f"{'PASS' if report['passed'] else 'FAIL'}"
    )
    print("note: PASS 只说明这几条能背下来，不代表泛化，也不是模型评测。")


def cmd_activation_report(args: argparse.Namespace) -> None:
    """一个 batch 的首层激活、逐层梯度与 param delta。"""
    config = _config_from_args(args)
    report = activation_grad_report(config, args.bug)
    print(f"bug={args.bug}  loss={float(report['loss']):.4f}")
    print(f"batch_label_mean={float(report['batch_label_mean']):.3f}")
    print(
        f"activation_mean={float(report['activation']['mean']):.4f}  "
        f"activation_std={float(report['activation']['std']):.4f}"
    )
    for name, value in report["grad_norms"].items():
        print(f"grad {name} {float(value):.4e}")
    for name, value in report["param_deltas"].items():
        print(f"delta {name} {float(value):.4e}")
    print(
        f"param_delta_min={float(report['param_delta_min']):.4e}  "
        f"param_delta_max={float(report['param_delta_max']):.4e}"
    )
    print("note: 这些是诊断读数，不是训练配方；系统讲解第 5 章。")


def cmd_lr_probe(args: argparse.Namespace) -> None:
    """五档 lr 短跑；打印首/末 loss、grad norm 与 param delta。"""
    config = _config_from_args(args)
    rows = lr_probe(config, args.lrs, steps=args.steps, samples=args.samples)
    print("lr,first_loss,last_loss,grad_norm,param_delta_max")
    for row in rows:
        print(
            f"{row['lr']:.0e},{row['first_loss']:.4f},{row['last_loss']:.4f},"
            f"{row['grad_norm']:.4e},{row['param_delta_max']:.4e}"
        )
    if args.csv is not None:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"wrote: {args.csv}")
    print("note: 只判断数量级是否离谱；不选最优 lr，系统调度第 5 章。")


def _symptom_row(config: TrainConfig, bug: str) -> dict[str, object]:
    """跑一个故障，压成 atlas 的一行。"""
    result = run_training(config, bug)
    final_train = float(result["final_train_loss"])
    finite = math.isfinite(final_train)
    return {
        "bug": bug,
        "layer": next(item.layer for item in BUGS if item.name == bug),
        "first_loss": float(result["initial_loss"]),
        "min_loss": _min_loss(result["history"]),
        "final_loss": final_train,
        "val_acc": float(result["val_acc"]),
        "grad_norm": float(result["grad_norm"]),
        "param_delta_min": float(result["param_delta_min"]),
        "param_delta_max": float(result["param_delta_max"]),
        "finite": finite,
        "status": result["status"],
    }


def cmd_symptom(args: argparse.Namespace) -> None:
    """单条故障或十种故障的 atlas。"""
    config = TrainConfig(
        seed=args.seed,
        n_samples=args.samples,
        batch_size=args.batch_size,
        epochs=args.epochs,
        lr=args.lr,
    )
    bugs = BUG_NAMES if args.all else (args.bug,)
    rows = [_symptom_row(config, bug) for bug in bugs]
    print(
        "bug,layer,first_loss,min_loss,final_loss,val_acc,grad_norm,"
        "param_delta_min,param_delta_max,finite,status"
    )
    for row in rows:
        print(
            f"{row['bug']},{row['layer']},{float(row['first_loss']):.4f},"
            f"{float(row['min_loss']):.4f},{float(row['final_loss']):.4f},"
            f"{float(row['val_acc']):.3f},{float(row['grad_norm']):.4e},"
            f"{float(row['param_delta_min']):.4e},"
            f"{float(row['param_delta_max']):.4e},"
            f"{row['finite']},{row['status']}"
        )
    if args.csv is not None:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"wrote: {args.csv}")
    print("note: atlas 用短跑配置；不要拿它和完整 baseline 的末值直接比。")


def cmd_repro(args: argparse.Namespace) -> None:
    """同 seed 跑两次，比较 initial/final loss。"""
    config = replace(_config_from_args(args), epochs=args.epochs)
    first, second = run_twice(config, epochs=args.epochs)
    comparison = compare_runs(first, second, tol=args.tol)
    print(f"command: python main.py repro --seed {args.seed} --epochs {args.epochs}")
    print(f"environment: {environment_line()}")
    print(
        f"initial: run1={float(first['initial_loss']):.6f} "
        f"run2={float(second['initial_loss']):.6f} "
        f"diff={float(comparison['initial_diff']):.3e}"
    )
    print(
        f"final:   run1={float(first['final_train_loss']):.6f} "
        f"run2={float(second['final_train_loss']):.6f} "
        f"diff={float(comparison['final_diff']):.3e}"
    )
    print(f"tol={args.tol:.0e}  {'PASS' if comparison['passed'] else 'FAIL'}")
    if args.json is not None:
        payload = {
            "snapshot": config_snapshot(
                config,
                command=(
                    f"python main.py repro --seed {args.seed} --samples {args.samples} "
                    f"--epochs {args.epochs} --batch-size {args.batch_size} --lr {args.lr}"
                ),
            ),
            "comparison": comparison,
        }
        save_json(args.json, payload)
        print(f"wrote: {args.json}")
    print("note: 同 seed 只控制随机源；BLAS/线程/GPU 仍可能带来差异。")


def cmd_smoke(args: argparse.Namespace) -> None:
    """小数据 1 epoch 的训练 smoke test。"""
    del args
    report = smoke()
    result = report["result"]
    print(f"smoke_loss={float(result['final_train_loss']):.4f}")
    print(f"params_changed={result['params_changed']}")
    print("PASS" if report["passed"] else "FAIL")
    print("note: 这是软件测试，不是模型能力评测。")


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数。"""
    parser = argparse.ArgumentParser(description="第 4 章：训练调试")
    sub = parser.add_subparsers(dest="command", required=True)

    baseline = sub.add_parser("baseline", help="完整基线训练")
    _add_common(baseline)
    baseline.add_argument("--log-every", type=int, default=50)
    baseline.add_argument("--csv", type=Path, default=None)
    baseline.add_argument(
        "--config-json",
        type=Path,
        default=Path("artifacts/chl04_config.json"),
    )
    baseline.set_defaults(func=cmd_baseline)

    init_p = sub.add_parser("init-loss", help="初始 loss 与数据体检")
    _add_common(init_p)
    init_p.add_argument("--bug", choices=BUG_CHOICES, default="none")
    init_p.set_defaults(func=cmd_init_loss)

    overfit = sub.add_parser("overfit-batch", help="固定 batch 过拟合")
    _add_common(overfit)
    overfit.add_argument("--steps", type=int, default=200)
    overfit.add_argument("--bug", choices=BUG_CHOICES, default="none")
    overfit.set_defaults(func=cmd_overfit_batch, batch_size=16)

    lr_p = sub.add_parser("lr-probe", help="五档 lr 短跑")
    _add_common(lr_p)
    lr_p.add_argument("--lrs", type=_parse_floats, default=(1e-4, 1e-3, 1e-2, 1e-1, 1.0))
    lr_p.add_argument("--steps", type=int, default=50)
    lr_p.add_argument("--csv", type=Path, default=None)
    lr_p.set_defaults(func=cmd_lr_probe, samples=256)

    act_p = sub.add_parser("activation-report", help="首层激活/梯度/param delta")
    _add_common(act_p)
    act_p.add_argument("--bug", choices=BUG_CHOICES, default="none")
    act_p.set_defaults(func=cmd_activation_report)

    symptom = sub.add_parser("symptom", help="单条故障或十种故障 atlas")
    symptom.add_argument("--seed", type=int, default=404)
    symptom.add_argument("--samples", type=int, default=512)
    symptom.add_argument("--epochs", type=int, default=60)
    symptom.add_argument("--batch-size", type=int, default=64)
    symptom.add_argument("--lr", type=float, default=0.5)
    symptom.add_argument("--bug", choices=BUG_NAMES, default="lr-high")
    symptom.add_argument("--all", action="store_true")
    symptom.add_argument("--csv", type=Path, default=None)
    symptom.set_defaults(func=cmd_symptom)

    repro_p = sub.add_parser("repro", help="同 seed 两次运行")
    _add_common(repro_p)
    repro_p.add_argument("--tol", type=float, default=1e-6)
    repro_p.add_argument("--json", type=Path, default=None)
    repro_p.set_defaults(func=cmd_repro, epochs=20)

    smoke_p = sub.add_parser("smoke", help="训练 smoke test")
    smoke_p.set_defaults(func=cmd_smoke)

    return parser


def main() -> None:
    """入口。"""
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
