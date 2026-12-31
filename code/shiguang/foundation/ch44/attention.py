"""第 8 章核心：缩放点积注意力、多头自注意力、mask 与位置编码。

所有实现都用手写张量运算，主线不调用框架的注意力层；这样形状、缩放与
mask 的每一步都可见。mask 的统一语义是 True = 可见（允许 attend）。
"""

from __future__ import annotations

import math

import torch
from torch import nn


def scaled_dot_product_attention(
    q: torch.Tensor,
    k: torch.Tensor,
    v: torch.Tensor,
    mask: torch.Tensor | None = None,
    scale: bool = True,
) -> tuple[torch.Tensor, torch.Tensor]:
    """单头注意力：softmax(QK^T / sqrt(d_k)) V。

    q/k/v 形状为 (..., T_q, d_k) / (..., T_k, d_k) / (..., T_k, d_v)；
    mask 必须能广播到 scores (... , T_q, T_k)，True 表示该 key 可见。
    返回 (output, weights)，weights 的最后一维是每个 query 的 key 分布。
    """
    d_k = q.size(-1)
    scores = q @ k.transpose(-2, -1)
    if scale:
        scores = scores / math.sqrt(d_k)

    if mask is not None:
        mask = mask.to(torch.bool)
        if mask.dim() == scores.dim() - 1:
            mask = mask.unsqueeze(-3)
        scores = scores.masked_fill(~mask, float("-inf"))
        all_masked = ~mask.any(dim=-1, keepdim=True)
        scores = torch.where(all_masked, torch.zeros_like(scores), scores)

    weights = torch.softmax(scores, dim=-1)
    if mask is not None:
        weights = torch.where(all_masked, torch.zeros_like(weights), weights)
    output = weights @ v

    return output, weights


def sinusoidal_positional_encoding(
    max_len: int,
    d_model: int,
    device: torch.device | None = None,
) -> torch.Tensor:
    """正弦位置编码：偶数维 sin，奇数维 cos；返回 (max_len, d_model)。"""
    if d_model % 2 != 0:
        raise ValueError("d_model 必须是偶数，才能按 sin/cos 成对填满")

    position = torch.arange(max_len, device=device, dtype=torch.float32).unsqueeze(1)
    div_term = torch.exp(
        torch.arange(0, d_model, 2, device=device, dtype=torch.float32)
        * (-math.log(10000.0) / d_model)
    )
    pe = torch.zeros(max_len, d_model, device=device, dtype=torch.float32)
    pe[:, 0::2] = torch.sin(position * div_term)
    pe[:, 1::2] = torch.cos(position * div_term)
    return pe


def causal_mask(length: int, device: torch.device | None = None) -> torch.Tensor:
    """下三角为 True：位置 i 只能看见 <= i 的 key。"""
    return torch.tril(torch.ones(length, length, dtype=torch.bool, device=device))


def padding_mask(lengths: torch.Tensor, max_len: int | None = None) -> torch.Tensor:
    """由 lengths 生成 (B,T) 的 key mask；True 是真实 token。"""
    if max_len is None:
        max_len = int(lengths.max().item())
    positions = torch.arange(max_len, device=lengths.device).unsqueeze(0)
    return positions < lengths.unsqueeze(1)


def combine_masks(key_mask: torch.Tensor, causal: torch.Tensor) -> torch.Tensor:
    """把 (B,T) 的 padding mask 与 (T,T) 的 causal mask 合成 (B,T,T)。"""
    return key_mask[:, None, :] & causal[None, :, :]


class MultiHeadSelfAttention(nn.Module):
    """手写多头自注意力：拆头、每个头做缩放点积、拼接、过 W_O。"""

    def __init__(
        self,
        d_model: int = 64,
        n_heads: int = 4,
        dropout: float = 0.0,
        bias: bool = False,
    ) -> None:
        super().__init__()
        if d_model % n_heads != 0:
            raise ValueError("d_model 必须能被 n_heads 整除")
        self.d_model = d_model
        self.n_heads = n_heads
        self.d_head = d_model // n_heads
        self.w_q = nn.Linear(d_model, d_model, bias=bias)
        self.w_k = nn.Linear(d_model, d_model, bias=bias)
        self.w_v = nn.Linear(d_model, d_model, bias=bias)
        self.w_o = nn.Linear(d_model, d_model, bias=bias)
        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        mask: torch.Tensor | None = None,
        use_scale: bool = True,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """x 形状 (B,T,d_model)；mask 形状 (B,T,T) 或 (B,1,T,T)。"""
        batch, length, _ = x.shape
        q = self.w_q(x).reshape(batch, length, self.n_heads, self.d_head)
        k = self.w_k(x).reshape(batch, length, self.n_heads, self.d_head)
        v = self.w_v(x).reshape(batch, length, self.n_heads, self.d_head)
        q = q.transpose(1, 2)
        k = k.transpose(1, 2)
        v = v.transpose(1, 2)

        if mask is not None and mask.dim() == 3:
            mask = mask.unsqueeze(1)

        out, weights = scaled_dot_product_attention(q, k, v, mask, scale=use_scale)
        out = out.transpose(1, 2).reshape(batch, length, self.d_model)
        return self.dropout(self.w_o(out)), weights
