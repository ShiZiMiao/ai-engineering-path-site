"""训练循环、验证模式与 device 解析测试。"""

from __future__ import annotations

import numpy as np
import torch
from data import XOR_X
from dataset import make_loaders
from model import MLP
from reference import hand_params
from torch import nn
from train import evaluate, resolve_device, set_seed, train_one_epoch


def _load_hand_weights(model: MLP, params: dict[str, np.ndarray]) -> None:
    with torch.no_grad():
        model.fc1.weight.copy_(torch.as_tensor(params["W1"].T, dtype=model.fc1.weight.dtype))
        model.fc1.bias.copy_(torch.as_tensor(params["b1"], dtype=model.fc1.bias.dtype))
        model.fc2.weight.copy_(torch.as_tensor(params["W2"].T, dtype=model.fc2.weight.dtype))
        model.fc2.bias.copy_(torch.as_tensor(params["b2"], dtype=model.fc2.bias.dtype))


def test_train_one_epoch_changes_params() -> None:
    set_seed(7)
    loader, _ = make_loaders("xor", batch_size=4, seed=7)
    model = MLP(2, 8, 1)
    before = model.fc1.weight.detach().clone()
    optimizer = torch.optim.SGD(model.parameters(), lr=0.5)
    loss_fn = nn.BCEWithLogitsLoss()
    loss = train_one_epoch(model, loader, loss_fn, optimizer, torch.device("cpu"))
    assert loss > 0.0
    assert not torch.equal(before, model.fc1.weight.detach())


def test_evaluate_does_not_change_params() -> None:
    set_seed(7)
    loader, _ = make_loaders("xor", batch_size=4, seed=7)
    model = MLP(2, 2, 1)
    _load_hand_weights(model, hand_params())
    before = model.fc1.weight.detach().clone()
    loss_fn = nn.BCEWithLogitsLoss()
    loss, acc = evaluate(model, loader, loss_fn, torch.device("cpu"))
    assert loss > 0.0
    assert 0.0 <= acc <= 1.0
    assert torch.equal(before, model.fc1.weight.detach())


def test_eval_mode_dropout_is_deterministic() -> None:
    set_seed(0)
    model = MLP(2, 8, 1, dropout=0.5)
    x = torch.tensor(XOR_X, dtype=torch.float32)

    model.train()
    a = model(x)
    b = model(x)
    assert not torch.equal(a, b)

    model.eval()
    c = model(x)
    d = model(x)
    assert torch.equal(c, d)


def test_resolve_device() -> None:
    device = resolve_device("auto")
    assert device.type in {"cpu", "cuda"}
    if not torch.cuda.is_available():
        try:
            resolve_device("cuda")
        except SystemExit as exc:
            assert "CUDA" in str(exc)
        else:
            raise AssertionError("无 CUDA 时 resolve_device('cuda') 应退出")
