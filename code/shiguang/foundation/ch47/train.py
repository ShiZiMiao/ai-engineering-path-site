"""第 11 章：训练循环、评估、checkpoint 与运行记录。"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import platform
import random
import time
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

import tokenizers
import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.data import DataLoader, TensorDataset

from model import GPT, GPTConfig, count_parameters, lm_loss


@dataclass
class TrainConfig:
    batch_size: int = 16
    steps: int = 800
    lr: float = 3e-4
    weight_decay: float = 0.1
    warmup_steps: int = 100
    grad_clip: float = 1.0
    eval_every: int = 50
    log_every: int = 10
    seed: int = 42


def load_split(path: str | Path) -> dict[str, torch.Tensor]:
    payload = torch.load(path, map_location="cpu")
    return {"inputs": payload["inputs"].long(), "targets": payload["targets"].long()}


def save_split(path: str | Path, inputs: torch.Tensor, targets: torch.Tensor) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"inputs": inputs.long(), "targets": targets.long()}, path)


def make_loader(
    inputs: torch.Tensor, targets: torch.Tensor, batch_size: int, seed: int
) -> DataLoader:
    dataset = TensorDataset(inputs, targets)
    generator = torch.Generator().manual_seed(seed)
    return DataLoader(dataset, batch_size=batch_size, shuffle=True, generator=generator)


def lr_at(step: int, base_lr: float, warmup_steps: int, total_steps: int) -> float:
    if warmup_steps > 0 and step < warmup_steps:
        return base_lr * (step + 1) / warmup_steps
    progress = (step - warmup_steps) / max(1, total_steps - warmup_steps)
    progress = min(max(progress, 0.0), 1.0)
    return base_lr * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * progress)))


@torch.no_grad()
def evaluate_loss(
    model: nn.Module,
    inputs: torch.Tensor,
    targets: torch.Tensor,
    batch_size: int,
    device: torch.device,
    pad_id: int,
) -> tuple[float, float]:
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    for start in range(0, inputs.shape[0], batch_size):
        input_batch = inputs[start : start + batch_size].to(device)
        target_batch = targets[start : start + batch_size].to(device)
        logits = model(input_batch)
        loss_sum = F.cross_entropy(
            logits.reshape(-1, logits.shape[-1]),
            target_batch.reshape(-1),
            ignore_index=pad_id,
            reduction="sum",
        )
        total_loss += float(loss_sum)
        total_tokens += int((target_batch != pad_id).sum())
    if total_tokens == 0:
        raise ValueError("评估集没有有效 token")
    loss = total_loss / total_tokens
    return loss, math.exp(min(loss, 700.0))


def save_checkpoint(
    path: str | Path,
    model: nn.Module,
    model_config: GPTConfig,
    train_config: TrainConfig,
    step: int,
    best_val: float,
    tokenizer_path: str,
    data_seed: int,
) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model": model.state_dict(),
            "model_config": asdict(model_config),
            "train_config": asdict(train_config),
            "step": step,
            "best_val": best_val,
            "tokenizer_path": tokenizer_path,
            "data_seed": data_seed,
        },
        path,
    )


def load_checkpoint(path: str | Path, device: torch.device) -> tuple[GPT, dict]:
    payload = torch.load(path, map_location=device, weights_only=False)
    model_config = GPTConfig(**payload["model_config"])
    model = GPT(model_config).to(device)
    model.load_state_dict(payload["model"])
    return model, payload


def file_sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    digest.update(Path(path).read_bytes())
    return digest.hexdigest()


def tensor_sha256(tensor: torch.Tensor) -> str:
    return hashlib.sha256(tensor.detach().cpu().numpy().tobytes()).hexdigest()


def train_model(
    model_config: GPTConfig,
    train_config: TrainConfig,
    data: dict[str, torch.Tensor | int],
    tokenizer_path: str,
    run_dir: str | Path,
    *,
    device: str = "cpu",
    data_seed: int = 2041,
    run_id: str | None = None,
    command: str = "python main.py train",
    config_path: str | None = None,
    data_dir: str | None = None,
) -> dict[str, object]:
    torch.manual_seed(train_config.seed)
    random.seed(train_config.seed)
    torch.set_num_threads(max(1, min(8, os.cpu_count() or 1)))
    run_id = run_id or datetime.now().strftime("%Y%m%d-%H%M%S")
    run_path = Path(run_dir) / run_id
    run_path.mkdir(parents=True, exist_ok=True)
    device_obj = torch.device(device)

    model = GPT(model_config).to(device_obj)
    params = count_parameters(model)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=train_config.lr, weight_decay=train_config.weight_decay
    )
    loader = make_loader(
        data["train_inputs"], data["train_targets"], train_config.batch_size, train_config.seed
    )
    iterator: Iterator = iter(loader)
    pad_id = int(data["pad_id"])
    metrics: list[dict[str, float]] = []
    best_val = float("inf")
    best_path = run_path / "model.pt"
    last_train = float("nan")
    last_val = float("nan")
    last_ppl = float("nan")
    last_grad_norm = float("nan")
    start_time = time.perf_counter()
    metrics_path = run_path / "metrics.csv"

    with metrics_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            ["step", "train_loss", "val_loss", "val_ppl", "lr", "grad_norm", "elapsed_s"]
        )
        for step in range(1, train_config.steps + 1):
            try:
                input_batch, target_batch = next(iterator)
            except StopIteration:
                iterator = iter(loader)
                input_batch, target_batch = next(iterator)
            input_batch = input_batch.to(device_obj)
            target_batch = target_batch.to(device_obj)
            model.train()
            optimizer.zero_grad(set_to_none=True)
            logits = model(input_batch)
            loss = lm_loss(logits, target_batch, ignore_index=pad_id)
            loss.backward()
            max_norm = train_config.grad_clip if train_config.grad_clip > 0 else float("inf")
            last_grad_norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm))
            lr = lr_at(step - 1, train_config.lr, train_config.warmup_steps, train_config.steps)
            for group in optimizer.param_groups:
                group["lr"] = lr
            optimizer.step()
            last_train = float(loss)
            if step % train_config.log_every == 0 or step == 1:
                print(
                    f"step={step:4d} train={last_train:.4f} "
                    f"lr={lr:.2e} grad_norm={last_grad_norm:.3f}"
                )

            if step % train_config.eval_every == 0 or step == train_config.steps:
                last_val, last_ppl = evaluate_loss(
                    model,
                    data["val_inputs"],
                    data["val_targets"],
                    train_config.batch_size,
                    device_obj,
                    pad_id,
                )
                elapsed = time.perf_counter() - start_time
                metrics.append(
                    {
                        "step": float(step),
                        "train_loss": last_train,
                        "val_loss": last_val,
                        "val_ppl": last_ppl,
                        "lr": lr,
                        "grad_norm": last_grad_norm,
                        "elapsed_s": elapsed,
                    }
                )
                writer.writerow(
                    [
                        step,
                        f"{last_train:.6f}",
                        f"{last_val:.6f}",
                        f"{last_ppl:.4f}",
                        f"{lr:.8f}",
                        f"{last_grad_norm:.4f}",
                        f"{elapsed:.2f}",
                    ]
                )
                print(f"eval step={step:4d} val={last_val:.4f} ppl={last_ppl:.2f}")
                if last_val < best_val:
                    best_val = last_val
                    save_checkpoint(
                        best_path,
                        model,
                        model_config,
                        train_config,
                        step,
                        best_val,
                        tokenizer_path,
                        data_seed,
                    )

    duration = time.perf_counter() - start_time
    run = {
        "run_id": run_id,
        "date": datetime.now().isoformat(timespec="seconds"),
        "command": command,
        "seed": train_config.seed,
        "data_seed": data_seed,
        "config_path": config_path,
        "config_sha256": file_sha256(config_path) if config_path else None,
        "data_dir": data_dir,
        "data_sha256": tensor_sha256(data["train_inputs"]),
        "stats_sha256": (
            file_sha256(Path(data_dir) / "stats.json")
            if data_dir and (Path(data_dir) / "stats.json").exists()
            else None
        ),
        "git_commit": os.environ.get("GIT_COMMIT", "未记录"),
        "model_config": asdict(model_config),
        "train_config": asdict(train_config),
        "params": params,
        "train_sequences": int(data["train_inputs"].shape[0]),
        "train_positions": int(data["train_inputs"].numel()),
        "train_non_pad_tokens": int((data["train_inputs"] != pad_id).sum()),
        "tokens_read": int(
            train_config.steps * train_config.batch_size * data["train_inputs"].shape[1]
        ),
        "seq_len": int(data["train_inputs"].shape[1]),
        "device": str(device_obj),
        "duration_s": round(duration, 2),
        "train_loss": last_train,
        "val_loss": last_val,
        "val_ppl": last_ppl,
        "grad_norm": last_grad_norm,
        "checkpoint": str(best_path),
        "tokenizer": tokenizer_path,
        "environment": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "tokenizers": tokenizers.__version__,
            "platform": platform.platform(),
        },
        "metrics": metrics,
        "notes": "本机读数；跨机器/不同 BLAS 只保证趋势，不保证逐位一致。",
    }
    (run_path / "run.json").write_text(
        json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return run


def evaluate_run(
    model: GPT,
    data: dict[str, torch.Tensor | int],
    batch_size: int,
    device: torch.device,
    pad_id: int,
    include_test: bool = True,
) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    splits = ("train", "val", "test") if include_test else ("train", "val")
    for split in splits:
        loss, ppl = evaluate_loss(
            model,
            data[f"{split}_inputs"],
            data[f"{split}_targets"],
            batch_size,
            device,
            pad_id,
        )
        out[split] = {"loss": loss, "ppl": ppl}
    return out
