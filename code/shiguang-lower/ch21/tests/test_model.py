"""Tests for the tiny denoiser and the diffusion schedule."""

from __future__ import annotations

import torch

from diffusion import make_schedule, q_sample
from model import SmallDenoiser, count_parameters, sinusoidal_embedding


def test_schedule() -> None:
    schedule = make_schedule(timesteps=20)
    assert schedule["betas"].shape == (20,)
    assert schedule["alpha_bars"].shape == (20,)
    assert torch.all(schedule["alpha_bars"] > 0)
    assert torch.all(schedule["alpha_bars"] < 1)
    assert bool(torch.all(schedule["alpha_bars"][1:] <= schedule["alpha_bars"][:-1]))


def test_q_sample_shape() -> None:
    schedule = make_schedule(timesteps=20)
    x0 = torch.zeros(2, 3, 32, 32)
    noise = torch.ones(2, 3, 32, 32)
    timesteps = torch.tensor([0, 19])
    x_t = q_sample(x0, timesteps, noise, schedule)
    assert x_t.shape == (2, 3, 32, 32)
    assert torch.all(x_t >= 0)


def test_sinusoidal_embedding() -> None:
    embedding = sinusoidal_embedding(torch.tensor([0, 1, 2]), 16)
    assert embedding.shape == (3, 16)


def test_denoiser_forward() -> None:
    model = SmallDenoiser(base_channels=8, emb_dim=16)
    x = torch.randn(2, 3, 32, 32)
    timesteps = torch.tensor([1, 2])
    condition = torch.tensor([[0, 0, 0], [1, 1, 1]])
    output = model(x, timesteps, condition)
    assert output.shape == (2, 3, 32, 32)
    assert count_parameters(model) > 0
