"""第 4 章训练工具：配置、五步循环、故障注入、读数与复现。

训练步仍是第 2 章的五步；本章只做三件事：
1. 把配置收进 `TrainConfig`，让 seed/数据/模型/优化器可记录；
2. 用 `bug` 参数注入十种训练故障，观察读数；
3. 收集 initial/final loss、逐层梯度与参数 delta，供探针和 atlas 使用。
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass, replace

import numpy as np
import torch
import torch.nn as nn
from data import (
    inject_label_nan,
    inject_nan,
    make_debug_data,
    permute_labels,
    split_data,
    standardize,
    take_balanced_batch,
)
from model import build_model, count_parameters, zero_init
from torch import Tensor
from torch.utils.data import DataLoader, TensorDataset


@dataclass(frozen=True)
class TrainConfig:
    """一次训练的全部输入；改一个字段就等于改一个实验。"""

    seed: int = 404
    data_seed: int = 404
    split_seed: int = 7
    n_samples: int = 1024
    in_dim: int = 8
    hidden: int = 32
    depth: int = 2
    batch_size: int = 64
    epochs: int = 300
    lr: float = 0.5
    val_ratio: float = 0.2
    standardize: bool = True
    shuffle: bool = True
    model: str = "mlp"
    optimizer: str = "sgd"
    device: str = "cpu"

    def to_dict(self) -> dict[str, object]:
        """转成可写入 JSON 的普通字典。"""
        return asdict(self)


def set_seed(seed: int) -> None:
    """固定 Python/NumPy/PyTorch 的随机源；本章固定 CPU。"""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def apply_bug_config(config: TrainConfig, bug: str) -> TrainConfig:
    """只改与故障直接相关的配置；其余字段保持不变。"""
    if bug == "lr-high":
        return replace(config, lr=10.0)
    if bug == "lr-low":
        return replace(config, lr=1e-5)
    if bug == "no-scale":
        return replace(config, standardize=False)
    if bug == "capacity":
        return replace(config, model="linear")
    return config


def build_dataset(
    config: TrainConfig,
    bug: str = "none",
) -> tuple[Tensor, Tensor, Tensor, Tensor]:
    """生成/切分/标准化数据，并在数据侧注入 nan 与 misalign。"""
    x, y = make_debug_data(
        n_samples=config.n_samples,
        in_dim=config.in_dim,
        seed=config.data_seed,
    )
    if bug == "misalign":
        y = permute_labels(y, seed=config.split_seed + 1)

    x_train, y_train, x_val, y_val = split_data(
        x, y, val_ratio=config.val_ratio, seed=config.split_seed
    )

    if bug == "no-scale":
        x_train = x_train * 1000.0
        x_val = x_val * 1000.0
    elif config.standardize:
        x_train, x_val, _, _ = standardize(x_train, x_val)

    if bug == "nan":
        x_train = inject_nan(x_train, n_rows=config.batch_size)
        x_val = inject_nan(x_val, n_rows=8)
        y_train = inject_label_nan(y_train, n_rows=1)
        y_val = inject_label_nan(y_val, n_rows=1)

    return x_train, y_train, x_val, y_val


def make_loaders(
    config: TrainConfig,
    x_train: Tensor,
    y_train: Tensor,
    x_val: Tensor,
    y_val: Tensor,
    bug: str = "none",
) -> tuple[DataLoader, DataLoader]:
    """建 train/val loader；NaN 故障关闭 shuffle，保证首步命中。"""
    shuffle = bool(config.shuffle and bug != "nan")
    generator = torch.Generator().manual_seed(config.seed)
    train_loader = DataLoader(
        TensorDataset(x_train, y_train),
        batch_size=config.batch_size,
        shuffle=shuffle,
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


def build_model_for(config: TrainConfig, bug: str = "none") -> nn.Module:
    """按配置和故障构造模型；double-sigmoid/zero-init 在这里注入。"""
    model = build_model(
        in_dim=config.in_dim,
        hidden=config.hidden,
        depth=config.depth,
        linear=config.model == "linear",
        # 修法：double-sigmoid 故障把这里改成 False。
        output_sigmoid=bug == "double-sigmoid",
    )
    if bug == "zero-init":
        zero_init(model)
    return model


def make_optimizer(
    model: nn.Module,
    lr: float,
    bug: str = "none",
    name: str = "sgd",
) -> torch.optim.Optimizer:
    """SGD；partial-optimizer 只把最后一层参数交给优化器。"""
    # 修法：partial-optimizer 故障把下面这行改成 model.parameters()。
    params = model.output_parameters() if bug == "partial-optimizer" else model.parameters()
    if name == "sgd":
        return torch.optim.SGD(params, lr=lr)
    raise ValueError(f"未知 optimizer: {name}")


def predict_proba(model: nn.Module, x: Tensor) -> Tensor:
    """输出概率；如果模型已经过 sigmoid，就直接用它。"""
    out = model(x)
    return out if getattr(model, "output_sigmoid", False) else torch.sigmoid(out)


def initial_loss_tensor(
    model: nn.Module,
    x: Tensor,
    y: Tensor,
    loss_fn: nn.Module,
) -> float:
    """在一个固定 batch 上算初始 loss；不更新参数。"""
    model.eval()
    with torch.no_grad():
        loss = loss_fn(model(x), y)
    return float(loss.detach())


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    loss_fn: nn.Module,
    *,
    bug: str = "none",
) -> tuple[float, int, bool]:
    """跑一个 epoch；返回平均 loss、样本数和是否有限。"""
    model.train()
    total = 0.0
    seen = 0
    for xb, yb in loader:
        if bug != "no-zero-grad":
            model.zero_grad(set_to_none=True)
        logits = model(xb)
        loss = loss_fn(logits, yb)
        if not bool(torch.isfinite(loss).item()):
            return float("nan"), seen, False
        loss.backward()
        optimizer.step()
        total += float(loss.detach()) * int(xb.shape[0])
        seen += int(xb.shape[0])
    return total / max(seen, 1), seen, True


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
            prob = predict_proba(model, xb)
            correct += int(((prob >= 0.5) == (yb >= 0.5)).sum().item())
            seen += int(xb.shape[0])
    return total / max(seen, 1), correct / max(seen, 1)


def snapshot_params(model: nn.Module) -> dict[str, Tensor]:
    """保存每个参数的副本，用于算 param delta。"""
    return {name: param.detach().clone() for name, param in model.named_parameters()}


def layer_deltas(model: nn.Module, before: dict[str, Tensor]) -> dict[str, float]:
    """逐层最大参数变化量；用来发现“梯度有但参数没动”。"""
    deltas: dict[str, float] = {}
    for name, param in model.named_parameters():
        if name not in before:
            continue
        deltas[name] = float((param.detach() - before[name]).abs().max().item())
    return deltas


def layer_grad_norms(model: nn.Module) -> dict[str, float]:
    """逐层梯度范数；没有梯度的参数记 0。"""
    norms: dict[str, float] = {}
    for name, param in model.named_parameters():
        if param.grad is None:
            norms[name] = 0.0
        else:
            norms[name] = float(param.grad.detach().norm().item())
    return norms


def total_grad_norm(model: nn.Module) -> float:
    """所有参数梯度的 L2 范数。"""
    total = 0.0
    for param in model.parameters():
        if param.grad is not None:
            total += float(param.grad.detach().pow(2).sum().item())
    return math.sqrt(total)


def train_fixed_steps(
    model: nn.Module,
    x: Tensor,
    y: Tensor,
    optimizer: torch.optim.Optimizer,
    loss_fn: nn.Module,
    *,
    steps: int,
    bug: str = "none",
) -> dict[str, object]:
    """在一个固定 batch 上跑 N 步；用于单批过拟合与 lr 探针。"""
    if steps < 1:
        raise ValueError("steps 必须 >= 1")
    model.train()
    losses: list[float] = []
    first_loss = float("nan")
    for _ in range(steps):
        if bug != "no-zero-grad":
            model.zero_grad(set_to_none=True)
        logits = model(x)
        loss = loss_fn(logits, y)
        if not bool(torch.isfinite(loss).item()):
            return {
                "first_loss": first_loss,
                "last_loss": float("nan"),
                "losses": losses,
                "finite": False,
            }
        if not losses:
            first_loss = float(loss.detach())
        loss.backward()
        optimizer.step()
        losses.append(float(loss.detach()))
    return {
        "first_loss": first_loss,
        "last_loss": losses[-1] if losses else float("nan"),
        "losses": losses,
        "finite": True,
    }


def classify_status(final_train: float, final_val: float, val_acc: float) -> str:
    """把读数粗分为 nan/stuck/plateau/ok；只是教学标签。"""
    if not all(math.isfinite(v) for v in (final_train, final_val, val_acc)):
        return "nan"
    if final_train > 0.60:
        return "stuck"
    if final_train > 0.35 and val_acc < 0.85:
        return "plateau"
    return "ok"


def run_training(config: TrainConfig, bug: str = "none") -> dict[str, object]:
    """跑一次完整训练，返回读数、历史与逐层 delta。"""
    cfg = apply_bug_config(config, bug)
    set_seed(cfg.seed)

    x_train, y_train, x_val, y_val = build_dataset(cfg, bug)
    train_loader, val_loader = make_loaders(cfg, x_train, y_train, x_val, y_val, bug)
    model = build_model_for(cfg, bug)
    optimizer = make_optimizer(model, cfg.lr, bug, name=cfg.optimizer)
    loss_fn = nn.BCEWithLogitsLoss()
    before = snapshot_params(model)

    x0, y0 = take_balanced_batch(x_train, y_train, cfg.batch_size, seed=cfg.seed)
    initial_loss = initial_loss_tensor(model, x0, y0, loss_fn)

    history: list[dict[str, float]] = []
    status = "ok"
    for epoch in range(1, cfg.epochs + 1):
        train_loss, _, finite = train_one_epoch(model, train_loader, optimizer, loss_fn, bug=bug)
        if not finite:
            history.append(
                {
                    "epoch": float(epoch),
                    "train_loss": float("nan"),
                    "val_loss": float("nan"),
                    "val_acc": float("nan"),
                }
            )
            status = "nan"
            break
        val_loss, val_acc = evaluate(model, val_loader, loss_fn)
        history.append(
            {
                "epoch": float(epoch),
                "train_loss": train_loss,
                "val_loss": val_loss,
                "val_acc": val_acc,
            }
        )
        if not math.isfinite(val_loss):
            status = "nan"
            break

    last = (
        history[-1]
        if history
        else {
            "epoch": 0.0,
            "train_loss": float("nan"),
            "val_loss": float("nan"),
            "val_acc": float("nan"),
        }
    )
    final_train = float(last["train_loss"])
    final_val = float(last["val_loss"])
    final_acc = float(last["val_acc"])
    if status != "nan":
        status = classify_status(final_train, final_val, final_acc)

    deltas = layer_deltas(model, before)
    delta_values = list(deltas.values()) or [0.0]
    return {
        "config": cfg.to_dict(),
        "bug": bug,
        "n_params": count_parameters(model),
        "initial_loss": initial_loss,
        "history": history,
        "final_train_loss": final_train,
        "final_val_loss": final_val,
        "val_acc": final_acc,
        "grad_norm": total_grad_norm(model),
        "grad_norms": layer_grad_norms(model),
        "param_deltas": deltas,
        "param_delta_min": min(delta_values),
        "param_delta_max": max(delta_values),
        "params_changed": max(delta_values) > 0.0,
        "status": status,
    }
