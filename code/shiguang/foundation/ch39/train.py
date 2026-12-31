"""第 3 章训练工具：device、AMP、梯度累积、计时与 profiling。

训练步仍是第 2 章的五步；本章只加三件事：
1. AMP：autocast + GradScaler，只在 CUDA 上启用；
2. 梯度累积：loss 除以累积步数，每 K 个微批更新一次；
3. 计时/profiling：warmup、synchronize、中位数。
"""

from __future__ import annotations

import contextlib
import gc
import random
import statistics
import time
from collections.abc import Callable

import numpy as np
import torch
import torch.nn as nn
from torch import Tensor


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


def make_optimizer(
    model: nn.Module,
    name: str = "adam",
    lr: float = 1e-3,
) -> torch.optim.Optimizer:
    """构造优化器；本章只用 Adam/SGD 做吞吐与累积实验。"""
    if name == "adam":
        return torch.optim.Adam(model.parameters(), lr=lr)
    if name == "sgd":
        return torch.optim.SGD(model.parameters(), lr=lr)
    raise ValueError(f"未知 optimizer: {name}")


def amp_enabled(device: torch.device, amp: bool) -> bool:
    """AMP 只在 CUDA 上启用；CPU 上不做假收益。"""
    return bool(amp and device.type == "cuda")


def make_scaler(enabled: bool) -> torch.amp.GradScaler | None:
    """FP16 + GradScaler；BF16 通常不需要 scaler。"""
    return torch.amp.GradScaler("cuda") if enabled else None


def backward_loss(
    model: nn.Module,
    xb: Tensor,
    yb: Tensor,
    loss_fn: nn.Module,
    device: torch.device,
    *,
    enabled: bool,
    scaler: torch.amp.GradScaler | None,
    loss_scale: float = 1.0,
) -> Tensor:
    """前向 + 反向；返回未乘 loss_scale 的 detached loss（不触发同步）。"""
    xb = xb.to(device)
    yb = yb.to(device)
    context = (
        torch.amp.autocast(device_type="cuda", dtype=torch.float16)
        if enabled
        else contextlib.nullcontext()
    )
    with context:
        logits = model(xb)
        loss = loss_fn(logits, yb)
    scaled = loss * loss_scale
    if scaler is not None:
        scaler.scale(scaled).backward()
    else:
        scaled.backward()
    return loss.detach()


def optimizer_step(
    optimizer: torch.optim.Optimizer,
    scaler: torch.amp.GradScaler | None,
) -> None:
    """有 scaler 时先 unscale/step/update；否则普通 step。"""
    if scaler is not None:
        scaler.step(optimizer)
        scaler.update()
    else:
        optimizer.step()


def train_step(
    model: nn.Module,
    xb: Tensor,
    yb: Tensor,
    optimizer: torch.optim.Optimizer,
    loss_fn: nn.Module,
    device: torch.device,
    *,
    amp: bool = False,
    scaler: torch.amp.GradScaler | None = None,
) -> Tensor:
    """一个普通训练步：zero_grad → forward/loss → backward → step。"""
    enabled = amp_enabled(device, amp)
    if enabled and scaler is None:
        scaler = make_scaler(True)
    model.train()
    optimizer.zero_grad(set_to_none=True)
    loss = backward_loss(
        model,
        xb,
        yb,
        loss_fn,
        device,
        enabled=enabled,
        scaler=scaler,
    )
    optimizer_step(optimizer, scaler if enabled else None)
    return loss


def train_accumulated(
    model: nn.Module,
    x: Tensor,
    y: Tensor,
    optimizer: torch.optim.Optimizer,
    loss_fn: nn.Module,
    device: torch.device,
    *,
    batch_size: int = 8,
    accum_steps: int = 4,
    amp: bool = False,
    scaler: torch.amp.GradScaler | None = None,
) -> float:
    """梯度累积：每个微批 loss/accum_steps，每 K 个微批更新一次。

    样本数必须能被 batch_size * accum_steps 整除，保证最后一个 cycle
    完整；本章的 grad-accum 用 256 条，8×4 或 32×1 都整除。
    """
    if batch_size < 1 or accum_steps < 1:
        raise ValueError("batch_size/accum_steps 必须 >= 1")
    n = int(x.shape[0])
    if n % (batch_size * accum_steps) != 0:
        raise ValueError("样本数必须能被 batch_size * accum_steps 整除")

    enabled = amp_enabled(device, amp)
    if enabled and scaler is None:
        scaler = make_scaler(True)
    model.train()
    optimizer.zero_grad(set_to_none=True)

    total_loss = torch.zeros((), device=device)
    for step, start in enumerate(range(0, n, batch_size)):
        xb = x[start : start + batch_size]
        yb = y[start : start + batch_size]
        loss = backward_loss(
            model,
            xb,
            yb,
            loss_fn,
            device,
            enabled=enabled,
            scaler=scaler,
            loss_scale=1.0 / accum_steps,
        )
        total_loss += loss.detach() * int(xb.shape[0])
        if (step + 1) % accum_steps == 0:
            optimizer_step(optimizer, scaler if enabled else None)
            optimizer.zero_grad(set_to_none=True)

    return float((total_loss / n).item())


