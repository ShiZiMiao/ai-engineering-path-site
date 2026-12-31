"""梯度累积与真实大 batch 的梯度等价性测试（CPU）。"""

from __future__ import annotations

import torch
from data import make_audit_data
from model import AuditMLP
from torch import nn
from train import accumulated_gradients, set_seed


def test_accumulation_matches_large_batch_grads() -> None:
    set_seed(7)
    x, y = make_audit_data(64, 8, seed=3)
    model_large = AuditMLP(in_dim=8, hidden=16, depth=2)
    model_accum = AuditMLP(in_dim=8, hidden=16, depth=2)
    model_accum.load_state_dict(model_large.state_dict())
    loss_fn = nn.BCEWithLogitsLoss()
    device = torch.device("cpu")

    grads_large = accumulated_gradients(
        model_large,
        x[:16],
        y[:16],
        loss_fn,
        device,
        batch_size=16,
        accum_steps=1,
    )
    grads_accum = accumulated_gradients(
        model_accum,
        x[:16],
        y[:16],
        loss_fn,
        device,
        batch_size=4,
        accum_steps=4,
    )

    diffs = [
        float((left - right).abs().max().item())
        for left, right in zip(grads_large, grads_accum, strict=True)
    ]
    assert max(diffs) < 1e-4
