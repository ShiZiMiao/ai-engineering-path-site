"""第 5 章训练工具：配置、五步循环、早停、裁剪与读数。

训练步仍是第 2 章的五步；本章只把“训练配方”收进配置：优化器、
weight decay、Dropout、归一化、激活、调度、裁剪与早停。每个 epoch 记录
train/val、gap、学习率与 pre-clip 梯度范数；早停只在 val 上选 best。
"""

from __future__ import annotations

import copy
import math
import platform
import random
import sys
from dataclasses import asdict, dataclass, replace

import numpy as np
import torch
import torch.nn as nn
from data import make_recipe_data, split_data, standardize
from model import RecipeMLP, count_parameters, dead_unit_ratio
from optim import current_lr, make_optimizer, make_scheduler
from torch import Tensor
from torch.utils.data import DataLoader, TensorDataset

TARGET_TRAIN_LOSS = 0.6


@dataclass(frozen=True)
class TrainConfig:
    """一次训练的全部输入；改一个字段就等于改一个实验。"""

    seed: int = 505
    data_seed: int = 505
    split_seed: int = 17
    n_samples: int = 512
    in_dim: int = 16
    noise: float = 0.15
    label_noise: float = 0.12
    val_ratio: float = 0.5
    hidden: int = 64
    depth: int = 2
    batch_size: int = 64
    epochs: int = 120
    lr: float = 0.01
    optimizer: str = "adam"
    weight_decay: float = 0.0
    dropout: float = 0.0
    norm: str = "none"
    activation: str = "relu"
    schedule: str = "constant"
    warmup_frac: float = 0.1
    grad_clip: float = 0.0
    early_patience: int = 0
    standardize: bool = True
    device: str = "cpu"

    def to_dict(self) -> dict[str, object]:
        """转成可写入 JSON 的普通字典。"""
        return asdict(self)


def set_seed(seed: int) -> None:
    """固定 Python/NumPy/PyTorch 的随机源；本章固定 CPU。"""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def environment_line() -> str:
    """当前环境行；本章没有 GPU 分支。"""
    return (
        f"os={platform.platform()} python={sys.version.split()[0]} "
        f"torch={torch.__version__} device=cpu gpu=n/a"
    )


def build_dataset(
    config: TrainConfig,
) -> tuple[Tensor, Tensor, Tensor, Tensor]:
    """生成/切分/标准化数据；标准化只用 train 统计量。"""
    x, y = make_recipe_data(
        n_samples=config.n_samples,
        in_dim=config.in_dim,
        noise=config.noise,
        label_noise=config.label_noise,
        seed=config.data_seed,
    )
    x_train, y_train, x_val, y_val = split_data(
        x, y, val_ratio=config.val_ratio, seed=config.split_seed
    )
    if config.standardize:
        x_train, x_val, _, _ = standardize(x_train, x_val)
    return x_train, y_train, x_val, y_val


def make_loaders(
    config: TrainConfig,
    x_train: Tensor,
    y_train: Tensor,
    x_val: Tensor,
    y_val: Tensor,
) -> tuple[DataLoader, DataLoader]:
    """建 train/val loader；val 不 shuffle。"""
    generator = torch.Generator().manual_seed(config.seed)
    train_loader = DataLoader(
        TensorDataset(x_train, y_train),
        batch_size=config.batch_size,
        shuffle=True,
        generator=generator,
        num_workers=0,
    )
    val_loader = DataLoader(
        TensorDataset(x_val, y_val),
        batch_size=config.batch_size,
        shuffle=False,
        num_workers=0,
    )
    return train_loader, val_loader


def build_model(config: TrainConfig) -> nn.Module:
    """按配置构造模型。"""
    return RecipeMLP(
        in_dim=config.in_dim,
        hidden=config.hidden,
        depth=config.depth,
        activation=config.activation,
        norm=config.norm,
        dropout=config.dropout,
    )