def accumulated_gradients(
    model: nn.Module,
    x: Tensor,
    y: Tensor,
    loss_fn: nn.Module,
    device: torch.device,
    *,
    batch_size: int = 8,
    accum_steps: int = 4,
    amp: bool = False,
    zero_grad_each_micro: bool = False,
) -> list[Tensor]:
    """只累积梯度、不 step；用于和真实大 batch 的 `.grad` 直接比较。

    `zero_grad_each_micro=True` 是错误对照：每个微批都清零，只剩最后
    一个微批的梯度；正常训练不要打开。
    """
    if batch_size < 1 or accum_steps < 1:
        raise ValueError("batch_size/accum_steps 必须 >= 1")
    n = int(x.shape[0])
    if n % (batch_size * accum_steps) != 0:
        raise ValueError("样本数必须能被 batch_size * accum_steps 整除")

    enabled = amp_enabled(device, amp)
    scaler = make_scaler(enabled)
    model.train()
    model.zero_grad(set_to_none=True)
    for start in range(0, n, batch_size):
        if zero_grad_each_micro:
            model.zero_grad(set_to_none=True)
        xb = x[start : start + batch_size]
        yb = y[start : start + batch_size]
        backward_loss(
            model,
            xb,
            yb,
            loss_fn,
            device,
            enabled=enabled,
            scaler=scaler,
            loss_scale=1.0 / accum_steps,
        )
    return [
        torch.zeros_like(param) if param.grad is None else param.grad.detach().clone()
        for param in model.parameters()
    ]


def cleanup_cuda() -> None:
    """释放 Python 引用并归还缓存；不保证降低历史峰值。"""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def benchmark_config(
    model_factory: Callable[[], nn.Module],
    x: Tensor,
    y: Tensor,
    device: torch.device,
    *,
    batch_size: int,
    steps: int = 20,
    warmup: int = 5,
    amp: bool = False,
    lr: float = 1e-3,
) -> dict[str, object]:
    """测一个配置的 step 时间、吞吐与峰值显存；每个配置用新模型。"""
    if batch_size < 1 or steps < 1 or warmup < 0:
        raise ValueError("batch_size/steps 必须 >= 1，warmup 必须 >= 0")
    if batch_size > x.shape[0]:
        raise ValueError("batch_size 大于样本数")

    enabled = amp_enabled(device, amp)
    model = model_factory().to(device)
    optimizer = make_optimizer(model, "adam", lr)
    loss_fn = nn.BCEWithLogitsLoss()
    scaler = make_scaler(enabled)
    xb = x[:batch_size].to(device)
    yb = y[:batch_size].to(device)

    for _ in range(warmup):
        train_step(model, xb, yb, optimizer, loss_fn, device, amp=enabled, scaler=scaler)
    if device.type == "cuda":
        torch.cuda.synchronize()
        torch.cuda.reset_peak_memory_stats()

    times_ms: list[float] = []
    last_loss: Tensor | None = None
    for _ in range(steps):
        if device.type == "cuda":
            torch.cuda.synchronize()
        start = time.perf_counter()
        last_loss = train_step(
            model, xb, yb, optimizer, loss_fn, device, amp=enabled, scaler=scaler
        )
        if device.type == "cuda":
            torch.cuda.synchronize()
        times_ms.append((time.perf_counter() - start) * 1000.0)

    if last_loss is None:
        raise RuntimeError("steps 必须 >= 1")
    median_ms = statistics.median(times_ms)
    peak_mb = None
    if device.type == "cuda":
        peak_mb = torch.cuda.max_memory_allocated() / 1024**2
    return {
        "device": str(device),
        "batch_size": batch_size,
        "amp": enabled,
        "step_ms": median_ms,
        "samples_per_s": batch_size / (median_ms / 1000.0),
        "peak_mem_mb": peak_mb,
        "loss": float(last_loss.item()),
    }


def profile_config(
    model_factory: Callable[[], nn.Module],
    x: Tensor,
    y: Tensor,
    device: torch.device,
    *,
    batch_size: int = 128,
    steps: int = 5,
    amp: bool = False,
) -> str:
    """用 torch.profiler 跑几步，返回 top-10 表；CPU/GPU 都可用。"""
    if batch_size < 1 or steps < 1:
        raise ValueError("batch_size/steps 必须 >= 1")
    if batch_size > x.shape[0]:
        raise ValueError("batch_size 大于样本数")

    enabled = amp_enabled(device, amp)
    model = model_factory().to(device)
    optimizer = make_optimizer(model, "adam", 1e-3)
    loss_fn = nn.BCEWithLogitsLoss()
    scaler = make_scaler(enabled)
    xb = x[:batch_size].to(device)
    yb = y[:batch_size].to(device)

    activities = [torch.profiler.ProfilerActivity.CPU]
    if device.type == "cuda":
        activities.append(torch.profiler.ProfilerActivity.CUDA)

    train_step(model, xb, yb, optimizer, loss_fn, device, amp=enabled, scaler=scaler)
    with torch.profiler.profile(activities=activities, record_shapes=True) as prof:
        for _ in range(steps):
            train_step(model, xb, yb, optimizer, loss_fn, device, amp=enabled, scaler=scaler)

    sort_by = "self_cuda_time_total" if device.type == "cuda" else "self_cpu_time_total"
    try:
        return prof.key_averages().table(sort_by=sort_by, row_limit=10)
    except (KeyError, AttributeError):
        return prof.key_averages().table(sort_by="self_cpu_time_total", row_limit=10)
