"""Character-level text encoder for the tiny CLIP."""

from __future__ import annotations

from typing import Iterable

import torch
from torch import nn
from torch.nn import functional as F

PAD = "<pad>"
UNK = "<unk>"


def build_vocab(texts: Iterable[str]) -> list[str]:
    chars = {ch for text in texts for ch in text}
    return [PAD, UNK] + sorted(chars)


def encode_text(text: str, vocab: list[str], max_len: int = 32) -> list[int]:
    index = {ch: i for i, ch in enumerate(vocab)}
    ids = [index.get(ch, index[UNK]) for ch in text][:max_len]
    return ids + [index[PAD]] * (max_len - len(ids))


class TextEncoder(nn.Module):
    """Embedding -> masked mean pooling -> MLP -> L2-normalized vector."""

    def __init__(self, vocab_size: int, embed_dim: int = 64, hidden: int = 96) -> None:
        super().__init__()
        self.embed = nn.Embedding(vocab_size, embed_dim, padding_idx=0)
        self.mlp = nn.Sequential(
            nn.Linear(embed_dim, hidden),
            nn.ReLU(),
            nn.Linear(hidden, embed_dim),
        )

    def forward(self, tokens: torch.Tensor) -> torch.Tensor:
        mask = (tokens != 0).float().unsqueeze(-1)
        pooled = (self.embed(tokens) * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1.0)
        return F.normalize(self.mlp(pooled), dim=-1)