def total_grad_norm(model: nn.Module) -> float:
    """所有参数梯度的 L2 范数。"""
    total = 0.0
    for param in model.parameters():
        if param.grad is not None:
            total += float(param.grad.detach().pow(2).sum().item())
    return math.sqrt(total)


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    scheduler: torch.optim.lr_scheduler.LRScheduler,
    loss_fn: nn.Module,
    *,
    grad_clip: float = 0.0,
) -> tuple[float, float, float, float, float, int, bool]:
    """跑一个 epoch；返回 loss、last/max pre-clip、post-clip、lr、裁剪步数、是否有限。"""
    model.train()
    total = 0.0
    seen = 0
    last_pre = 0.0
    max_pre = 0.0
    last_post = 0.0
    clipped_steps = 0
    last_lr = current_lr(optimizer)
    for xb, yb in loader:
        optimizer.zero_grad(set_to_none=True)
        logits = model(xb)
        loss = loss_fn(logits, yb)
        if not bool(torch.isfinite(loss).item()):
            return float("nan"), last_pre, max_pre, last_post, last_lr, clipped_steps, False
        loss.backward()
        last_pre = total_grad_norm(model)
        max_pre = max(max_pre, last_pre)
        if grad_clip > 0.0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
            last_post = total_grad_norm(model)
            if last_pre > grad_clip:
                clipped_steps += 1
        else:
            last_post = last_pre
        optimizer.step()
        scheduler.step()
        last_lr = current_lr(optimizer)
        total += float(loss.detach()) * int(xb.shape[0])
        seen += int(xb.shape[0])
    return total / max(seen, 1), last_pre, max_pre, last_post, last_lr, clipped_steps, True


def evaluate(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
) -> tuple[float, float]:
    """在 val 上算 loss 与 accuracy；不更新参数。"""
    model.eval()
    total = 0.0
    correct = 0
    seen = 0
    with torch.no_grad():
        for xb, yb in loader:
            logits = model(xb)
            loss = loss_fn(logits, yb)
            if not bool(torch.isfinite(loss).item()):
                return float("nan"), float("nan")
            total += float(loss.detach()) * int(xb.shape[0])
            prob = torch.sigmoid(logits)
            correct += int(((prob >= 0.5) == (yb >= 0.5)).sum().item())
            seen += int(xb.shape[0])
    return total / max(seen, 1), correct / max(seen, 1)


def _max_param_delta(before: dict[str, Tensor], model: nn.Module) -> float:
    """训练前后参数的最大变化量。"""
    deltas = []
    for name, param in model.named_parameters():
        if name in before:
            deltas.append(float((param.detach() - before[name]).abs().max().item()))
    return max(deltas, default=0.0)


def bn_running_stats(model: nn.Module) -> tuple[float, float]:
    """BN 的 running_mean 绝对值均值与 running_var 均值；没有 BN 返回 nan。"""
    means: list[float] = []
    variances: list[float] = []
    for module in model.modules():
        if isinstance(module, nn.BatchNorm1d):
            means.append(float(module.running_mean.abs().mean().item()))
            variances.append(float(module.running_var.mean().item()))
    if not means:
        return float("nan"), float("nan")
    return sum(means) / len(means), sum(variances) / len(variances)


