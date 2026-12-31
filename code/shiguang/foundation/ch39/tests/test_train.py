"""训练步、device 解析与 benchmark smoke 测试（CPU）。"""

from __future__ import annotations

import torch
from data import make_audit_data
from model import AuditMLP
from torch import nn
from train import (
    amp_enabled,
    benchmark_config,
    make_optimizer,
    resolve_device,
    set_seed,
    train_step,
)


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


def test_amp_disabled_on_cpu() -> None:
    assert amp_enabled(torch.device("cpu"), True) is False


def test_train_step_changes_parameters() -> None:
    set_seed(7)
    x, y = make_audit_data(8, 8, seed=3)
    model = AuditMLP(in_dim=8, hidden=16, depth=2)
    before = model.net[0].weight.detach().clone()
    optimizer = make_optimizer(model, "sgd", 0.1)
    loss = train_step(model, x, y, optimizer, nn.BCEWithLogitsLoss(), torch.device("cpu"))
    assert float(loss.item()) > 0.0
    assert not torch.equal(before, model.net[0].weight.detach())


def test_benchmark_smoke() -> None:
    x, y = make_audit_data(64, 8, seed=3)
    row = benchmark_config(
        lambda: AuditMLP(in_dim=8, hidden=16, depth=2),
        x,
        y,
        torch.device("cpu"),
        batch_size=8,
        steps=2,
        warmup=1,
    )
    assert row["device"] == "cpu"
    assert row["batch_size"] == 8
    assert float(row["step_ms"]) > 0.0
    assert float(row["samples_per_s"]) > 0.0
    assert row["peak_mem_mb"] is None
