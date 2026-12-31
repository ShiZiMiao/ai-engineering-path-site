"""state_dict 与 checkpoint 保存/加载测试。"""

from __future__ import annotations

from pathlib import Path

import pytest
import torch
from data import XOR_X
from dataset import make_loaders
from model import MLP
from torch import nn
from train import load_checkpoint, save_checkpoint, set_seed, train_one_epoch


def _trained_model() -> tuple[MLP, torch.optim.Optimizer, torch.utils.data.DataLoader]:
    set_seed(7)
    loader, _ = make_loaders("xor", batch_size=4, seed=7)
    model = MLP(2, 8, 1)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.5)
    loss_fn = nn.BCEWithLogitsLoss()
    for _ in range(50):
        train_one_epoch(model, loader, loss_fn, optimizer, torch.device("cpu"))
    return model, optimizer, loader


def test_state_dict_roundtrip(tmp_path: Path) -> None:
    model, _, _ = _trained_model()
    path = tmp_path / "state.pt"
    torch.save(model.state_dict(), path)

    fresh = MLP(2, 8, 1)
    fresh.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    fresh.eval()
    model.eval()

    x = torch.tensor(XOR_X, dtype=torch.float32)
    with torch.no_grad():
        before = torch.sigmoid(model(x))
        after = torch.sigmoid(fresh(x))
    assert torch.allclose(before, after, atol=1e-7)


def test_checkpoint_roundtrip(tmp_path: Path) -> None:
    model, optimizer, _ = _trained_model()
    path = tmp_path / "checkpoint.pt"
    config = {"data": "xor", "hidden": 8, "seed": 7}
    save_checkpoint(path, model, optimizer, 50, config)

    fresh = MLP(2, 8, 1)
    fresh_opt = torch.optim.SGD(fresh.parameters(), lr=0.5)
    checkpoint = load_checkpoint(path, fresh, fresh_opt, map_location="cpu")

    assert checkpoint["epoch"] == 50
    assert checkpoint["config"] == config
    for key, value in model.state_dict().items():
        assert torch.equal(value, fresh.state_dict()[key])


def test_load_wrong_architecture_raises(tmp_path: Path) -> None:
    model, optimizer, _ = _trained_model()
    path = tmp_path / "checkpoint.pt"
    save_checkpoint(path, model, optimizer, 1, {"data": "xor"})

    wrong = MLP(2, 3, 1)
    with pytest.raises(RuntimeError):
        load_checkpoint(path, wrong, map_location="cpu")
