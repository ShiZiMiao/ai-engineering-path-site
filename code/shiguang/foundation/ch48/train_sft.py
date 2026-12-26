"""基础·下第 12 章：transformers + peft 的最小 SFT/LoRA 训练循环。

主路径用 `peft`；`lora.py` 的从零实现只作原理与单测。CPU 可跑 `--smoke`，
L2 建议免费 GPU；QLoRA 另见 README 的 L3 说明。
"""

from __future__ import annotations

import csv
import json
import logging
import math
import random
import shutil
import sys
import time
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any, Sequence

import torch
from torch.utils.data import DataLoader, Dataset

from sft_format import format_prompt, format_response

LOGGER = logging.getLogger(__name__)


@dataclass
class SFTConfig:
    model_id: str = "Qwen/Qwen2.5-0.5B"
    revision: str = "060db6499f32faf8b98477b0a26969ef7d8b9987"
    data_dir: str = "data"
    output_dir: str = "runs/sft_small"
    max_len: int = 256
    batch_size: int = 2
    grad_accum: int = 4
    lr: float = 2e-4
    epochs: int = 2
    max_steps: int = 0
    warmup_ratio: float = 0.05
    seed: int = 2053
    lora_r: int = 8
    lora_alpha: int = 16
    lora_dropout: float = 0.05
    target_modules: tuple[str, ...] = ("q_proj", "v_proj")
    eval_every: int = 50
    log_every: int = 10
    max_new_tokens: int = 64
    num_workers: int = 0
    early_stop_patience: int = 3

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SFTConfig":
        known = {field.name for field in fields(cls)}
        values = {key: value for key, value in data.items() if key in known}
        if "target_modules" in values:
            values["target_modules"] = tuple(values["target_modules"])
        return cls(**values)


def load_config(path: str | Path) -> SFTConfig:
    return SFTConfig.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def set_seed(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def build_labels(
    prompt_ids: Sequence[int],
    response_ids: Sequence[int],
    max_len: int,
    eos_id: int,
) -> tuple[list[int], list[int], list[int]]:
    """prompt 位置标签为 -100；回答 + eos 参与 loss。"""
    if not prompt_ids:
        raise ValueError("prompt_ids 不能为空")
    budget = max_len - len(prompt_ids)
    if budget < 1:
        raise ValueError(f"prompt 长度 {len(prompt_ids)} 已占满 max_len={max_len}")
    response = list(response_ids)[: budget - 1] + [eos_id]
    input_ids = list(prompt_ids) + response
    labels = [-100] * len(prompt_ids) + response
    attention_mask = [1] * len(input_ids)
    return input_ids, labels, attention_mask


class SFTDataset(Dataset):
    def __init__(
        self,
        records: Sequence[dict[str, str]],
        tokenizer: Any,
        max_len: int,
        eos_id: int,
    ):
        self.records = list(records)
        self.tokenizer = tokenizer
        self.max_len = max_len
        self.eos_id = eos_id

    def __len__(self) -> int:
        return len(self.records)

    def __getitem__(self, index: int) -> dict[str, torch.Tensor]:
        record = self.records[index]
        prompt = format_prompt(record)
        response = format_response(record)
        prompt_ids = self.tokenizer(prompt, add_special_tokens=False)["input_ids"]
        response_ids = self.tokenizer(response, add_special_tokens=False)["input_ids"]
        input_ids, labels, attention_mask = build_labels(
            prompt_ids,
            response_ids,
            max_len=self.max_len,
            eos_id=self.eos_id,
        )
        return {
            "input_ids": torch.tensor(input_ids, dtype=torch.long),
            "labels": torch.tensor(labels, dtype=torch.long),
            "attention_mask": torch.tensor(attention_mask, dtype=torch.long),
        }


def collate_batch(batch: Sequence[dict[str, torch.Tensor]], pad_id: int) -> dict[str, torch.Tensor]:
    width = max(int(item["input_ids"].numel()) for item in batch)
    input_ids: list[torch.Tensor] = []
    labels: list[torch.Tensor] = []
    attention_mask: list[torch.Tensor] = []
    for item in batch:
        length = int(item["input_ids"].numel())
        padding = width - length
        input_ids.append(
            torch.cat([item["input_ids"], torch.full((padding,), pad_id, dtype=torch.long)])
        )
        labels.append(torch.cat([item["labels"], torch.full((padding,), -100, dtype=torch.long)]))
        attention_mask.append(
            torch.cat([item["attention_mask"], torch.zeros(padding, dtype=torch.long)])
        )
    return {
        "input_ids": torch.stack(input_ids),
        "labels": torch.stack(labels),
        "attention_mask": torch.stack(attention_mask),
    }


def load_tokenizer_and_model(
    config: SFTConfig,
    device: str | None = None,
) -> tuple[Any, Any, str]:
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:  # pragma: no cover - 环境相关
        raise RuntimeError(
            "需要 transformers/peft：在本目录执行 `python -m pip install -r requirements.txt`"
        ) from exc

    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cuda" and torch.cuda.is_bf16_supported():
        dtype = torch.bfloat16
    elif device == "cuda":
        dtype = torch.float16
    else:
        dtype = torch.float32

    tokenizer = AutoTokenizer.from_pretrained(
        config.model_id,
        revision=config.revision,
        trust_remote_code=False,
    )
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    tokenizer.padding_side = "right"
    model = AutoModelForCausalLM.from_pretrained(
        config.model_id,
        revision=config.revision,
        torch_dtype=dtype,
        trust_remote_code=False,
    )
    model.to(device)
    model.config.use_cache = False
    return tokenizer, model, device


def attach_lora(model: Any, config: SFTConfig) -> Any:
    try:
        from peft import LoraConfig, get_peft_model
    except ImportError as exc:  # pragma: no cover - 环境相关
        raise RuntimeError("需要 peft：`python -m pip install -r requirements.txt`") from exc
    lora_config = LoraConfig(
        r=config.lora_r,
        lora_alpha=config.lora_alpha,
        lora_dropout=config.lora_dropout,
        target_modules=list(config.target_modules),
        bias="none",
        task_type="CAUSAL_LM",
    )
    model = get_peft_model(model, lora_config)
    return model


def evaluate_loss(model: Any, loader: DataLoader, device: str) -> float:
    model.eval()
    total_loss = 0.0
    total_tokens = 0
    with torch.no_grad():
        for batch in loader:
            batch = {key: value.to(device) for key, value in batch.items()}
            output = model(**batch)
            valid = int((batch["labels"] != -100).sum())
            total_loss += float(output.loss) * valid
            total_tokens += valid
    model.train()
    return total_loss / max(total_tokens, 1)


def _append_metrics(
    path: Path,
    step: int,
    epoch: int,
    train_loss: float | None,
    val_loss: float | None,
    lr: float,
) -> None:
    with path.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                step,
                epoch,
                "" if train_loss is None else f"{train_loss:.6f}",
                "" if val_loss is None else f"{val_loss:.6f}",
                f"{lr:.8f}",
            ]
        )


