"""第 6 章命令行入口：形状账本、基线、训练、增强对比与冒烟。

所有命令都在 code/shiguang/foundation/ch42/ 下执行；默认 CPU、无网络、
无 API key。训练读数受机器/BLAS/版本影响，换机器要重新记录。
"""

from __future__ import annotations

import argparse
import csv
import math
import statistics
from pathlib import Path

import torch
from data import dataset_summary
from model import SmallCNN, build_model, count_parameters, shape_report
from ops import gap_receptive_field, receptive_field
from train import TrainConfig, environment_line, run_training


def _add_data_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--n-per-class", type=int, default=300)
    parser.add_argument("--train-per-class", type=int, default=120)
    parser.add_argument("--val-per-class", type=int, default=90)
    parser.add_argument("--test-per-class", type=int, default=90)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--weight-decay", type=float, default=1e-4)
    parser.add_argument("--data-seed", type=int, default=606)
    parser.add_argument("--split-seed", type=int, default=17)


def _config_from_args(args: argparse.Namespace) -> TrainConfig:
    return TrainConfig(
        seed=args.seed,
        data_seed=args.data_seed,
        split_seed=args.split_seed,
        n_per_class=args.n_per_class,
        train_per_class=args.train_per_class,
        val_per_class=args.val_per_class,
        test_per_class=args.test_per_class,
        model=args.model,
        augment=args.augment,
        batch_size=args.batch_size,
        epochs=args.epochs,
        lr=args.lr,
        weight_decay=args.weight_decay,
    )


def cmd_shapes(_args: argparse.Namespace) -> None:
    """打印 SmallCNN 的逐层形状/参数与感受野，并断言关键形状。"""
    model = SmallCNN()
    sample = torch.zeros(2, 3, 32, 32)
    rows = shape_report(model, sample)
    print(f"input shape={tuple(sample.shape)}")
    for name, shape, params in rows:
        print(f"{name:>14}  shape={shape}  params={params}")
    print(f"total_params={count_parameters(model)}")
    print(f"mlp_params={count_parameters(build_model('mlp'))}")
    print(f"data={dataset_summary()}")

    shapes = {name: shape for name, shape, _ in rows}
    assert shapes["features.0"] == (2, 8, 32, 32), shapes["features.0"]
    assert shapes["features.3"] == (2, 8, 16, 16), shapes["features.3"]
    assert shapes["features.4"] == (2, 16, 16, 16), shapes["features.4"]
    assert shapes["features.7"] == (2, 16, 8, 8), shapes["features.7"]
    assert shapes["features.8"] == (2, 32, 8, 8), shapes["features.8"]
    assert shapes["features.11"] == (2, 32, 1, 1), shapes["features.11"]
    assert shapes["head"] == (2, 3), shapes["head"]

    rfs = receptive_field([(3, 1), (2, 2), (3, 1), (2, 2), (3, 1)])
    gap_rf = gap_receptive_field(rfs[-1], feature_size=8, jump=4)
    print(f"receptive_fields={rfs} gap_rf={gap_rf} clipped={min(gap_rf, 32)}")
    assert rfs == [3, 4, 8, 10, 18], rfs
    assert gap_rf == 46, gap_rf


def _print_result(result: dict[str, object]) -> None:
    print(environment_line())
    config = result["config"]
    assert isinstance(config, dict)
    print(
        f"model={config['model']} aug={config['augment']} seed={config['seed']} "
        f"params={result['params']} train_loss={result['train_loss']:.4f} "
        f"train_acc={result['train_acc']:.3f} val_loss={result['val_loss']:.4f} "
        f"val_acc={result['val_acc']:.3f} best_epoch={result['best_epoch']}"
    )
    print(f"per_class={result['per_class']}")
    if "test_acc" in result:
        print(
            f"test_loss={result['test_loss']:.4f} test_acc={result['test_acc']:.3f} "
            f"test_per_class={result['test_per_class']}"
        )
        confusion = result["test_confusion"]
        assert isinstance(confusion, list)
        print("test_confusion=")
        for row in confusion:
            print("  " + " ".join(f"{int(value):4d}" for value in row))


def _run_and_print(args: argparse.Namespace, *, evaluate_test: bool) -> None:
    config = _config_from_args(args)
    result = run_training(config, evaluate_test=evaluate_test)
    _print_result(result)


def cmd_baseline(args: argparse.Namespace) -> None:
    _run_and_print(args, evaluate_test=False)


def cmd_train(args: argparse.Namespace) -> None:
    _run_and_print(args, evaluate_test=args.test)


def _mean_std(values: list[float]) -> tuple[float, float]:
    if not values:
        raise ValueError("values 不能为空")
    mean = statistics.mean(values)
    std = statistics.stdev(values) if len(values) > 1 else 0.0
    return mean, std