def run_training(config: TrainConfig) -> dict[str, object]:
    """跑一次完整训练，返回最终读数、历史与 best/early-stop 信息。"""
    set_seed(config.seed)
    x_train, y_train, x_val, y_val = build_dataset(config)
    train_loader, val_loader = make_loaders(config, x_train, y_train, x_val, y_val)
    model = build_model(config)
    optimizer = make_optimizer(
        model,
        config.optimizer,
        config.lr,
        config.weight_decay,
    )
    steps_per_epoch = max(len(train_loader), 1)
    total_steps = config.epochs * steps_per_epoch
    scheduler = make_scheduler(
        optimizer,
        config.schedule,
        total_steps,
        config.warmup_frac,
    )
    loss_fn = nn.BCEWithLogitsLoss()
    before = {name: p.detach().clone() for name, p in model.named_parameters()}

    history: list[dict[str, float]] = []
    best_val = float("inf")
    best_train = float("nan")
    best_acc = float("nan")
    best_epoch = 0
    best_state: dict[str, Tensor] | None = None
    bad_epochs = 0
    stopped_epoch = 0
    status = "ok"
    max_grad_norm = 0.0
    clipped_steps = 0
    steps_to_target = -1

    for epoch in range(1, config.epochs + 1):
        (
            train_loss,
            grad_norm,
            max_pre_epoch,
            post_clip_grad,
            lr,
            clipped_epoch,
            finite,
        ) = train_one_epoch(
            model,
            train_loader,
            optimizer,
            scheduler,
            loss_fn,
            grad_clip=config.grad_clip,
        )
        max_grad_norm = max(max_grad_norm, max_pre_epoch)
        clipped_steps += clipped_epoch
        if not finite:
            status = "nan"
            history.append(
                {
                    "epoch": float(epoch),
                    "train_loss": float("nan"),
                    "val_loss": float("nan"),
                    "val_acc": float("nan"),
                    "gap": float("nan"),
                    "lr": lr,
                    "grad_norm": grad_norm,
                    "post_clip_grad": post_clip_grad,
                    "clipped": float(clipped_epoch),
                }
            )
            break

        if steps_to_target < 0 and train_loss <= TARGET_TRAIN_LOSS:
            steps_to_target = epoch * steps_per_epoch

        val_loss, val_acc = evaluate(model, val_loader, loss_fn)
        if not math.isfinite(val_loss):
            status = "nan"
            history.append(
                {
                    "epoch": float(epoch),
                    "train_loss": train_loss,
                    "val_loss": float("nan"),
                    "val_acc": float("nan"),
                    "gap": float("nan"),
                    "lr": lr,
                    "grad_norm": grad_norm,
                    "post_clip_grad": post_clip_grad,
                    "clipped": float(clipped_epoch),
                }
            )
            break

        gap = val_loss - train_loss
        history.append(
            {
                "epoch": float(epoch),
                "train_loss": train_loss,
                "val_loss": val_loss,
                "val_acc": val_acc,
                "gap": gap,
                "lr": lr,
                "grad_norm": grad_norm,
                "post_clip_grad": post_clip_grad,
                "clipped": float(clipped_epoch),
            }
        )

        if val_loss < best_val - 1e-4:
            best_val = val_loss
            best_train = train_loss
            best_acc = val_acc
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())
            bad_epochs = 0
        else:
            bad_epochs += 1

        if config.early_patience > 0 and bad_epochs >= config.early_patience:
            stopped_epoch = epoch
            break

    restored = False
    if config.early_patience > 0 and best_state is not None:
        model.load_state_dict(best_state)
        restored = True
        final_train = best_train
        final_val = best_val
        final_acc = best_acc
    elif history:
        last = history[-1]
        final_train = float(last["train_loss"])
        final_val = float(last["val_loss"])
        final_acc = float(last["val_acc"])
    else:
        final_train = float("nan")
        final_val = float("nan")
        final_acc = float("nan")

    final_gap = final_val - final_train
    try:
        xb, _ = next(iter(train_loader))
    except StopIteration:
        dead_ratio = float("nan")
    else:
        dead_ratio = dead_unit_ratio(model, xb)
    bn_mean_abs, bn_var_mean = bn_running_stats(model)
    return {
        "config": config.to_dict(),
        "history": history,
        "final_train_loss": final_train,
        "final_val_loss": final_val,
        "final_gap": final_gap,
        "val_acc": final_acc,
        "best_epoch": best_epoch,
        "best_val_loss": best_val if math.isfinite(best_val) else float("nan"),
        "stopped_epoch": stopped_epoch if stopped_epoch else config.epochs,
        "restored": restored,
        "last_lr": float(history[-1]["lr"]) if history else float("nan"),
        "last_grad_norm": float(history[-1]["grad_norm"]) if history else float("nan"),
        "last_post_clip_grad": (float(history[-1]["post_clip_grad"]) if history else float("nan")),
        "max_grad_norm": max_grad_norm,
        "clipped_steps": clipped_steps,
        "steps_to_target": steps_to_target,
        "dead_unit_ratio": dead_ratio,
        "bn_mean_abs": bn_mean_abs,
        "bn_var_mean": bn_var_mean,
        "param_delta_max": _max_param_delta(before, model),
        "n_params": count_parameters(model),
        "status": status,
    }


def smoke(config: TrainConfig | None = None) -> dict[str, object]:
    """小数据 1 epoch 的软件 smoke test；不验证模型质量。"""
    cfg = config or TrainConfig()
    cfg = replace(
        cfg,
        n_samples=64,
        in_dim=8,
        hidden=8,
        depth=1,
        batch_size=16,
        epochs=1,
        early_patience=0,
        dropout=0.0,
        norm="none",
    )
    result = run_training(cfg)
    final_train = float(result["final_train_loss"])
    final_val = float(result["final_val_loss"])
    passed = bool(
        math.isfinite(final_train)
        and math.isfinite(final_val)
        and float(result["param_delta_max"]) > 0.0
    )
    return {"config": cfg.to_dict(), "result": result, "passed": passed}
