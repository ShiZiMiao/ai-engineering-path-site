"""Image encoders: a small CNN (mainline) and a tiny ViT (L3 comparison)."""

from __future__ import annotations

import torch
from torch import nn
from torch.nn import functional as F


class SmallCNN(nn.Module):
    """Two convolution blocks + global average pooling; CPU-friendly."""

    def __init__(self, embed_dim: int = 64) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 16, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(16, 32, kernel_size=3, padding=1),
            nn.ReLU(),
            nn.MaxPool2d(2),
        )
        self.head = nn.Sequential(
            nn.AdaptiveAvgPool2d(1),
            nn.Flatten(),
            nn.Linear(32, embed_dim),
        )

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        return F.normalize(self.head(self.features(images)), dim=-1)


class SmallViT(nn.Module):
    """Tiny ViT: 8x8 patches, two Transformer blocks, CLS token."""

    def __init__(
        self,
        embed_dim: int = 64,
        image_size: int = 64,
        patch: int = 8,
        depth: int = 2,
        heads: int = 4,
    ) -> None:
        super().__init__()
        if image_size % patch != 0:
            raise ValueError("image_size must be divisible by patch")
        self.patch_embed = nn.Conv2d(3, embed_dim, kernel_size=patch, stride=patch)
        num_patches = (image_size // patch) ** 2
        self.cls = nn.Parameter(torch.zeros(1, 1, embed_dim))
        self.pos = nn.Parameter(torch.zeros(1, num_patches + 1, embed_dim))
        layer = nn.TransformerEncoderLayer(
            d_model=embed_dim,
            nhead=heads,
            dim_feedforward=embed_dim * 2,
            batch_first=True,
            activation="gelu",
        )
        self.encoder = nn.TransformerEncoder(layer, num_layers=depth)
        self.norm = nn.LayerNorm(embed_dim)
        self.head = nn.Linear(embed_dim, embed_dim)

    def forward(self, images: torch.Tensor) -> torch.Tensor:
        patches = self.patch_embed(images).flatten(2).transpose(1, 2)
        cls = self.cls.expand(patches.shape[0], -1, -1)
        tokens = torch.cat([cls, patches], dim=1) + self.pos
        out = self.norm(self.encoder(tokens))[:, 0]
        return F.normalize(self.head(out), dim=-1)


def build_encoder(name: str, embed_dim: int = 64, image_size: int = 64) -> nn.Module:
    if name == "cnn":
        return SmallCNN(embed_dim=embed_dim)
    if name == "vit":
        return SmallViT(embed_dim=embed_dim, image_size=image_size)
    raise ValueError(f"unknown encoder: {name}")
