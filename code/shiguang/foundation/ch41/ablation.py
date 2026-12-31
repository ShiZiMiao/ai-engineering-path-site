"""第 5 章消融：一次只改一个训练配方因素，多 seed 汇总。

消融不是超参搜索：固定数据/切分/预算/指标，只改一个因素；每个配置跑
多个 seed，报告 mean±std。early stopping 会改变有效 epoch，BN 会改变
有效优化，optimizer 会改变有效步长，这些 confound 在读表时要写明。
"""

from __future__ import annotations

import csv
import statistics
from dataclasses import replace
from pathlib import Path

from train import TrainConfig, run_training

# baseline 是 Adam、wd=0；wd 行是 Adam + wd=0.01；adamw 行是 AdamW + wd=0.01。
# 比较优化器时只比 wd 与 adamw 两行，才不会同时改 optimizer 和 weight decay。
ABLATIONS: tuple[tuple[str, dict[str, object]], ...] = (
    ("baseline", {}),
    ("wd", {"weight_decay": 0.01}),
    ("dropout", {"dropout": 0.3}),
    ("early", {"early_patience": 15}),
    ("bn", {"norm": "bn"}),
    ("ln", {"norm": "ln"}),
    ("adamw", {"optimizer": "adamw", "weight_decay": 0.01}),
    ("warmup-cosine", {"schedule": "warmup-cosine"}),
)


def _mean_std(values: list[float]) -> tuple[float, float]:
    """均值与样本标准差；只有一个值时 std=0。"""
    if not values:
        return float("nan"), float("nan")
    mean = statistics.mean(values)
    std = statistics.stdev(values) if len(values) > 1 else 0.0
    return mean, std


def run_ablation(
    seeds: tuple[int, ...] = (0, 1, 2),
    base: TrainConfig | None = None,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    """跑配置 × seed，返回逐行结果与按配置汇总的 mean/std。"""
    if not seeds:
        raise ValueError("seeds 不能为空")
    base_config = base or TrainConfig()
    rows: list[dict[str, object]] = []

    for name, overrides in ABLATIONS:
        for seed in seeds:
            config = replace(
                base_config,
                seed=seed,
                epochs=min(base_config.epochs, 80),
                **overrides,
            )
            result = run_training(config)
            rows.append(
                {
                    "config": name,
                    "seed": seed,
                    "train_loss": float(result["final_train_loss"]),
                    "val_loss": float(result["final_val_loss"]),
                    "gap": float(result["final_gap"]),
                    "val_acc": float(result["val_acc"]),
                    "best_epoch": int(result["best_epoch"]),
                    "stopped_epoch": int(result["stopped_epoch"]),
                    "restored": bool(result["restored"]),
                }
            )

    summary: list[dict[str, object]] = []
    for name, _ in ABLATIONS:
        subset = [row for row in rows if row["config"] == name]
        train_mean, train_std = _mean_std([float(row["train_loss"]) for row in subset])
        val_mean, val_std = _mean_std([float(row["val_loss"]) for row in subset])
        gap_mean, gap_std = _mean_std([float(row["gap"]) for row in subset])
        acc_mean, acc_std = _mean_std([float(row["val_acc"]) for row in subset])
        epoch_mean, _ = _mean_std([float(row["best_epoch"]) for row in subset])
        stop_mean, _ = _mean_std([float(row["stopped_epoch"]) for row in subset])
        summary.append(
            {
                "config": name,
                "train_mean": train_mean,
                "train_std": train_std,
                "val_mean": val_mean,
                "val_std": val_std,
                "gap_mean": gap_mean,
                "gap_std": gap_std,
                "acc_mean": acc_mean,
                "acc_std": acc_std,
                "best_epoch_mean": epoch_mean,
                "stopped_epoch_mean": stop_mean,
            }
        )
    return rows, summary


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    """写逐行 CSV；artifacts/ 不进 Git。"""
    if not rows:
        raise ValueError("rows 不能为空")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def format_summary(summary: list[dict[str, object]]) -> str:
    """终端汇总按 4 位小数；表 5.6 同口径，精确值见逐 seed CSV。"""
    lines = [
        "config,train_mean,train_std,val_mean,val_std,gap_mean,gap_std,"
        "acc_mean,acc_std,best_epoch_mean,stopped_epoch_mean"
    ]
    for row in summary:
        lines.append(
            f"{row['config']},{float(row['train_mean']):.4f},"
            f"{float(row['train_std']):.4f},{float(row['val_mean']):.4f},"
            f"{float(row['val_std']):.4f},{float(row['gap_mean']):+.4f},"
            f"{float(row['gap_std']):.4f},{float(row['acc_mean']):.3f},"
            f"{float(row['acc_std']):.3f},{float(row['best_epoch_mean']):.1f},"
            f"{float(row['stopped_epoch_mean']):.1f}"
        )
    return "\n".join(lines)
