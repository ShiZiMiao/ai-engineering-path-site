"""Small conditional denoiser for 32x32 images (chapter 21)."""

from __future__ import annotations

import math

import torch
from torch import nn
from torch.nn import functional as F

from config import BACKGROUNDS, CATEGORIES, COLORS, MODEL


def sinusoidal_embedding(timesteps: torch.Tensor, dim: int) -> torch.Tensor:
    """Standard sinusoidal embedding; the same idea as position encoding."""
    half = dim // 2
    freqs = torch.exp(
        -math.log(10000.0) * torch.arange(half, device=timesteps.device, dtype=torch.float32) / half
    )
    args = timesteps.float()[:, None] * freqs[None, :]
    embedding = torch.cat([torch.sin(args), torch.cos(args)], dim=1)
    if dim % 2:
        embedding = F.pad(embedding, (0, 1))
    return embedding


class TimeEmbedding(nn.Module):
    def __init__(self, dim: int) -> None:
        super().__init__()
        self.dim = dim
        self.mlp = nn.Sequential(nn.Linear(dim, dim * 2), nn.SiLU(), nn.Linear(dim * 2, dim))

    def forward(self, timesteps: torch.Tensor) -> torch.Tensor:
        return self.mlp(sinusoidal_embedding(timesteps, self.dim))


class ConditionEmbedding(nn.Module):
    """Three attribute embeddings plus a null index for classifier-free guidance."""

    def __init__(self, dim: int) -> None:
        super().__init__()
        self.dim = dim
        self.category = nn.Embedding(len(CATEGORIES) + 1, dim)
        self.color = nn.Embedding(len(COLORS) + 1, dim)
        self.background = nn.Embedding(len(BACKGROUNDS) + 1, dim)
        self.mlp = nn.Sequential(nn.Linear(dim * 3, dim * 2), nn.SiLU(), nn.Linear(dim * 2, dim))

    @property
    def null_index(self) -> tuple[int, int, int]:
        return (len(CATEGORIES), len(COLORS), len(BACKGROUNDS))

    def forward(self, condition: torch.Tensor) -> torch.Tensor:
        parts = [
            self.category(condition[:, 0]),
            self.color(condition[:, 1]),
            self.background(condition[:, 2]),
        ]
        return self.mlp(torch.cat(parts, dim=1))


class ResBlock(nn.Module):
    def __init__(self, channels: int, emb_dim: int) -> None:
        super().__init__()
        self.norm1 = nn.GroupNorm(8, channels)
        self.conv1 = nn.Conv2d(channels, channels, kernel_size=3, padding=1)
        self.norm2 = nn.GroupNorm(8, channels)
        self.conv2 = nn.Conv2d(channels, channels, kernel_size=3, padding=1)
        self.emb = nn.Linear(emb_dim, channels)

    def forward(self, x: torch.Tensor, emb: torch.Tensor) -> torch.Tensor:
        h = self.conv1(F.silu(self.norm1(x)))
        h = h + self.emb(F.silu(emb))[:, :, None, None]
        h = self.conv2(F.silu(self.norm2(h)))
        return x + h


class SmallDenoiser(nn.Module):
    """A compact U-Net-ish CNN: 32x32 -> 16x16 -> 8x8 -> 16x16 -> 32x32."""

    def __init__(
        self,
        base_channels: int = MODEL["base_channels"],
        emb_dim: int = MODEL["emb_dim"],
    ) -> None:
        super().__init__()
        base = base_channels
        self.time = TimeEmbedding(emb_dim)
        self.condition = ConditionEmbedding(emb_dim)
        self.stem = nn.Conv2d(3, base, kernel_size=3, padding=1)
        self.down1 = nn.Conv2d(base, base * 2, kernel_size=4, stride=2, padding=1)
        self.block1 = ResBlock(base * 2, emb_dim)
        self.down2 = nn.Conv2d(base * 2, base * 4, kernel_size=4, stride=2, padding=1)
        self.block2 = ResBlock(base * 4, emb_dim)
        self.mid = ResBlock(base * 4, emb_dim)
        self.up1 = nn.Upsample(scale_factor=2, mode="nearest")
        self.conv1 = nn.Conv2d(base * 4, base * 2, kernel_size=3, padding=1)
        self.block3 = ResBlock(base * 2, emb_dim)
        self.up2 = nn.Upsample(scale_factor=2, mode="nearest")
        self.conv2 = nn.Conv2d(base * 2, base, kernel_size=3, padding=1)
        self.block4 = ResBlock(base, emb_dim)
        self.out = nn.Conv2d(base, 3, kernel_size=3, padding=1)

    def forward(
        self, x: torch.Tensor, timesteps: torch.Tensor, condition: torch.Tensor
    ) -> torch.Tensor:
        emb = self.time(timesteps) + self.condition(condition)
        h0 = self.stem(x)
        h1 = self.block1(self.down1(h0), emb)
        h2 = self.block2(self.down2(h1), emb)
        h2 = self.mid(h2, emb)
        u1 = self.conv1(self.up1(h2))
        u1 = self.block3(u1 + h1, emb)
        u2 = self.conv2(self.up2(u1))
        u2 = self.block4(u2 + h0, emb)
        return self.out(u2)


def count_parameters(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
