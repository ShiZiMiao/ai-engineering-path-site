from __future__ import annotations

import math

import torch

import losses


def test_info_nce_is_low_for_matching_pairs() -> None:
    anchors = torch.tensor([[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]])
    candidates = anchors.clone()
    anchors = torch.nn.functional.normalize(anchors, dim=1)
    candidates = torch.nn.functional.normalize(candidates, dim=1)
    positive = torch.arange(3)
    families = torch.tensor([0, 1, 2])
    loss = losses.info_nce(anchors, candidates, positive, families, families, tau=0.07)
    assert torch.isfinite(loss)
    # 比“三条候选完全分不清”的均匀损失 log(3) 低，才说明正对起了作用。
    assert float(loss) < math.log(3)


def test_same_family_candidate_is_masked() -> None:
    # Positive is only equally similar to another negative; the false-negative
    # candidate is *more* similar. Masking it must lower the loss clearly.
    anchors = torch.tensor([[1.0, 0.0]])
    candidates = torch.tensor([[0.0, 1.0], [1.0, 0.0], [0.0, 1.0]])
    positive = torch.tensor([0])
    anchor_families = torch.tensor([0])
    masked = losses.info_nce(
        anchors,
        candidates,
        positive,
        anchor_families,
        torch.tensor([0, 0, 1]),
        tau=0.07,
    )
    unmasked = losses.info_nce(
        anchors,
        candidates,
        positive,
        anchor_families,
        torch.tensor([0, 1, 2]),
        tau=0.07,
    )
    assert torch.isfinite(masked)
    assert float(masked) < float(unmasked) - 0.5
