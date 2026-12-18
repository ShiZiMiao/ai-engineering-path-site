"""第 6 章训练工具：配置、五步循环、验证、best-val 恢复。

训练步仍是第 2 章的五步；本章只换模型（CNN）、损失（多分类 CE）和
数据（合成图像 + 可选增强）。固定 epoch，不早停；用 val 选 best
checkpoint，test 只在最终模型上读一次。
"""

from __future__ import annotations

import copy
import platform
import random
import sys
from dataclasses import asdict, dataclass

import numpy as np
import torch
import torch.nn as nn
from data import make_loaders
from model import build_model, count_parameters
from torch import Tensor
from torch.utils.data import DataLoader


@dataclass(frozen=True)
class TrainConfig:
    """一次训练的全部输入；改一个字段就等于改一个实验。"""

    seed: int = 606
    data_seed: int = 606
    split_seed: int = 17
    image_size: int = 32
    n_per_class: int = 300
    train_per_class: int = 120
    val_per_class: int = 90
    test_per_class: int = 90
    model: str = "cnn"
    augment: str = "none"
    batch_size: int = 32
    epochs: int = 12
    lr: float = 1e-3
    weight_decay: float = 1e-4
    num_workers: int = 0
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


def resolve_device(name: str) -> torch.device:
    """本章只验证 CPU；显式要 cuda 时直接报错，不静默回退。"""
    if name != "cpu":
        raise SystemExit("本章只提供 CPU 读数；GPU 路径请按第 3 章自行迁移")
    return torch.device("cpu")


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> dict[str, float]:
    """跑一个 epoch，返回按样本数加权的平均 loss 与 accuracy。"""
    model.train()
    total_loss = 0.0
    correct = 0
    total = 0

    for xb, yb in loader:
        xb = xb.to(device)
        yb = yb.to(device)

        optimizer.zero_grad()
        logits = model(xb)
        loss = loss_fn(logits, yb)
        loss.backward()
        optimizer.step()

        batch = int(xb.shape[0])
        total_loss += float(loss.item()) * batch
        correct += int((logits.argmax(dim=1) == yb).sum().item())
        total += batch

    return {
        "loss": total_loss / max(total, 1),
        "accuracy": correct / max(total, 1),
    }


def evaluate(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    num_classes: int = 3,
    device: torch.device = torch.device("cpu"),
) -> dict[str, object]:
    """在验证/测试集上读数：loss、accuracy、每类准确率、混淆矩阵。"""
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0
    confusion = torch.zeros((num_classes, num_classes), dtype=torch.long)

    with torch.no_grad():
        for xb, yb in loader:
            xb = xb.to(device)
            yb = yb.to(device)
            logits = model(xb)
            loss = loss_fn(logits, yb)
            pred = logits.argmax(dim=1)

            batch = int(xb.shape[0])
            total_loss += float(loss.item()) * batch
            correct += int((pred == yb).sum().item())
            total += batch
            for target, prediction in zip(yb.view(-1), pred.view(-1), strict=False):
                confusion[int(target), int(prediction)] += 1

    per_class: list[float] = []
    for label in range(num_classes):
        row = int(confusion[label].sum().item())
        hit = int(confusion[label, label].item())
        per_class.append(hit / row if row else 0.0)

    return {
        "loss": total_loss / max(total, 1),
        "accuracy": correct / max(total, 1),
        "per_class": per_class,
        "confusion": confusion.tolist(),
    }


def fit(
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader,
    config: TrainConfig,
) -> tuple[list[dict[str, float]], int, float]:
    """固定 epoch 训练；每个 epoch 记录 train/val，保留 val loss 最低的权重。"""
    if config.epochs < 1:
        raise ValueError("epochs 必须 >= 1")
    device = resolve_device(config.device)
    loss_fn = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(
        model.parameters(),
        lr=config.lr,
        weight_decay=config.weight_decay,
    )

    history: list[dict[str, float]] = []
    best_val = float("inf")
    best_epoch = 0
    best_state: dict[str, Tensor] | None = None

    for epoch in range(1, config.epochs + 1):
        train_metrics = train_one_epoch(model, train_loader, loss_fn, optimizer, device)
        val_metrics = evaluate(model, val_loader, loss_fn, device=device)
        val_loss = float(val_metrics["loss"])
        history.append(
            {
                "epoch": epoch,
                "train_loss": train_metrics["loss"],
                "train_acc": train_metrics["accuracy"],
                "val_loss": val_loss,
                "val_acc": float(val_metrics["accuracy"]),
            }
        )
        if val_loss < best_val:
            best_val = val_loss
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())

    if best_state is None:
        raise RuntimeError("训练没有产生 best checkpoint")
    model.load_state_dict(best_state)
    return history, best_epoch, best_val


def run_training(config: TrainConfig, *, evaluate_test: bool = False) -> dict[str, object]:
    """跑一次完整训练；返回读数，不返回模型对象。"""
    set_seed(config.seed)
    device = resolve_device(config.device)
    train_loader, val_loader, test_loader = make_loaders(
        batch_size=config.batch_size,
        augment=config.augment,
        seed=config.seed,
        data_seed=config.data_seed,
        split_seed=config.split_seed,
        n_per_class=config.n_per_class,
        train_per_class=config.train_per_class,
        val_per_class=config.val_per_class,
        test_per_class=config.test_per_class,
        size=config.image_size,
        num_workers=config.num_workers,
    )
    model = build_model(config.model).to(device)
    history, best_epoch, best_val = fit(model, train_loader, val_loader, config)
    best_row = history[best_epoch - 1]
    loss_fn = nn.CrossEntropyLoss()
    val_metrics = evaluate(model, val_loader, loss_fn, device=device)

    result: dict[str, object] = {
        "config": config.to_dict(),
        "params": count_parameters(model),
        "history": history,
        "best_epoch": best_epoch,
        "best_val_loss": best_val,
        "train_loss": best_row["train_loss"],
        "train_acc": best_row["train_acc"],
        "val_loss": float(val_metrics["loss"]),
        "val_acc": float(val_metrics["accuracy"]),
        "per_class": val_metrics["per_class"],
        "confusion": val_metrics["confusion"],
        "environment": environment_line(),
    }
    if evaluate_test:
        test_metrics = evaluate(model, test_loader, loss_fn, device=device)
        result["test_loss"] = float(test_metrics["loss"])
        result["test_acc"] = float(test_metrics["accuracy"])
        result["test_per_class"] = test_metrics["per_class"]
        result["test_confusion"] = test_metrics["confusion"]
    return result


def format_result(result: dict[str, object]) -> str:
    """把一次运行压成一行，便于终端对照与 CSV。"""
    config = result["config"]
    assert isinstance(config, dict)
    parts = [
        f"model={config['model']}",
        f"aug={config['augment']}",
        f"seed={config['seed']}",
        f"params={result['params']}",
        f"train_loss={result['train_loss']:.4f}",
        f"train_acc={result['train_acc']:.3f}",
        f"val_loss={result['val_loss']:.4f}",
        f"val_acc={result['val_acc']:.3f}",
        f"best_epoch={result['best_epoch']}",
    ]
    if "test_acc" in result:
        parts.append(f"test_loss={result['test_loss']:.4f}")
        parts.append(f"test_acc={result['test_acc']:.3f}")
    return " ".join(parts)
