"""Six-text, three-family toy training for the chapter 17 InfoNCE lab."""

from __future__ import annotations

import torch
from torch.nn import functional as F

import encoder as encodermod
import text as textmod

TEXTS = (
    "K87 机械键盘 青轴 九成新",
    "机械键盘 K87 青轴 自用",
    "K87 键盘腕托 灰色",
    "键盘腕托 K87 硅胶",
    "K104 机械键盘 茶轴 八成新",
    "机械键盘 K104 茶轴 出",
)
POSITIVE_PAIRS = ((0, 1), (2, 3), (4, 5))


def _matrix(vectors: torch.Tensor) -> list[list[float]]:
    similarity = vectors @ vectors.T
    return [[round(float(value), 2) for value in row] for row in similarity.tolist()]


def run_toy(steps: int = 120, seed: int = 1704) -> None:
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    vocab = textmod.build_vocab(TEXTS)
    ids = torch.tensor(
        [textmod.encode(item, vocab, max_len=32) for item in TEXTS], dtype=torch.long
    )
    model = encodermod.MeanPoolEncoder(len(vocab), dim=8)
    model.train()
    with torch.no_grad():
        before_vectors = model(ids)
        before_loss = F.cross_entropy(
            before_vectors[torch.tensor([pair[0] for pair in POSITIVE_PAIRS])]
            @ before_vectors[torch.tensor([pair[1] for pair in POSITIVE_PAIRS])].T
            / 0.07,
            torch.arange(len(POSITIVE_PAIRS)),
        )
    optimizer = torch.optim.Adam(model.parameters(), lr=0.05)
    for _ in range(steps):
        optimizer.zero_grad()
        anchor_ids = torch.tensor([pair[0] for pair in POSITIVE_PAIRS])
        positive_ids = torch.tensor([pair[1] for pair in POSITIVE_PAIRS])
        anchors = model(ids[anchor_ids])
        positives = model(ids[positive_ids])
        logits = anchors @ positives.T / 0.07
        loss = F.cross_entropy(logits, torch.arange(len(POSITIVE_PAIRS)))
        loss.backward()
        optimizer.step()
    with torch.no_grad():
        after_vectors = model(ids)
        after_loss = F.cross_entropy(
            after_vectors[torch.tensor([pair[0] for pair in POSITIVE_PAIRS])]
            @ after_vectors[torch.tensor([pair[1] for pair in POSITIVE_PAIRS])].T
            / 0.07,
            torch.arange(len(POSITIVE_PAIRS)),
        )
    print(f"loss_before={float(before_loss):.4f} loss_after={float(after_loss):.4f}")
    print("pair_similarity_before:")
    for row in _matrix(before_vectors):
        print("  " + " ".join(f"{value:+.2f}" for value in row))
    print("pair_similarity_after:")
    for row in _matrix(after_vectors):
        print("  " + " ".join(f"{value:+.2f}" for value in row))
