"""第 4 章三个初步探针：初始 loss、单批过拟合、lr/激活/梯度读数。

探针只回答“问题在哪一层”，不负责调参，也不做模型评测。所有函数都在
CPU 上跑；同一 seed、同一数据、同一模型结构，读数才可比。
"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
from data import take_balanced_batch
from model import count_parameters
from torch import Tensor
from train import (
    TrainConfig,
    apply_bug_config,
    build_dataset,
    build_model_for,
    initial_loss_tensor,
    layer_deltas,
    layer_grad_norms,
    make_optimizer,
    predict_proba,
    set_seed,
    snapshot_params,
    total_grad_norm,
    train_fixed_steps,
)


def binary_entropy(p: float) -> float:
    """二分类随机基线的 BCE：平衡时 ln2，不平衡时用 p 的熵。"""
    if p <= 0.0 or p >= 1.0:
        return 0.0
    return -(p * math.log(p) + (1.0 - p) * math.log(1.0 - p))


def _duplicate_column_count(x: Tensor) -> int:
    """数重复列对；8 维数据上 O(d^2) 足够便宜。"""
    count = 0
    for left in range(x.shape[1]):
        for right in range(left + 1, x.shape[1]):
            if torch.equal(x[:, left], x[:, right]):
                count += 1
    return count


def data_health(x: Tensor, y: Tensor) -> dict[str, object]:
    """标签/尺度/有限性/常量列/重复列与行数检查。"""
    std = x.std(dim=0, unbiased=False)
    x_nan = int(torch.isnan(x).sum().item())
    y_nan = int(torch.isnan(y).sum().item())
    x_inf = int(torch.isinf(x).sum().item())
    y_inf = int(torch.isinf(y).sum().item())
    return {
        "label_mean": float(y.mean().item()),
        "x_mean": float(x.mean().item()),
        "x_std_mean": float(std.mean().item()),
        "x_std_min": float(std.min().item()),
        "x_min": float(x.min().item()),
        "x_max": float(x.max().item()),
        "nan_count": float(x_nan + y_nan),
        "inf_count": float(x_inf + y_inf),
        "x_nan_count": float(x_nan),
        "label_nan_count": float(y_nan),
        "x_inf_count": float(x_inf),
        "label_inf_count": float(y_inf),
        "constant_columns": int((std < 1e-6).sum().item()),
        "duplicate_columns": _duplicate_column_count(x),
        "row_count_match": bool(x.shape[0] == y.shape[0]),
    }


def initial_loss_report(
    config: TrainConfig,
    bug: str = "none",
) -> dict[str, object]:
    """初始 loss、随机基线与数据体检；不训练。"""
    cfg = apply_bug_config(config, bug)
    set_seed(cfg.seed)
    x_train, y_train, _, _ = build_dataset(cfg, bug)
    model = build_model_for(cfg, bug)
    loss_fn = nn.BCEWithLogitsLoss()
    x0, y0 = take_balanced_batch(x_train, y_train, cfg.batch_size, seed=cfg.seed)
    loss = initial_loss_tensor(model, x0, y0, loss_fn)
    health = data_health(x_train, y_train)
    batch_label_mean = float(y0.mean().item())
    base = binary_entropy(batch_label_mean)
    gap = loss - base if math.isfinite(loss) else float("nan")
    return {
        "initial_loss": loss,
        "batch_label_mean": batch_label_mean,
        "baseline": base,
        "ln2": math.log(2.0),
        "gap": gap,
        "health": health,
        "n_params": count_parameters(model),
    }


def first_layer_stats(model: nn.Module, x: Tensor) -> dict[str, float]:
    """看首层经过 Sigmoid 后的激活均值/标准差。"""
    with torch.no_grad():
        hidden = torch.sigmoid(model.first_layer(x))
    return {
        "mean": float(hidden.mean().item()),
        "std": float(hidden.std(unbiased=False).item()),
    }


def overfit_one_batch(
    config: TrainConfig,
    bug: str = "none",
    *,
    steps: int = 200,
    batch_size: int = 16,
    lr: float | None = None,
) -> dict[str, object]:
    """固定一个 batch 训练 N 步；看模型能不能把这几条背下来。"""
    cfg = apply_bug_config(config, bug)
    set_seed(cfg.seed)
    x_train, y_train, _, _ = build_dataset(cfg, bug)
    x, y = take_balanced_batch(x_train, y_train, batch_size, seed=cfg.seed)
    if torch.unique(y).numel() != 2:
        raise ValueError("overfit batch 必须同时包含 0/1 两类")
    model = build_model_for(cfg, bug)
    optimizer = make_optimizer(model, cfg.lr if lr is None else lr, bug)
    loss_fn = nn.BCEWithLogitsLoss()
    before = snapshot_params(model)

    initial = initial_loss_tensor(model, x, y, loss_fn)
    result = train_fixed_steps(model, x, y, optimizer, loss_fn, steps=steps, bug=bug)
    with torch.no_grad():
        prob = predict_proba(model, x)
        acc = float(((prob >= 0.5) == (y >= 0.5)).float().mean().item())
    deltas = layer_deltas(model, before)
    delta_values = list(deltas.values()) or [0.0]
    final_loss = float(result["last_loss"])
    passed = bool(result["finite"] and final_loss < 0.05 and acc >= 1.0)
    return {
        "initial_loss": initial,
        "batch_label_mean": float(y.mean().item()),
        "final_loss": final_loss,
        "acc": acc,
        "finite": bool(result["finite"]),
        "passed": passed,
        "losses": result["losses"],
        "grad_norm": total_grad_norm(model),
        "grad_norms": layer_grad_norms(model),
        "param_deltas": deltas,
        "param_delta_min": min(delta_values),
        "param_delta_max": max(delta_values),
    }


def lr_probe(
    config: TrainConfig,
    lrs: tuple[float, ...] = (1e-4, 1e-3, 1e-2, 1e-1, 1.0),
    *,
    steps: int = 50,
    samples: int = 256,
) -> list[dict[str, float]]:
    """同 init、同数据，换 lr 短跑；只判断数量级是否离谱。"""
    set_seed(config.seed)
    x_train, y_train, _, _ = build_dataset(config, "none")
    n = min(samples, int(x_train.shape[0]))
    n -= n % 2
    if n < 2:
        raise ValueError("samples 至少给 2 条")
    x, y = take_balanced_batch(x_train, y_train, n, seed=config.seed)
    loss_fn = nn.BCEWithLogitsLoss()
    rows: list[dict[str, float]] = []
    for lr in lrs:
        set_seed(config.seed)
        model = build_model_for(config, "none")
        optimizer = make_optimizer(model, lr, "none")
        before = snapshot_params(model)
        initial = initial_loss_tensor(model, x, y, loss_fn)
        result = train_fixed_steps(model, x, y, optimizer, loss_fn, steps=steps, bug="none")
        deltas = layer_deltas(model, before)
        rows.append(
            {
                "lr": lr,
                "first_loss": initial,
                "last_loss": float(result["last_loss"]),
                "grad_norm": total_grad_norm(model),
                "param_delta_max": max(deltas.values() or [0.0]),
            }
        )
    return rows


def activation_grad_report(
    config: TrainConfig,
    bug: str = "none",
) -> dict[str, object]:
    """一个 batch 的前向/反向：首层激活、逐层梯度与参数 delta 读数。"""
    cfg = apply_bug_config(config, bug)
    set_seed(cfg.seed)
    x_train, y_train, _, _ = build_dataset(cfg, bug)
    x, y = take_balanced_batch(x_train, y_train, cfg.batch_size, seed=cfg.seed)
    model = build_model_for(cfg, bug)
    optimizer = make_optimizer(model, cfg.lr, bug)
    loss_fn = nn.BCEWithLogitsLoss()
    before = snapshot_params(model)

    model.train()
    model.zero_grad(set_to_none=True)
    loss = loss_fn(model(x), y)
    if bool(torch.isfinite(loss).item()):
        loss.backward()
        optimizer.step()
    deltas = layer_deltas(model, before)
    delta_values = list(deltas.values()) or [0.0]
    return {
        "loss": float(loss.detach()),
        "batch_label_mean": float(y.mean().item()),
        "activation": first_layer_stats(model, x),
        "grad_norms": layer_grad_norms(model),
        "param_deltas": deltas,
        "param_delta_min": min(delta_values),
        "param_delta_max": max(delta_values),
    }
