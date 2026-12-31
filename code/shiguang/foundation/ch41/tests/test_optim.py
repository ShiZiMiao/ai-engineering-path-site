"""优化器参数组与学习率调度测试。"""

from __future__ import annotations

import pytest
import torch
from model import RecipeMLP
from optim import make_optimizer, make_param_groups, make_scheduler


def test_param_groups_exclude_bias_and_norm() -> None:
    model = RecipeMLP(in_dim=8, hidden=16, depth=2, norm="ln")
    groups = make_param_groups(model, weight_decay=0.01)
    assert len(groups) == 2
    decay = groups[0]["params"]
    no_decay = groups[1]["params"]
    assert len(decay) == 3
    assert len(no_decay) == 7
    assert groups[0]["weight_decay"] == 0.01
    assert groups[1]["weight_decay"] == 0.0


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("sgd", torch.optim.SGD),
        ("momentum", torch.optim.SGD),
        ("adam", torch.optim.Adam),
        ("adamw", torch.optim.AdamW),
    ],
)
def test_optimizer_types(name: str, expected: type) -> None:
    model = RecipeMLP(in_dim=8, hidden=8, depth=1)
    optimizer = make_optimizer(model, name, lr=0.01)
    assert isinstance(optimizer, expected)


def test_warmup_starts_below_base_lr_and_ends_near_zero() -> None:
    param = torch.nn.Parameter(torch.tensor(1.0))
    optimizer = torch.optim.SGD([param], lr=0.1)
    scheduler = make_scheduler(
        optimizer,
        "warmup-cosine",
        total_steps=10,
        warmup_frac=0.2,
    )
    assert float(optimizer.param_groups[0]["lr"]) < 0.1
    param.grad = torch.zeros_like(param)
    for _ in range(10):
        optimizer.step()
        scheduler.step()
    assert float(optimizer.param_groups[0]["lr"]) < 1e-6


def test_constant_schedule_keeps_lr() -> None:
    param = torch.nn.Parameter(torch.tensor(1.0))
    optimizer = torch.optim.SGD([param], lr=0.1)
    scheduler = make_scheduler(optimizer, "constant", total_steps=5)
    param.grad = torch.zeros_like(param)
    for _ in range(5):
        optimizer.step()
        scheduler.step()
    assert float(optimizer.param_groups[0]["lr"]) == pytest.approx(0.1)
