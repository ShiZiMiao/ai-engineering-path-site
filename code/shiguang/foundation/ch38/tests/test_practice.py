"""练习测试：默认全部 skip；做完一个 TODO 就删掉对应 skip。"""

from __future__ import annotations

import pytest
import torch
from data import XOR_X, XOR_Y
from practice import (
    SigmoidFunction,
    TinyDataset,
    Trainer,
    autograd_error_report,
    batch_counts,
    grad_check_todo,
    save_load_roundtrip,
    scalar_grad,
    tensor_report,
    train_one_epoch_todo,
)


@pytest.mark.skip(reason="TODO: 必做 2")
def test_tensor_report() -> None:
    report = tensor_report()
    assert report["shape"] == (4, 2)


@pytest.mark.skip(reason="TODO: 必做 3")
def test_scalar_grad() -> None:
    assert scalar_grad() == pytest.approx(7.0)


@pytest.mark.skip(reason="TODO: 必做 3")
def test_autograd_error_report() -> None:
    report = autograd_error_report()
    assert max(report.values()) < 1e-6


@pytest.mark.skip(reason="TODO: 必做 4")
def test_tiny_dataset() -> None:
    ds = TinyDataset(XOR_X, XOR_Y)
    assert len(ds) == 4
    x, y = ds[1]
    assert x.shape == (2,)
    assert y.shape == (1,)


@pytest.mark.skip(reason="TODO: 必做 4")
def test_batch_counts() -> None:
    assert batch_counts() == (8, 16, 2, 28)


@pytest.mark.skip(reason="TODO: 必做 5")
def test_train_one_epoch_todo() -> None:
    from dataset import make_loaders
    from model import MLP

    loader, _ = make_loaders("xor", batch_size=4)
    model = MLP(2, 8, 1)
    optimizer = torch.optim.SGD(model.parameters(), lr=0.5)
    loss = train_one_epoch_todo(
        model,
        loader,
        torch.nn.BCEWithLogitsLoss(),
        optimizer,
        torch.device("cpu"),
    )
    assert loss > 0.0


@pytest.mark.skip(reason="TODO: 必做 5")
def test_save_load_roundtrip(tmp_path) -> None:
    model = torch.nn.Sequential(torch.nn.Linear(2, 1))
    diff = save_load_roundtrip(
        model,
        lambda: torch.nn.Sequential(torch.nn.Linear(2, 1)),
        tmp_path / "state.pt",
        torch.tensor(XOR_X, dtype=torch.float32),
        torch.device("cpu"),
    )
    assert diff < 1e-7


@pytest.mark.skip(reason="TODO: L3 挑战 1")
def test_custom_sigmoid() -> None:
    x = torch.tensor([0.0, 1.0], requires_grad=True)
    y = SigmoidFunction.apply(x)
    y.sum().backward()
    assert torch.allclose(y, torch.sigmoid(x), atol=1e-6)
    assert x.grad is not None


@pytest.mark.skip(reason="TODO: L3 挑战 2")
def test_grad_check_todo() -> None:
    report = grad_check_todo()
    assert max(report.values()) < 1e-6


@pytest.mark.skip(reason="TODO: L3 挑战 3")
def test_trainer() -> None:
    model = torch.nn.Linear(2, 1)
    trainer = Trainer(model, torch.optim.SGD(model.parameters(), lr=0.1))
    assert isinstance(trainer.model, torch.nn.Module)
