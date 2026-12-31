"""第 2 章训练工具：seed、device、五步循环、验证、checkpoint。

训练循环只做五件事：zero_grad → forward → loss → backward → step。
验证用 model.eval() + torch.no_grad()；保存用 state_dict/checkpoint，
不保存整个模型对象。
"""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from torch import Tensor
from torch.utils.data import DataLoader


def set_seed(seed: int) -> None:
    """固定 Python/NumPy/PyTorch 的随机种子；GPU 可用时一并固定。"""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def resolve_device(name: str) -> torch.device:
    """auto 优先 GPU；显式 cuda 不可用时退出，不静默回退。"""
    if name == "auto":
        return torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if name == "cuda" and not torch.cuda.is_available():
        raise SystemExit("CUDA 不可用：改用 --device cpu 或 --device auto")
    return torch.device(name)


def train_one_epoch(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> float:
    """跑一个 epoch，返回按样本数加权的平均训练 loss。"""
    model.train()
    total_loss = 0.0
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
        total += batch

    return total_loss / max(total, 1)


def evaluate(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    device: torch.device,
) -> tuple[float, float]:
    """在验证/训练集上读数：返回 (mean loss, accuracy)，不更新参数。"""
    model.eval()
    total_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for xb, yb in loader:
            xb = xb.to(device)
            yb = yb.to(device)
            logits = model(xb)
            loss = loss_fn(logits, yb)
            pred = (torch.sigmoid(logits) >= 0.5).float()
            batch = int(xb.shape[0])
            total_loss += float(loss.item()) * batch
            correct += int((pred == yb).sum().item())
            total += batch

    return total_loss / max(total, 1), correct / max(total, 1)


def fit(
    model: nn.Module,
    train_loader: DataLoader,
    val_loader: DataLoader | None,
    loss_fn: nn.Module,
    optimizer: torch.optim.Optimizer,
    epochs: int,
    device: torch.device,
    log_every: int = 100,
) -> list[dict[str, float]]:
    """固定 epoch 训练；有验证集记录 val，否则记录训练集回读（train_eval）。"""
    if epochs < 1:
        raise ValueError("epochs 必须 >= 1")

    history: list[dict[str, float]] = []

    for epoch in range(1, epochs + 1):
        train_loss = train_one_epoch(model, train_loader, loss_fn, optimizer, device)
        if val_loader is not None:
            monitor_loss, monitor_acc = evaluate(model, val_loader, loss_fn, device)
            monitor = "val"
        else:
            monitor_loss, monitor_acc = evaluate(model, train_loader, loss_fn, device)
            monitor = "train_eval"

        history.append(
            {
                "epoch": float(epoch),
                "train_loss": train_loss,
                f"{monitor}_loss": monitor_loss,
                f"{monitor}_acc": monitor_acc,
            }
        )
        if log_every and (epoch == 1 or epoch % log_every == 0 or epoch == epochs):
            print(
                f"epoch {epoch:4d}  train_loss {train_loss:.4f}  "
                f"{monitor}_loss {monitor_loss:.4f}  {monitor}_acc {monitor_acc:.3f}"
            )

    return history


def predict_proba(model: nn.Module, x: Tensor, device: torch.device) -> Tensor:
    """返回 p(y=1)，形状 (n, 1)；不记录梯度。"""
    model.eval()
    with torch.no_grad():
        logits = model(x.to(device))
        return torch.sigmoid(logits).cpu()


def save_checkpoint(
    path: str | Path,
    model: nn.Module,
    optimizer: torch.optim.Optimizer,
    epoch: int,
    config: dict[str, object],
) -> None:
    """保存 model/optimizer/epoch/config；config 只放基础类型。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model": model.state_dict(),
            "optimizer": optimizer.state_dict(),
            "epoch": epoch,
            "config": config,
        },
        path,
    )


def load_checkpoint(
    path: str | Path,
    model: nn.Module,
    optimizer: torch.optim.Optimizer | None = None,
    map_location: str | torch.device = "cpu",
) -> dict[str, object]:
    """加载 state_dict（可选 optimizer）；返回 checkpoint 字典。"""
    checkpoint = torch.load(Path(path), map_location=map_location, weights_only=True)
    model.load_state_dict(checkpoint["model"])
    if optimizer is not None and "optimizer" in checkpoint:
        optimizer.load_state_dict(checkpoint["optimizer"])
    return checkpoint
