"""A tiny mean-pooled bag-of-characters encoder."""

from __future__ import annotations

from collections.abc import Iterable

import torch
from torch import nn
from torch.nn import functional as F

import text as textmod


class MeanPoolEncoder(nn.Module):
    """Embedding table -> masked mean -> L2 normalization."""

    def __init__(self, vocab_size: int, dim: int = 64) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, dim, padding_idx=0)

    def pool(self, input_ids: torch.Tensor) -> torch.Tensor:
        mask = (input_ids != 0).float().unsqueeze(-1)
        summed = (self.embedding(input_ids) * mask).sum(dim=1)
        counts = mask.sum(dim=1).clamp(min=1.0)
        return summed / counts

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        return F.normalize(self.pool(input_ids), p=2, dim=1)


def encode_texts(
    model: MeanPoolEncoder,
    texts: Iterable[str],
    vocab: dict[str, int],
    max_len: int = 64,
) -> torch.Tensor:
    """Encode texts with no gradient; the caller sets eval mode if needed."""
    ids = torch.tensor(
        [textmod.encode(text, vocab, max_len=max_len) for text in texts],
        dtype=torch.long,
    )
    with torch.no_grad():
        return model(ids)