def _save_adapter(model: Any, path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(path)


def choose_adapter(output_path: Path, has_val: bool) -> str:
    """有 val 且 best 存在才选 best；空 val 直接选 last。"""
    return "best" if has_val and (output_path / "best").exists() else "last"


def train_from_config(
    config_path: str | Path,
    data_dir: str | Path | None = None,
    output_dir: str | Path | None = None,
    max_steps: int | None = None,
    device: str | None = None,
    limit: int | None = None,
    smoke: bool = False,
) -> dict[str, Any]:
    config = load_config(config_path)
    if data_dir is not None:
        config.data_dir = str(data_dir)
    if smoke and data_dir is None and Path("data-smoke/train.jsonl").exists():
        config.data_dir = "data-smoke"
    if output_dir is not None:
        config.output_dir = str(output_dir)
    if max_steps is not None:
        config.max_steps = max_steps
    if smoke:
        config.max_steps = max_steps or 20
        config.max_len = min(config.max_len, 128)
        config.batch_size = 1
        config.grad_accum = 1
        config.eval_every = 10
        config.log_every = 5
        config.output_dir = str(output_dir or "runs/smoke")
        if limit is None:
            limit = 64

    set_seed(config.seed)
    data_path = Path(config.data_dir)
    train_records = [
        json.loads(line)
        for line in (data_path / "train.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    val_records = [
        json.loads(line)
        for line in (data_path / "val.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    if limit is not None:
        train_records = train_records[:limit]
        val_records = val_records[: max(1, limit // 4)]
    if not train_records:
        raise ValueError(f"{data_path / 'train.jsonl'} 为空；先跑 prepare")

    tokenizer, model, device = load_tokenizer_and_model(config, device)
    eos_id = tokenizer.eos_token_id
    if eos_id is None:
        raise ValueError("tokenizer 没有 eos_token_id；不能构造 SFT labels")
    pad_id = tokenizer.pad_token_id
    if pad_id is None:
        raise ValueError("tokenizer 没有 pad_token_id；先设置 pad_token")
    model = attach_lora(model, config)
    trainable = [parameter for parameter in model.parameters() if parameter.requires_grad]
    trainable_count = sum(parameter.numel() for parameter in trainable)
    total_count = sum(parameter.numel() for parameter in model.parameters())
    LOGGER.info(
        "model_id=%s revision=%s device=%s trainable=%s total=%s ratio=%.6f",
        config.model_id,
        config.revision,
        device,
        trainable_count,
        total_count,
        trainable_count / total_count,
    )

    train_dataset = SFTDataset(train_records, tokenizer, config.max_len, eos_id)
    val_dataset = SFTDataset(val_records, tokenizer, config.max_len, eos_id)
    train_loader = DataLoader(
        train_dataset,
        batch_size=config.batch_size,
        shuffle=True,
        num_workers=config.num_workers,
        collate_fn=lambda batch: collate_batch(batch, pad_id),
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=config.batch_size,
        shuffle=False,
        num_workers=config.num_workers,
        collate_fn=lambda batch: collate_batch(batch, pad_id),
    )

    steps_per_epoch = max(1, math.ceil(len(train_loader) / config.grad_accum))
    total_steps = config.max_steps or max(1, steps_per_epoch * config.epochs)
    warmup_steps = int(total_steps * config.warmup_ratio)
    optimizer = torch.optim.AdamW(trainable, lr=config.lr)
    try:
        from transformers import get_cosine_schedule_with_warmup
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("需要 transformers 的 scheduler") from exc
    scheduler = get_cosine_schedule_with_warmup(
        optimizer,
        num_warmup_steps=warmup_steps,
        num_training_steps=total_steps,
    )

    output_path = Path(config.output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    for stale in ("best", "adapter", "last"):
        shutil.rmtree(output_path / stale, ignore_errors=True)
    metrics_path = output_path / "metrics.csv"
    metrics_path.write_text("step,epoch,train_loss,val_loss,lr\n", encoding="utf-8")
    has_val = bool(val_records)
    best_val = float("inf")
    bad_evals = 0
    early_stopped = False
    stop_training = False
    global_step = 0
    start = time.time()

    for epoch in range(1, config.epochs + 1):
        model.train()
        running_loss = 0.0
        running_count = 0
        for batch_index, batch in enumerate(train_loader, start=1):
            batch = {key: value.to(device) for key, value in batch.items()}
            output = model(**batch)
            loss = output.loss / config.grad_accum
            loss.backward()
            running_loss += float(output.loss)
            running_count += 1
            should_step = batch_index % config.grad_accum == 0 or batch_index == len(train_loader)
            if not should_step:
                continue
            torch.nn.utils.clip_grad_norm_(trainable, 1.0)
            optimizer.step()
            scheduler.step()
            optimizer.zero_grad(set_to_none=True)
            global_step += 1
            current_lr = scheduler.get_last_lr()[0]
            if global_step % config.log_every == 0:
                average = running_loss / max(running_count, 1)
                LOGGER.info(
                    "step=%s epoch=%s train_loss=%.6f lr=%.8f",
                    global_step,
                    epoch,
                    average,
                    current_lr,
                )
                _append_metrics(metrics_path, global_step, epoch, average, None, current_lr)
                running_loss = 0.0
                running_count = 0
            if has_val and config.eval_every and global_step % config.eval_every == 0:
                val_loss = evaluate_loss(model, val_loader, device)
                LOGGER.info("step=%s val_loss=%.6f", global_step, val_loss)
                _append_metrics(metrics_path, global_step, epoch, None, val_loss, current_lr)
                if val_loss < best_val:
                    best_val = val_loss
                    bad_evals = 0
                    _save_adapter(model, output_path / "best")
                else:
                    bad_evals += 1
                    if config.early_stop_patience and bad_evals >= config.early_stop_patience:
                        early_stopped = True
                        stop_training = True
                        LOGGER.info(
                            "early stop step=%s evals_without_improvement=%s",
                            global_step,
                            bad_evals,
                        )
            if config.max_steps and global_step >= config.max_steps:
                break
            if stop_training:
                break
        if config.max_steps and global_step >= config.max_steps:
            break
        if stop_training:
            break

    _save_adapter(model, output_path / "last")
    selected_adapter = choose_adapter(output_path, has_val)
    if selected_adapter == "best":
        shutil.copytree(output_path / "best", output_path / "adapter")
    else:
        _save_adapter(model, output_path / "adapter")
    tokenizer.save_pretrained(output_path / "tokenizer")
    run = {
        **asdict(config),
        "train_examples": len(train_records),
        "val_examples": len(val_records),
        "trainable_params": trainable_count,
        "total_params": total_count,
        "global_step": global_step,
        "best_val_loss": None if best_val == float("inf") else best_val,
        "selected_adapter": selected_adapter,
        "early_stopped": early_stopped,
        "evals_without_improvement": bad_evals,
        "elapsed_sec": round(time.time() - start, 2),
        "device": device,
        "torch_version": torch.__version__,
        "transformers_version": _version("transformers"),
        "peft_version": _version("peft"),
        "command": " ".join(sys.argv),
    }
    (output_path / "run.json").write_text(
        json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    LOGGER.info(
        "saved adapter=%s selected=%s last=%s run=%s",
        output_path / "adapter",
        selected_adapter,
        output_path / "last",
        output_path / "run.json",
    )
    return run


def _version(module_name: str) -> str:
    try:
        module = __import__(module_name)
    except ImportError:  # pragma: no cover - 环境相关
        return "missing"
    return getattr(module, "__version__", "unknown")
