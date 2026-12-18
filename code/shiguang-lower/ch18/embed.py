"""Embedding adapters for chapter 18.

The main path reads the chapter 17 checkpoint as a read-only artifact.  The
hash encoder is a smoke-only fallback: it lets CI exercise the pipeline when
the chapter 17 checkpoint is absent, but its readings must never be used in
the book.
"""

from __future__ import annotations

import hashlib
import unicodedata
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from data import Listing

PAD = "<pad>"
UNK = "<unk>"
SPECIALS = (PAD, UNK)


def normalize(text: str) -> str:
    """Lowercase, NFKC-normalize, keep letters, digits, and CJK characters."""
    text = unicodedata.normalize("NFKC", text).lower()
    return "".join(char for char in text if char.isalnum() or "\u4e00" <= char <= "\u9fff")


def listing_text(title: str, desc: str) -> str:
    return f"{title}。{desc}"


def encode(text: str, vocab: dict[str, int], max_len: int = 64) -> list[int]:
    ids = [vocab.get(char, vocab[UNK]) for char in normalize(text)[:max_len]]
    if not ids:
        ids = [vocab[UNK]]
    return ids + [vocab[PAD]] * (max_len - len(ids))


class MeanPoolEncoder(nn.Module):
    """The chapter 17 encoder: embedding -> masked mean -> L2 normalization."""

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


def _check_payload(payload: object, path: Path) -> tuple[dict, dict[str, int], dict]:
    if not isinstance(payload, dict):
        raise TypeError(f"{path} is not a checkpoint dictionary")
    missing = {"state_dict", "vocab", "config"} - set(payload)
    if missing:
        raise ValueError(f"{path} is missing keys: {sorted(missing)}")
    state_dict = payload["state_dict"]
    vocab = payload["vocab"]
    config = payload["config"]
    if (
        not isinstance(state_dict, dict)
        or not isinstance(vocab, dict)
        or not isinstance(config, dict)
    ):
        raise TypeError(f"{path} has unexpected value types")
    if int(config.get("embed_dim", -1)) != 64:
        raise ValueError(f"expected embed_dim=64, got {config.get('embed_dim')}")
    if not vocab:
        raise ValueError("empty vocabulary in chapter 17 checkpoint")
    return state_dict, vocab, config


def load_ch17_encoder(ch17_dir: Path) -> tuple[MeanPoolEncoder, dict[str, int], dict]:
    """Load the chapter 17 model without importing chapter 17 modules."""
    model_path = ch17_dir / "results" / "model.pt"
    csv_path = ch17_dir / "data" / "listings.csv"
    if not csv_path.exists():
        raise FileNotFoundError(
            f"missing {csv_path}; run `cd ../ch17 && python main.py data` first"
        )
    if not model_path.exists():
        raise FileNotFoundError(
            f"missing {model_path}; run `cd ../ch17 && python main.py train` first"
        )
    # The checkpoint is a plain dict of tensors, strings, and numbers; keep
    # weights_only=True so loading does not restore arbitrary pickle objects.
    payload = torch.load(model_path, map_location="cpu", weights_only=True)
    state_dict, vocab, config = _check_payload(payload, model_path)
    model = MeanPoolEncoder(len(vocab), dim=int(config["embed_dim"]))
    model.load_state_dict(state_dict)
    model.eval()
    return model, vocab, config


def encode_listings(
    model: MeanPoolEncoder,
    vocab: dict[str, int],
    listings: list[Listing],
    max_len: int = 64,
) -> np.ndarray:
    texts = [listing_text(item.title, item.desc) for item in listings]
    ids = torch.tensor(
        [encode(text, vocab, max_len=max_len) for text in texts],
        dtype=torch.long,
    )
    with torch.no_grad():
        vectors = model(ids)
    return vectors.cpu().numpy().astype(np.float32)


def hash_embed(text: str, dim: int = 64) -> np.ndarray:
    """Deterministic char-bigram hashing, for smoke tests only."""
    text = normalize(text)
    tokens = [text[index : index + 2] for index in range(max(len(text) - 1, 1))]
    vector = np.zeros(dim, dtype=np.float32)
    for token in tokens:
        digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "little")
        index = value % dim
        sign = 1.0 if (value >> 63) & 1 else -1.0
        vector[index] += sign
    norm = float(np.linalg.norm(vector))
    if norm == 0.0:
        vector[0] = 1.0
        return vector
    return vector / norm


def encode_listings_hash(listings: list[Listing], dim: int = 64) -> np.ndarray:
    return np.stack([hash_embed(listing_text(item.title, item.desc), dim=dim) for item in listings])
