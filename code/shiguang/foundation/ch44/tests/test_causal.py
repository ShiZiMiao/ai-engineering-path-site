from __future__ import annotations

import torch

from attention import causal_mask
from model import TransformerBlock


def _prefix_diff(
    block: TransformerBlock,
    embed: torch.nn.Embedding,
    ids: torch.Tensor,
    mask: torch.Tensor | None,
) -> float:
    with torch.no_grad():
        first, _ = block(embed(ids), mask)
        changed_ids = ids.clone()
        changed_ids[:, -1] = (changed_ids[:, -1] + 1) % embed.num_embeddings
        second, _ = block(embed(changed_ids), mask)
    return float((first[:, :-1] - second[:, :-1]).abs().max().item())


def test_causal_mask_keeps_prefix_unchanged() -> None:
    torch.manual_seed(0)
    length = 6
    ids = torch.randint(1, 32, (2, length))
    embed = torch.nn.Embedding(32, 16)
    block = TransformerBlock(d_model=16, n_heads=2, d_ff=32, dropout=0.0)
    block.eval()

    causal = causal_mask(length).unsqueeze(0).expand(2, length, length)
    causal_diff = _prefix_diff(block, embed, ids, causal)
    bidirectional_diff = _prefix_diff(block, embed, ids, None)

    assert causal_diff < 1e-8
    assert bidirectional_diff > 1e-5