def cmd_compare(args: argparse.Namespace) -> None:
    """固定数据/切分，只变增强强度与 seed；输出 mean±std。"""
    augments = [item.strip() for item in args.augs.split(",") if item.strip()]
    seeds = [int(item) for item in args.seeds.split(",") if item.strip()]
    if not augments or not seeds:
        raise SystemExit("--augs 与 --seeds 不能为空")

    rows: list[dict[str, object]] = []
    for augment in augments:
        for seed in seeds:
            config = TrainConfig(
                seed=seed,
                data_seed=args.data_seed,
                split_seed=args.split_seed,
                n_per_class=args.n_per_class,
                train_per_class=args.train_per_class,
                val_per_class=args.val_per_class,
                test_per_class=args.test_per_class,
                model=args.model,
                augment=augment,
                batch_size=args.batch_size,
                epochs=args.epochs,
                lr=args.lr,
                weight_decay=args.weight_decay,
            )
            result = run_training(config)
            rows.append(
                {
                    "model": args.model,
                    "augment": augment,
                    "seed": seed,
                    "params": result["params"],
                    "train_loss": result["train_loss"],
                    "train_acc": result["train_acc"],
                    "val_loss": result["val_loss"],
                    "val_acc": result["val_acc"],
                    "best_epoch": result["best_epoch"],
                }
            )

    print(
        "augment,val_acc_mean,val_acc_std,val_loss_mean,val_loss_std,train_acc_mean,best_epoch_mean"
    )
    for augment in augments:
        subset = [row for row in rows if row["augment"] == augment]
        val_acc_mean, val_acc_std = _mean_std([float(row["val_acc"]) for row in subset])
        val_loss_mean, val_loss_std = _mean_std([float(row["val_loss"]) for row in subset])
        train_acc_mean, _ = _mean_std([float(row["train_acc"]) for row in subset])
        best_epoch_mean, _ = _mean_std([float(row["best_epoch"]) for row in subset])
        print(
            f"{augment},{val_acc_mean:.4f},{val_acc_std:.4f},"
            f"{val_loss_mean:.4f},{val_loss_std:.4f},"
            f"{train_acc_mean:.4f},{best_epoch_mean:.1f}"
        )

    if args.csv:
        path = Path(args.csv)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"csv={path}")


def cmd_smoke(_args: argparse.Namespace) -> None:
    """小数据 1 epoch 的软件 smoke test；不是模型评测。"""
    config = TrainConfig(
        seed=0,
        data_seed=0,
        split_seed=7,
        n_per_class=30,
        train_per_class=20,
        val_per_class=5,
        test_per_class=5,
        model="cnn",
        augment="basic",
        batch_size=16,
        epochs=1,
        lr=1e-3,
    )
    result = run_training(config)
    train_loss = float(result["train_loss"])
    val_loss = float(result["val_loss"])
    val_acc = float(result["val_acc"])
    if not all(math.isfinite(value) for value in (train_loss, val_loss, val_acc)):
        raise SystemExit("smoke FAIL：出现 NaN/Inf")
    if not 0.0 <= val_acc <= 1.0:
        raise SystemExit("smoke FAIL：accuracy 不在 [0,1]")
    print(f"smoke_train={train_loss:.4f} smoke_val={val_loss:.4f} smoke_val_acc={val_acc:.3f} PASS")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 6 章 CNN 示例")
    subparsers = parser.add_subparsers(dest="command", required=True)

    shapes_parser = subparsers.add_parser("shapes", help="打印形状/参数/感受野")
    shapes_parser.set_defaults(func=cmd_shapes)

    baseline_parser = subparsers.add_parser("baseline", help="训练一个基线（不看 test）")
    baseline_parser.add_argument("--model", choices=["mlp", "cnn"], default="cnn")
    baseline_parser.add_argument("--augment", choices=["none", "basic", "strong"], default="none")
    baseline_parser.add_argument("--seed", type=int, default=606)
    _add_data_args(baseline_parser)
    baseline_parser.set_defaults(func=cmd_baseline)

    train_parser = subparsers.add_parser("train", help="训练 CNN，可读一次 test")
    train_parser.add_argument("--model", choices=["mlp", "cnn"], default="cnn")
    train_parser.add_argument("--augment", choices=["none", "basic", "strong"], default="basic")
    train_parser.add_argument("--seed", type=int, default=606)
    train_parser.add_argument("--test", action="store_true", help="最终模型读一次 test")
    _add_data_args(train_parser)
    train_parser.set_defaults(func=cmd_train)

    compare_parser = subparsers.add_parser("compare", help="增强强度 × seed 对比")
    compare_parser.add_argument("--model", choices=["mlp", "cnn"], default="cnn")
    compare_parser.add_argument("--augs", default="none,basic,strong")
    compare_parser.add_argument("--seeds", default="0,1,2")
    compare_parser.add_argument("--csv", default="")
    _add_data_args(compare_parser)
    compare_parser.set_defaults(func=cmd_compare)

    smoke_parser = subparsers.add_parser("smoke", help="1 epoch 软件冒烟")
    smoke_parser.set_defaults(func=cmd_smoke)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
