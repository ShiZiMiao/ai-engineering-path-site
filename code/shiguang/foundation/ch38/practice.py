"""第 2 章练习骨架：6 个必做 TODO + 3 个 L3 TODO。

默认不参与 pytest（tests/test_practice.py 标 skip）。做完一个就把对应的
skip 去掉，或在命令行手动调用。先自己写，再对照 model.py/train.py/main.py。
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import torch
from torch import Tensor, nn
from torch.utils.data import DataLoader, Dataset


class TinyDataset(Dataset):
    """必做 4：实现 __len__ 与 __getitem__，返回 (x[2], y[1])。"""

    def __init__(self, x: np.ndarray, y: np.ndarray) -> None:
        self.x = torch.as_tensor(x, dtype=torch.float32)
        self.y = torch.as_tensor(y, dtype=torch.float32)

    def __len__(self) -> int:
        raise NotImplementedError("TODO: 返回样本数")

    def __getitem__(self, index: int) -> tuple[Tensor, Tensor]:
        raise NotImplementedError("TODO: 返回第 index 个 (x, y)")


def tensor_report() -> dict[str, object]:
    """必做 2：返回 XOR X 的 shape/dtype/device 与一次 reshape 后的 shape。"""
    raise NotImplementedError("TODO: 创建张量并读出三个属性")


def scalar_grad() -> float:
    """必做 3：x=2.0，y=x**2+3x，backward 后返回 x.grad。"""
    raise NotImplementedError("TODO: 用 requires_grad/backward 求导")


def autograd_error_report() -> dict[str, float]:
    """必做 3：返回 2-2-1 autograd 与第 1 章解析梯度的四项误差。"""
    raise NotImplementedError("TODO: 装入手工权重，比较四项梯度")


def batch_counts() -> tuple[int, int, int, int]:
    """必做 4：返回两月牙训练批次数、最后一批大小、验证批次数、最后一批大小。"""
    raise NotImplementedError("TODO: 用 make_loaders 数 batch")


def train_one_epoch_todo(
    model: nn.Module,
    loader: DataLoader,
    loss_fn: nn.Module,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
) -> float:
    """必做 5：写五步循环，返回平均训练 loss。"""
    raise NotImplementedError("TODO: zero_grad/forward/loss/backward/step")


def save_load_roundtrip(
    model: nn.Module,
    model_factory: Callable[[], nn.Module],
    path: str | Path,
    x: Tensor,
    device: torch.device,
) -> float:
    """必做 5：保存 state_dict，装进新模型，返回预测 max abs diff。"""
    raise NotImplementedError("TODO: torch.save/load_state_dict")


class SigmoidFunction(torch.autograd.Function):
    """L3 挑战 1：自定义 Sigmoid 的 forward/backward。"""

    @staticmethod
    def forward(ctx: object, x: Tensor) -> Tensor:
        raise NotImplementedError("TODO: 保存输出并返回 sigmoid(x)")

    @staticmethod
    def backward(ctx: object, grad_output: Tensor) -> Tensor:
        raise NotImplementedError("TODO: grad_output * y * (1 - y)")


def grad_check_todo() -> dict[str, float]:
    """L3 挑战 2：用 torch.autograd.grad 对 2-2-1 每个参数做梯度检查。"""
    raise NotImplementedError("TODO: 用 autograd.grad 与第 1 章公式对照")


class Trainer:
    """L3 挑战 3：把 fit/evaluate/save/load 封装成一个类。"""

    def __init__(self, model: nn.Module, optimizer: torch.optim.Optimizer) -> None:
        self.model = model
        self.optimizer = optimizer

    def fit(self, loader: DataLoader, epochs: int) -> list[float]:
        raise NotImplementedError("TODO: 复用五步循环")

    def evaluate(self, loader: DataLoader) -> tuple[float, float]:
        raise NotImplementedError("TODO: 复用 eval/no_grad")
