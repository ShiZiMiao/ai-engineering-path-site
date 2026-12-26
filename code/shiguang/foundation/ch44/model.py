"""第 8 章模型：pre-LN Transformer 块与三分类器。"""

from __future__ import annotations

import torch
from torch import nn

from attention import (
    MultiHeadSelfAttention,
    causal_mask,
    combine_masks,
    padding_mask,
    sinusoidal_positional_encoding,
)


class TransformerBlock(nn.Module):
    """pre-LN 块：先 LN，再过子层，最后残差相加。"""

    def __init__(
        self,
        d_model: int = 64,
        n_heads: int = 4,
        d_ff: int = 256,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.ln1 = nn.LayerNorm(d_model)
        self.attn = MultiHeadSelfAttention(d_model, n_heads, dropout)
        self.ln2 = nn.LayerNorm(d_model)
        self.ffn = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(d_ff, d_model),
        )
        self.dropout = nn.Dropout(dropout)

    def forward(
        self,
        x: torch.Tensor,
        mask: torch.Tensor | None = None,
        use_scale: bool = True,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        h, weights = self.attn(self.ln1(x), mask, use_scale=use_scale)
        x = x + self.dropout(h)
        x = x + self.dropout(self.ffn(self.ln2(x)))
        return x, weights


class TransformerClassifier(nn.Module):
    """字符 embedding + 位置编码 + N 个块 + masked mean + 线性头。"""

    def __init__(
        self,
        vocab_size: int,
        num_classes: int = 3,
        d_model: int = 64,
        n_heads: int = 4,
        n_layers: int = 2,
        d_ff: int = 256,
        max_len: int = 64,
        dropout: float = 0.1,
        pad_id: int = 0,
    ) -> None:
        super().__init__()
        self.pad_id = pad_id
        self.max_len = max_len
        self.embed = nn.Embedding(vocab_size, d_model, padding_idx=pad_id)
        self.register_buffer(
            "pe",
            sinusoidal_positional_encoding(max_len, d_model),
            persistent=False,
        )
        self.blocks = nn.ModuleList(
            [TransformerBlock(d_model, n_heads, d_ff, dropout) for _ in range(n_layers)]
        )
        self.ln_f = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, num_classes)

    def forward(
        self,
        ids: torch.Tensor,
        lengths: torch.Tensor | None = None,
        use_pos: bool = True,
        use_scale: bool = True,
        causal: bool = False,
    ) -> torch.Tensor:
        batch, length = ids.shape
        if length > self.max_len:
            raise ValueError(f"序列长度 {length} 超过 max_len={self.max_len}")

        if lengths is None:
            lengths = (ids != self.pad_id).sum(dim=1)

        x = self.embed(ids)
        if use_pos:
            x = x + self.pe[:length].unsqueeze(0)

        key_mask = padding_mask(lengths, length).to(ids.device)
        if causal:
            mask = combine_masks(key_mask, causal_mask(length, device=ids.device))
        else:
            mask = key_mask[:, None, :].expand(batch, length, length)

        for block in self.blocks:
            x, _ = block(x, mask, use_scale=use_scale)

        x = self.ln_f(x)
        weights = key_mask.unsqueeze(-1).to(x.dtype)
        pooled = (x * weights).sum(dim=1) / weights.sum(dim=1).clamp(min=1.0)
        return self.head(pooled)


def count_parameters(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
