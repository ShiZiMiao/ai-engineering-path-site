"""autograd 与第 1 章解析梯度的对照测试。"""

from __future__ import annotations

import numpy as np
import torch
from data import XOR_X, XOR_Y
from model import MLP
from reference import backward as ref_backward
from reference import forward as ref_forward
from reference import hand_params
from torch import nn


def _load_hand_weights(model: MLP, params: dict[str, np.ndarray]) -> None:
    with torch.no_grad():
        model.fc1.weight.copy_(torch.as_tensor(params["W1"].T, dtype=model.fc1.weight.dtype))
        model.fc1.bias.copy_(torch.as_tensor(params["b1"], dtype=model.fc1.bias.dtype))
        model.fc2.weight.copy_(torch.as_tensor(params["W2"].T, dtype=model.fc2.weight.dtype))
        model.fc2.bias.copy_(torch.as_tensor(params["b2"], dtype=model.fc2.bias.dtype))


def _relative_error(a: torch.Tensor, b: np.ndarray) -> float:
    a_np = a.detach().cpu().numpy().astype(float)
    b_np = np.asarray(b, dtype=float)
    denom = np.maximum(1e-8, np.abs(a_np) + np.abs(b_np))
    return float(np.max(np.abs(a_np - b_np) / denom))


def test_scalar_grad() -> None:
    x = torch.tensor(2.0, requires_grad=True)
    y = x**2 + 3.0 * x
    y.backward()
    assert x.grad is not None
    assert torch.allclose(x.grad, torch.tensor(7.0))


def test_autograd_matches_ch1_hand_gradients() -> None:
    model = MLP(2, 2, 1).double()
    params = hand_params()
    _load_hand_weights(model, params)

    x = torch.tensor([[0.0, 1.0]], dtype=torch.float64)
    y = torch.tensor([[1.0]], dtype=torch.float64)
    loss = nn.BCEWithLogitsLoss(reduction="mean")(model(x), y)
    loss.backward()

    _, cache = ref_forward(params, x.numpy())
    ref_grads = ref_backward(params, cache, y.numpy())

    assert model.fc1.weight.grad is not None
    assert model.fc1.bias.grad is not None
    assert model.fc2.weight.grad is not None
    assert model.fc2.bias.grad is not None

    assert _relative_error(model.fc1.weight.grad.T, ref_grads["W1"]) < 1e-6
    assert _relative_error(model.fc1.bias.grad, ref_grads["b1"]) < 1e-6
    assert _relative_error(model.fc2.weight.grad.T, ref_grads["W2"]) < 1e-6
    assert _relative_error(model.fc2.bias.grad, ref_grads["b2"]) < 1e-6


def test_autograd_accumulates_until_zero_grad() -> None:
    model = MLP(2, 2, 1)
    loss_fn = nn.BCEWithLogitsLoss()
    x = torch.tensor(XOR_X, dtype=torch.float32)
    y = torch.tensor(XOR_Y, dtype=torch.float32)

    loss_fn(model(x), y).backward()
    assert model.fc1.weight.grad is not None
    first = model.fc1.weight.grad.clone()

    loss_fn(model(x), y).backward()
    assert model.fc1.weight.grad is not None
    assert torch.allclose(model.fc1.weight.grad, 2.0 * first, atol=1e-6)

    model.zero_grad()
    assert model.fc1.weight.grad is None or torch.allclose(
        model.fc1.weight.grad, torch.zeros_like(first)
    )


def test_no_grad_disables_graph() -> None:
    model = MLP(2, 2, 1)
    x = torch.tensor(XOR_X, dtype=torch.float32, requires_grad=True)
    with torch.no_grad():
        out = model(x)
    assert not out.requires_grad
