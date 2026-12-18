"""第 5 章命令行入口。

子命令：
  baseline     小样本过拟合基线
  regularize   weight decay / Dropout / early stopping
  norm         none/bn/ln/rms 对比
  activation   sigmoid/tanh/relu 对比
  optimizer    sgd/momentum/adam/adamw 对比
  schedule     constant/cosine/warmup-cosine 对比
  clip         高 lr 下开/关梯度裁剪
  ablation     配置 × seed 的受控消融
  smoke        1 epoch 训练 smoke test
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

from ablation import format_summary, run_ablation, write_csv
from train import TrainConfig, environment_line, run_training, smoke


def _add_common(
    parser: argparse.ArgumentParser,
    *,
    include_seed: bool = True,
) -> None:
    """各子命令共用的数据/模型/训练参数；ablation 不用通用 --seed。"""
    if include_seed:
        parser.add_argument("--seed", type=int, default=505)
    parser.add_argument("--samples", type=int, default=512)
    parser.add_argument("--in-dim", type=int, default=16)
    parser.add_argument("--label-noise", type=float, default=0.12)
    parser.add_argument("--epochs", type=int, default=120)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=0.01)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--depth", type=int, default=2)
    parser.add_argument("--dropout", type=float, default=0.0)
    parser.add_argument("--wd", type=float, default=0.0)
    parser.add_argument(
        "--norm",
        choices=("none", "bn", "ln", "rms"),
        default="none",
    )
    parser.add_argument(
        "--activation",
        choices=("relu", "sigmoid", "tanh"),
        default="relu",
    )
    parser.add_argument(
        "--optimizer",
        choices=("sgd", "momentum", "adam", "adamw"),
        default="adam",
    )
    parser.add_argument(
        "--schedule",
        choices=("constant", "cosine", "warmup-cosine"),
        default="constant",
    )
    parser.add_argument("--warmup-frac", type=float, default=0.1)


def _config_from_args(args: argparse.Namespace) -> TrainConfig:
    """从 CLI 参数构造配置；未显式给出的字段用默认值。"""
    return TrainConfig(
        seed=getattr(args, "seed", 505),
        n_samples=args.samples,
        in_dim=args.in_dim,
        label_noise=args.label_noise,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        hidden=args.hidden,
        depth=args.depth,
        dropout=args.dropout,
        weight_decay=args.wd,
        norm=args.norm,
        activation=args.activation,
        optimizer=args.optimizer,
        schedule=args.schedule,
        warmup_frac=args.warmup_frac,
    )


def _print_result(result: dict[str, object]) -> None:
    """打印最终读数；字段与 README/DATA_NOTES 保持一致。"""
    print(
        f"train={float(result['final_train_loss']):.4f}  "
        f"val={float(result['final_val_loss']):.4f}  "
        f"gap={float(result['final_gap']):+.4f}  "
        f"val_acc={float(result['val_acc']):.3f}"
    )
    print(
        f"best_epoch={int(result['best_epoch'])}  "
        f"stopped_epoch={int(result['stopped_epoch'])}  "
        f"restored={result['restored']}  "
        f"lr={float(result['last_lr']):.4e}  "
        f"grad_norm={float(result['last_grad_norm']):.4e}  "
        f"status={result['status']}"
    )
    print(
        f"steps_to_target={int(result['steps_to_target'])}  "
        f"max_grad_norm={float(result['max_grad_norm']):.4e}  "
        f"clipped_steps={int(result['clipped_steps'])}  "
        f"post_clip_grad={float(result['last_post_clip_grad']):.4e}"
    )
    print(
        f"bn_mean_abs={float(result['bn_mean_abs']):.4e}  "
        f"bn_var_mean={float(result['bn_var_mean']):.4e}  "
        f"dead_unit_ratio={float(result['dead_unit_ratio']):.4f}"
    )
    print(f"environment: {environment_line()}")


def _run_and_print(config: TrainConfig, *, log_every: int = 20) -> dict[str, object]:
    """跑训练并周期性打印历史。"""
    print(f"config: {asdict(config)}")
    result = run_training(config)
    for item in result["history"]:
        epoch = int(item["epoch"])
        if epoch % log_every == 0 or epoch == config.epochs:
            print(
                f"epoch={epoch:3d}  train={float(item['train_loss']):.4f}  "
                f"val={float(item['val_loss']):.4f}  "
                f"gap={float(item['gap']):+.4f}  "
                f"lr={float(item['lr']):.4e}"
            )
    _print_result(result)
    return result


def cmd_baseline(args: argparse.Namespace) -> None:
    """完整基线训练。"""
    config = _config_from_args(args)
    result = _run_and_print(config, log_every=args.log_every)
    payload = {
        "config": config.to_dict(),
        "environment": environment_line(),
        "final": {
            "train": float(result["final_train_loss"]),
            "val": float(result["final_val_loss"]),
            "gap": float(result["final_gap"]),
            "val_acc": float(result["val_acc"]),
            "best_epoch": int(result["best_epoch"]),
        },
    }
    args.config_json.parent.mkdir(parents=True, exist_ok=True)
    args.config_json.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"wrote: {args.config_json}")


def cmd_regularize(args: argparse.Namespace) -> None:
    """按 method 改一个正则化因素，其余不变。"""
    config = _config_from_args(args)
    if args.method == "wd":
        config = replace(config, weight_decay=args.wd if args.wd > 0 else 0.01)
    elif args.method == "dropout":
        config = replace(config, dropout=args.p)
    elif args.method == "early":
        config = replace(config, early_patience=args.patience)
    else:
        raise ValueError(f"未知 method: {args.method}")
    print(f"method={args.method}")
    _run_and_print(config)


def cmd_norm(args: argparse.Namespace) -> None:
    """换归一化层；其余不变。"""
    config = replace(_config_from_args(args), norm=args.kind)
    print(f"norm={args.kind}  batch_size={config.batch_size}")
    _run_and_print(config)


def cmd_activation(args: argparse.Namespace) -> None:
    """换激活函数；其余不变。"""
    config = replace(_config_from_args(args), activation=args.kind)
    print(f"activation={args.kind}")
    _run_and_print(config)


def cmd_optimizer(args: argparse.Namespace) -> None:
    """换优化器；其余不变。"""
    config = replace(_config_from_args(args), optimizer=args.kind)
    print(f"optimizer={args.kind}  weight_decay={config.weight_decay}")
    if config.weight_decay == 0.0 and args.kind in {"adam", "adamw"}:
        print("note: wd=0 时 Adam 与 AdamW 的更新相同；要看差别加 --wd 0.01。")
    _run_and_print(config)


def cmd_schedule(args: argparse.Namespace) -> None:
    """换学习率调度；打印首/中/末的学习率。"""
    config = replace(_config_from_args(args), schedule=args.kind)
    print(f"schedule={args.kind}")
    result = _run_and_print(config)
    history = result["history"]
    if history:
        picks = [0, len(history) // 2, len(history) - 1]
        for index in picks:
            item = history[index]
            print(
                f"lr@{int(item['epoch']):3d}={float(item['lr']):.4e}  "
                f"train={float(item['train_loss']):.4f}"
            )


def cmd_clip(args: argparse.Namespace) -> None:
    """同一高 lr 下比较不开/开梯度裁剪。"""
    base = _config_from_args(args)
    print(f"lr={base.lr}  max_norm={args.max_norm}")
    for label, clip in (("no-clip", 0.0), ("clip", args.max_norm)):
        config = replace(base, grad_clip=clip)
        result = run_training(config)
        print(
            f"{label}: train={float(result['final_train_loss']):.4f}  "
            f"val={float(result['final_val_loss']):.4f}  "
            f"gap={float(result['final_gap']):+.4f}  "
            f"pre_clip_grad={float(result['last_grad_norm']):.4e}  "
            f"max_grad_norm={float(result['max_grad_norm']):.4e}  "
            f"post_clip_grad={float(result['last_post_clip_grad']):.4e}  "
            f"clipped_steps={int(result['clipped_steps'])}  "
            f"status={result['status']}"
        )
    print("note: clipping 是限速器；先查 lr/尺度/初始化，别用它掩盖根因。")


def _parse_seeds(text: str) -> tuple[int, ...]:
    """解析逗号分隔的整数 seed。"""
    try:
        values = tuple(int(part.strip()) for part in text.split(",") if part.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError("seeds 必须是逗号分隔的整数") from exc
    if not values:
        raise argparse.ArgumentTypeError("seeds 不能为空")
    return values


def cmd_ablation(args: argparse.Namespace) -> None:
    """配置 × seed 的受控消融。"""
    base = _config_from_args(args)
    print(f"seeds={args.seeds}  epochs={min(base.epochs, 80)}")
    rows, summary = run_ablation(args.seeds, base)
    print(format_summary(summary))
    write_csv(args.csv, rows)
    print(f"wrote: {args.csv}")
    print("note: 固定数据/切分/预算；mean±std 是 seed 波动，不是置信区间。")


def cmd_smoke(args: argparse.Namespace) -> None:
    """小数据 1 epoch 的软件 smoke test。"""
    del args
    report = smoke()
    result = report["result"]
    print(f"smoke_train={float(result['final_train_loss']):.4f}")
    print(f"smoke_val={float(result['final_val_loss']):.4f}")
    print(f"param_delta_max={float(result['param_delta_max']):.4e}")
    print("PASS" if report["passed"] else "FAIL")
    print("note: 这是软件测试，不是模型能力评测。")


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数。"""
    parser = argparse.ArgumentParser(description="第 5 章：正则化、优化器与泛化")
    sub = parser.add_subparsers(dest="command", required=True)

    baseline = sub.add_parser("baseline", help="小样本过拟合基线")
    _add_common(baseline)
    baseline.add_argument("--log-every", type=int, default=20)
    baseline.add_argument(
        "--config-json",
        type=Path,
        default=Path("artifacts/chl05_config.json"),
    )
    baseline.set_defaults(func=cmd_baseline)

    regularize = sub.add_parser("regularize", help="weight decay / Dropout / early")
    _add_common(regularize)
    regularize.add_argument(
        "--method",
        choices=("wd", "dropout", "early"),
        default="wd",
    )
    regularize.add_argument("--p", type=float, default=0.3)
    regularize.add_argument("--patience", type=int, default=15)
    regularize.set_defaults(func=cmd_regularize)

    norm_p = sub.add_parser("norm", help="归一化层对比")
    _add_common(norm_p)
    norm_p.add_argument(
        "--kind",
        choices=("none", "bn", "ln", "rms"),
        default="ln",
    )
    norm_p.set_defaults(func=cmd_norm)

    act_p = sub.add_parser("activation", help="激活函数对比")
    _add_common(act_p)
    act_p.add_argument(
        "--kind",
        choices=("relu", "sigmoid", "tanh"),
        default="relu",
    )
    act_p.set_defaults(func=cmd_activation)

    opt_p = sub.add_parser("optimizer", help="优化器对比")
    _add_common(opt_p)
    opt_p.add_argument(
        "--kind",
        choices=("sgd", "momentum", "adam", "adamw"),
        default="adam",
    )
    opt_p.set_defaults(func=cmd_optimizer)

    sch_p = sub.add_parser("schedule", help="学习率调度对比")
    _add_common(sch_p)
    sch_p.add_argument(
        "--kind",
        choices=("constant", "cosine", "warmup-cosine"),
        default="warmup-cosine",
    )
    sch_p.set_defaults(func=cmd_schedule)

    clip_p = sub.add_parser("clip", help="高 lr 下开/关梯度裁剪")
    _add_common(clip_p)
    clip_p.add_argument("--max-norm", type=float, default=1.0)
    clip_p.set_defaults(func=cmd_clip)

    abl_p = sub.add_parser("ablation", help="配置 × seed 的受控消融")
    _add_common(abl_p, include_seed=False)
    abl_p.add_argument("--seeds", type=_parse_seeds, default=(0, 1, 2))
    abl_p.add_argument(
        "--csv",
        type=Path,
        default=Path("artifacts/chl05_ablation.csv"),
    )
    abl_p.set_defaults(func=cmd_ablation)

    smoke_p = sub.add_parser("smoke", help="训练 smoke test")
    smoke_p.set_defaults(func=cmd_smoke)

    return parser


def main() -> None:
    """入口。"""
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
