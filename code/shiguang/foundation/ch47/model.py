"""第 11 章：可调规模的 decoder-only 小 GPT。

结构复用第 8 章讲过的 Transformer 块（pre-LN、causal mask、残差、FFN），
本章不重讲注意力内部，只把它组装成能训练/采样的语言模型。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import torch
from torch import nn
from torch.nn import functional as F


@dataclass
class GPTConfig:
    vocab_size: int
    d_model: int = 352
    n_heads: int = 8
    n_layers: int = 6
    d_ff: int = 1408
    max_len: int = 128
    dropout: float = 0.1
    tie_weights: bool = True
    pos_emb: str = "learned"


def causal_mask(seq_len: int, device: torch.device | str = "cpu") -> torch.Tensor:
    """True 表示允许看；下三角（含对角线）为 True。"""
    return torch.tril(torch.ones(seq_len, seq_len, dtype=torch.bool, device=device))


def sinusoidal_pe(max_len: int, d_model: int) -> torch.Tensor:
    position = torch.arange(max_len, dtype=torch.float32).unsqueeze(1)
    div = torch.exp(
        torch.arange(0, d_model, 2, dtype=torch.float32) * (-math.log(10000.0) / d_model)
    )
    pe = torch.zeros(max_len, d_model)
    pe[:, 0::2] = torch.sin(position * div)
    pe[:, 1::2] = torch.cos(position * div)
    return pe


class CausalSelfAttention(nn.Module):
    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        if config.d_model % config.n_heads != 0:
            raise ValueError("d_model 必须能被 n_heads 整除")
        self.n_heads = config.n_heads
        self.head_dim = config.d_model // config.n_heads
        self.qkv = nn.Linear(config.d_model, 3 * config.d_model, bias=False)
        self.proj = nn.Linear(config.d_model, config.d_model, bias=False)
        self.attn_dropout = nn.Dropout(config.dropout)
        self.resid_dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, seq_len, channels = x.shape
        q, k, v = self.qkv(x).split(channels, dim=-1)
        shape = (batch, seq_len, self.n_heads, self.head_dim)
        q = q.view(shape).transpose(1, 2)
        k = k.view(shape).transpose(1, 2)
        v = v.view(shape).transpose(1, 2)
        att = (q @ k.transpose(-2, -1)) / math.sqrt(self.head_dim)
        allow = causal_mask(seq_len, x.device)
        att = att.masked_fill(~allow, float("-inf"))
        att = F.softmax(att, dim=-1)
        att = self.attn_dropout(att)
        y = (att @ v).transpose(1, 2).contiguous().view(batch, seq_len, channels)
        return self.resid_dropout(self.proj(y))


class MLP(nn.Module):
    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.fc = nn.Linear(config.d_model, config.d_ff)
        self.proj = nn.Linear(config.d_ff, config.d_model)
        self.dropout = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.dropout(self.proj(F.gelu(self.fc(x))))


class Block(nn.Module):
    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.ln1 = nn.LayerNorm(config.d_model)
        self.attn = CausalSelfAttention(config)
        self.ln2 = nn.LayerNorm(config.d_model)
        self.mlp = MLP(config)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.ln1(x))
        return x + self.mlp(self.ln2(x))


class GPT(nn.Module):
    def __init__(self, config: GPTConfig) -> None:
        super().__init__()
        self.config = config
        self.tok_emb = nn.Embedding(config.vocab_size, config.d_model)
        if config.pos_emb == "learned":
            self.pos_emb = nn.Embedding(config.max_len, config.d_model)
        elif config.pos_emb == "sinusoidal":
            self.register_buffer(
                "pos_pe", sinusoidal_pe(config.max_len, config.d_model), persistent=False
            )
            self.pos_emb = None
        else:
            raise ValueError("pos_emb 只支持 learned / sinusoidal")
        self.blocks = nn.ModuleList([Block(config) for _ in range(config.n_layers)])
        self.ln_f = nn.LayerNorm(config.d_model)
        self.head = nn.Linear(config.d_model, config.vocab_size, bias=False)
        if config.tie_weights:
            self.head.weight = self.tok_emb.weight
        self.apply(self._init_weights)

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if isinstance(module, nn.Linear) and module.bias is not None:
                nn.init.zeros_(module.bias)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        _, seq_len = ids.shape
        if seq_len > self.config.max_len:
            raise ValueError(f"序列长度 {seq_len} 超过 max_len={self.config.max_len}")
        x = self.tok_emb(ids)
        positions = torch.arange(seq_len, device=ids.device)
        if self.pos_emb is not None:
            x = x + self.pos_emb(positions)
        else:
            x = x + self.pos_pe[:seq_len].unsqueeze(0)
        for block in self.blocks:
            x = block(x)
        return self.head(self.ln_f(x))


def count_parameters(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)


def lm_loss(logits: torch.Tensor, targets: torch.Tensor, ignore_index: int = 0) -> torch.Tensor:
    return F.cross_entropy(
        logits.reshape(-1, logits.shape[-1]),
        targets.reshape(-1),
        ignore_index=ignore_index,
    )


def parameter_breakdown(config: GPTConfig) -> dict[str, int]:
    """用于正文/模型卡的参数账；不依赖实例化。"""
    embed = config.vocab_size * config.d_model
    pos = config.max_len * config.d_model if config.pos_emb == "learned" else 0
    per_block = (
        4 * config.d_model * config.d_model
        + 2 * config.d_model * config.d_ff
        + 4 * config.d_model  # 两个 LayerNorm 的 weight+bias
        + config.d_ff
        + config.d_model  # MLP 两个 Linear 的 bias
    )
    return {
        "token_embedding": embed,
        "position": pos,
        "per_block": per_block,
        "blocks": per_block * config.n_layers,
        "final_norm": 2 * config.d_model,
        "total": embed + pos + per_block * config.n_layers + 2 * config.d_model,
    }
