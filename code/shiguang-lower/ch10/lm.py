"""第 10 章的最小因果语言模型与训练循环。

TinyLM 只是“可调规模的实验装置”，不是 P2 小 GPT：不做 tokenizer 训练、
不做采样、不做数据卡/模型卡。它复用第 8 章已经讲过的 Transformer 块思路，
本章不再展开注意力内部。
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Sequence

import torch
from torch import nn
from torch.nn import functional as F


@dataclass
class TinyLMConfig:
    vocab_size: int
    d_model: int = 64
    n_heads: int = 4
    n_layers: int = 2
    d_ff: int = 256
    max_len: int = 64
    dropout: float = 0.1
    pad_id: int = 0


def sinusoidal_pe(max_len: int, d_model: int) -> torch.Tensor:
    """正弦位置编码；与第 8 章同一思路，本章不重复推导。"""
    position = torch.arange(max_len, dtype=torch.float32).unsqueeze(1)
    div = torch.exp(
        torch.arange(0, d_model, 2, dtype=torch.float32) * (-math.log(10000.0) / d_model)
    )
    pe = torch.zeros(max_len, d_model)
    pe[:, 0::2] = torch.sin(position * div)
    pe[:, 1::2] = torch.cos(position * div)
    return pe


def causal_mask(seq_len: int, device: torch.device | str = "cpu") -> torch.Tensor:
    """True 表示“不能看”；上三角（不含对角线）屏蔽未来。"""
    return torch.triu(
        torch.ones(seq_len, seq_len, dtype=torch.bool, device=device),
        diagonal=1,
    )


class TinyLM(nn.Module):
    """embedding + 位置编码 + N 个 pre-LN Transformer 块 + LM head。"""

    def __init__(self, config: TinyLMConfig) -> None:
        super().__init__()
        self.config = config
        self.embed = nn.Embedding(config.vocab_size, config.d_model)
        self.register_buffer(
            "pe",
            sinusoidal_pe(config.max_len, config.d_model),
            persistent=False,
        )
        layer = nn.TransformerEncoderLayer(
            d_model=config.d_model,
            nhead=config.n_heads,
            dim_feedforward=config.d_ff,
            dropout=config.dropout,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.encoder = nn.TransformerEncoder(
            layer,
            num_layers=config.n_layers,
            enable_nested_tensor=False,
        )
        self.ln_f = nn.LayerNorm(config.d_model)
        self.head = nn.Linear(config.d_model, config.vocab_size)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        seq_len = ids.shape[1]
        if seq_len > self.config.max_len:
            raise ValueError(f"序列长度 {seq_len} 超过 max_len={self.config.max_len}")
        x = self.embed(ids) + self.pe[:seq_len].unsqueeze(0)
        x = self.encoder(x, mask=causal_mask(seq_len, ids.device))
        return self.head(self.ln_f(x))


def count_parameters(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)


def lm_loss(logits: torch.Tensor, targets: torch.Tensor, pad_id: int = 0) -> torch.Tensor:
    """逐 token 交叉熵；pad 位置不参与。logits 形状 (B,T,V)。"""
    return F.cross_entropy(
        logits.reshape(-1, logits.shape[-1]),
        targets.reshape(-1),
        ignore_index=pad_id,
    )


def perplexity(loss: float | torch.Tensor) -> float:
    """困惑度 = exp(平均交叉熵)；本章统一用自然对数。"""
    value = float(loss)
    if value > 700:
        return float("inf")
    return math.exp(value)


def sample_batch(
    flat_ids: Sequence[int] | torch.Tensor,
    batch_size: int,
    seq_len: int,
    generator: torch.Generator,
) -> tuple[torch.Tensor, torch.Tensor]:
    """从一条长序列里随机取窗口；输入与目标错一位。"""
    flat = torch.as_tensor(flat_ids, dtype=torch.long)
    if flat.numel() < seq_len + 1:
        raise ValueError("序列太短，无法切出 (seq_len + 1) 个 token")
    starts = torch.randint(
        0,
        flat.numel() - seq_len,
        (batch_size,),
        generator=generator,
    )
    offsets = torch.arange(seq_len)
    inputs = flat[starts[:, None] + offsets]
    targets = flat[starts[:, None] + offsets + 1]
    return inputs, targets


def evaluate_lm(
    model: nn.Module,
    flat_ids: Sequence[int] | torch.Tensor,
    seq_len: int,
    batch_size: int = 32,
    n_batches: int = 8,
    device: torch.device | str = "cpu",
    seed: int = 999,
) -> float:
    """用固定 seed 抽固定窗口，保证不同模型拿到同一批验证窗口。"""
    was_training = model.training
    model.eval()
    generator = torch.Generator().manual_seed(seed)
    total = 0.0
    with torch.no_grad():
        for _ in range(n_batches):
            inputs, targets = sample_batch(flat_ids, batch_size, seq_len, generator)
            logits = model(inputs.to(device))
            total += float(lm_loss(logits, targets.to(device)).item())
    model.train(was_training)
    return total / max(n_batches, 1)


def train_lm(
    model: nn.Module,
    train_ids: Sequence[int] | torch.Tensor,
    val_ids: Sequence[int] | torch.Tensor,
    steps: int = 300,
    batch_size: int = 32,
    seq_len: int = 48,
    lr: float = 3e-4,
    weight_decay: float = 0.01,
    eval_every: int = 100,
    seed: int = 2024,
    device: torch.device | str = "cpu",
    log: Callable[[str], None] | None = print,
) -> list[dict[str, float]]:
    """固定步数训练；每 eval_every 步记一次 train/val loss。"""
    torch.manual_seed(seed)
    model.to(device)
    model.train()
    train_tensor = torch.as_tensor(train_ids, dtype=torch.long)
    val_tensor = torch.as_tensor(val_ids, dtype=torch.long)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=steps)
    generator = torch.Generator().manual_seed(seed)
    history: list[dict[str, float]] = []

    for step in range(1, steps + 1):
        inputs, targets = sample_batch(train_tensor, batch_size, seq_len, generator)
        optimizer.zero_grad(set_to_none=True)
        logits = model(inputs.to(device))
        loss = lm_loss(logits, targets.to(device), pad_id=model.config.pad_id)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        scheduler.step()

        if step % eval_every == 0 or step == steps:
            val_loss = evaluate_lm(
                model,
                val_tensor,
                seq_len=seq_len,
                batch_size=batch_size,
                device=device,
                seed=seed + 1,
            )
            record = {
                "step": float(step),
                "train_loss": float(loss.item()),
                "val_loss": val_loss,
                "val_ppl": perplexity(val_loss),
                "lr": float(scheduler.get_last_lr()[0]),
            }
            history.append(record)
            if log is not None:
                log(
                    f"step={step:4d} train={record['train_loss']:.4f} "
                    f"val={record['val_loss']:.4f} ppl={record['val_ppl']:.2f} "
                    f"lr={record['lr']:.2e}"
                )
    return history


def training_flops(parameters: int, tokens: int) -> float:
    """粗略估算：前向 + 反向约 6 × 参数 × token 数；不含注意力二次项。"""
    return 6.0 * parameters * tokens
