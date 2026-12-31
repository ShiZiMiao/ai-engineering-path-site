"""Train the tiny conditional denoiser with an epsilon-prediction loss."""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch.nn import functional as F

from config import (
    ARTIFACTS_DIR,
    BACKGROUNDS,
    CATEGORIES,
    COLORS,
    DIFFUSION,
    MODEL,
    RESULTS_DIR,
    SEEDS,
    TRAIN,
)
from data import load_split_arrays
from diffusion import make_schedule, q_sample
from model import SmallDenoiser, count_parameters


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_history(path: Path, history: list[dict[str, float | int]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["epoch", "train_loss", "val_loss"])
        writer.writeheader()
        writer.writerows(history)


def _plot_history(path: Path, history: list[dict[str, float | int]]) -> None:
    import matplotlib.pyplot as plt

    epochs = [row["epoch"] for row in history]
    train_loss = [row["train_loss"] for row in history]
    val_loss = [row["val_loss"] for row in history]
    fig, axis = plt.subplots(figsize=(5.0, 3.0))
    axis.plot(epochs, train_loss, marker="o", markersize=2, label="train")
    axis.plot(epochs, val_loss, marker="s", markersize=2, label="val")
    axis.set_xlabel("epoch")
    axis.set_ylabel("noise MSE")
    axis.legend()
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _tensor_split(data_dir: Path, split: str) -> tuple[torch.Tensor, torch.Tensor]:
    split_data = load_split_arrays(data_dir, split)
    images = torch.from_numpy(split_data["images"]).permute(0, 3, 1, 2).float()
    conditions = torch.tensor(split_data["pairs"], dtype=torch.long)
    return images, conditions


def _loss(
    model: torch.nn.Module,
    images: torch.Tensor,
    conditions: torch.Tensor,
    schedule: dict[str, torch.Tensor],
    batch_size: int,
    generator: torch.Generator,
) -> float:
    model.eval()
    total = 0.0
    count = 0
    with torch.no_grad():
        for start in range(0, images.shape[0], batch_size):
            x0 = images[start : start + batch_size]
            cond = conditions[start : start + batch_size]
            timesteps = torch.randint(
                0, len(schedule["betas"]), (x0.shape[0],), generator=generator
            )
            noise = torch.randn(x0.shape, generator=generator)
            x_t = q_sample(x0, timesteps, noise, schedule)
            prediction = model(x_t, timesteps, cond)
            total += float(F.mse_loss(prediction, noise).item()) * x0.shape[0]
            count += x0.shape[0]
    return total / max(count, 1)


def train_diffusion(
    data_dir: Path,
    seed: int = SEEDS["train"][0],
    epochs: int = TRAIN["epochs"],
    batch_size: int = TRAIN["batch_size"],
    lr: float = TRAIN["lr"],
    cond_dropout: float = TRAIN["cond_dropout"],
    all_null: bool = False,
    max_steps: int | None = None,
    out_dir: Path = ARTIFACTS_DIR,
    results_dir: Path = RESULTS_DIR,
) -> dict[str, Any]:
    """Train one epsilon-prediction model; select by val loss.

    ``all_null=True`` is the L1 unconditional path: train and val conditions
    all point to the null index. The default is the L2 conditional path.
    """
    started = time.perf_counter()
    torch.manual_seed(seed)
    np.random.seed(seed)
    out_dir = Path(out_dir)
    results_dir = Path(results_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    train_images, train_conditions = _tensor_split(data_dir, "train")
    val_images, val_conditions = _tensor_split(data_dir, "val")
    timesteps = int(DIFFUSION["timesteps"])
    schedule = make_schedule(
        timesteps=timesteps,
        beta_start=float(DIFFUSION["beta_start"]),
        beta_end=float(DIFFUSION["beta_end"]),
    )
    model = SmallDenoiser(
        base_channels=int(MODEL["base_channels"]),
        emb_dim=int(MODEL["emb_dim"]),
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
    generator = torch.Generator().manual_seed(seed)
    val_generator = torch.Generator().manual_seed(seed + 1)
    null_index = model.condition.null_index
    if all_null:
        null = torch.tensor(null_index, dtype=torch.long)
        train_conditions = null.expand(train_conditions.shape[0], 3)
        val_conditions = null.expand(val_conditions.shape[0], 3)
    best_val = float("inf")
    best_state: dict[str, torch.Tensor] | None = None
    history: list[dict[str, float | int]] = []
    step = 0
    for epoch in range(1, epochs + 1):
        model.train()
        order = torch.randperm(train_images.shape[0], generator=generator)
        epoch_loss = 0.0
        epoch_images = 0
        for start in range(0, train_images.shape[0], batch_size):
            indices = order[start : start + batch_size]
            x0 = train_images[indices]
            cond = train_conditions[indices].clone()
            drop = torch.rand(cond.shape[0], generator=generator) < cond_dropout
            if bool(drop.any()):
                null = torch.tensor(null_index, dtype=torch.long).expand(int(drop.sum()), 3)
                cond[drop] = null
            timestep = torch.randint(0, timesteps, (x0.shape[0],), generator=generator)
            noise = torch.randn(x0.shape, generator=generator)
            x_t = q_sample(x0, timestep, noise, schedule)
            prediction = model(x_t, timestep, cond)
            loss = F.mse_loss(prediction, noise)
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            epoch_loss += float(loss.item()) * x0.shape[0]
            epoch_images += x0.shape[0]
            step += 1
            if max_steps is not None and step >= max_steps:
                break
        val_loss = _loss(model, val_images, val_conditions, schedule, batch_size, val_generator)
        history.append(
            {
                "epoch": epoch,
                "train_loss": epoch_loss / max(epoch_images, 1),
                "val_loss": val_loss,
            }
        )
        if val_loss < best_val:
            best_val = val_loss
            best_state = {
                name: value.detach().clone() for name, value in model.state_dict().items()
            }
        if max_steps is not None and step >= max_steps:
            break
    elapsed = time.perf_counter() - started
    history_path = results_dir / "train_history.csv"
    curve_path = results_dir / "loss_curve.png"
    _write_history(history_path, history)
    _plot_history(curve_path, history)
    checkpoint = {
        "model": best_state if best_state is not None else model.state_dict(),
        "model_config": {
            "base_channels": int(MODEL["base_channels"]),
            "emb_dim": int(MODEL["emb_dim"]),
        },
        "diffusion": {
            "timesteps": timesteps,
            "beta_start": float(DIFFUSION["beta_start"]),
            "beta_end": float(DIFFUSION["beta_end"]),
        },
        "labels": {
            "categories": CATEGORIES,
            "colors": COLORS,
            "backgrounds": BACKGROUNDS,
        },
        "seed": seed,
        "epochs": epochs,
        "steps": step,
        "val_loss": best_val,
        "history": history,
        "all_null": all_null,
    }
    torch.save(checkpoint, out_dir / "model.pt")
    summary = {
        "seed": seed,
        "epochs": epochs,
        "steps": step,
        "train_seconds": elapsed,
        "val_loss": best_val,
        "final_val_loss": history[-1]["val_loss"] if history else best_val,
        "parameters": count_parameters(model),
        "timesteps": timesteps,
        "batch_size": batch_size,
        "lr": lr,
        "cond_dropout": cond_dropout,
        "all_null": all_null,
        "data_dir": str(data_dir),
        "history_path": str(history_path),
        "loss_curve_path": str(curve_path),
        "history": history,
    }
    _write_json(results_dir / "train.json", summary)
    return summary


def load_model(
    checkpoint_path: Path,
    device: str | torch.device = "cpu",
    allow_all_null: bool = False,
) -> tuple[SmallDenoiser, dict[str, Any]]:
    """Load a saved denoiser and its config.

    By default, an L1 all-null checkpoint is rejected: ``cond``/``eval``/``cost``
    must not silently treat it as a conditional full-run model.
    """
    device = torch.device(device)
    checkpoint = torch.load(checkpoint_path, map_location=device, weights_only=False)
    if checkpoint.get("all_null") and not allow_all_null:
        raise ValueError(
            "checkpoint is an L1 all-null model; run full train first; "
            "for L1 sampling use: python main.py sample --run-name l1"
        )
    model = SmallDenoiser(**checkpoint["model_config"])
    model.load_state_dict(checkpoint["model"])
    model.to(device)
    model.eval()
    return model, checkpoint
