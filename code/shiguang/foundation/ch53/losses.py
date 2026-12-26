"""InfoNCE with same-family negative masking."""

from __future__ import annotations

import torch
from torch.nn import functional as F


def info_nce(
    anchors: torch.Tensor,
    candidates: torch.Tensor,
    positive_index: torch.Tensor,
    anchor_families: torch.Tensor,
    candidate_families: torch.Tensor,
    tau: float = 0.07,
) -> torch.Tensor:
    """Cross-entropy over cosine similarities.

    ``candidates`` may contain in-batch positives and extra hard negatives.
    Candidates from the anchor's own family are masked unless they are the
    designated positive, so a same-family listing cannot act as a false
    negative.
    """
    logits = anchors @ candidates.T / tau
    same_family = anchor_families[:, None] == candidate_families[None, :]
    rows = torch.arange(anchors.shape[0], device=anchors.device)
    same_family[rows, positive_index] = False
    logits = logits.masked_fill(same_family, -1e9)
    return F.cross_entropy(logits, positive_index)
