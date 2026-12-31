"""Forward noising, DDPM/DDIM sampling, and image grids (chapter 21)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from config import DIFFUSION, IMAGE_SIZE
from prompt import null_condition


def make_schedule(
    timesteps: int = DIFFUSION["timesteps"],
    beta_start: float = DIFFUSION["beta_start"],
    beta_end: float = DIFFUSION["beta_end"],
    device: str | torch.device = "cpu",
) -> dict[str, torch.Tensor]:
    """Linear beta schedule; returns betas, alphas, and alpha_bars."""
    betas = torch.linspace(beta_start, beta_end, timesteps, device=device)
    alphas = 1.0 - betas
    alpha_bars = torch.cumprod(alphas, dim=0)
    return {"betas": betas, "alphas": alphas, "alpha_bars": alpha_bars}


def q_sample(
    x0: torch.Tensor,
    timesteps: torch.Tensor,
    noise: torch.Tensor,
    schedule: dict[str, torch.Tensor],
) -> torch.Tensor:
    """Sample x_t from q(x_t | x_0)."""
    alpha_bars = schedule["alpha_bars"][timesteps].view(-1, 1, 1, 1)
    return alpha_bars.sqrt() * x0 + (1.0 - alpha_bars).sqrt() * noise


def _as_condition(
    condition: torch.Tensor | tuple[int, int, int] | None, n: int, device: torch.device
) -> torch.Tensor:
    if condition is None:
        values = null_condition()
        return torch.tensor([values], dtype=torch.long, device=device).expand(n, -1)
    if isinstance(condition, tuple):
        return torch.tensor([condition], dtype=torch.long, device=device).expand(n, -1)
    if condition.ndim == 1:
        return condition.to(device)[None, :].expand(n, -1)
    return condition.to(device).expand(n, -1)


def _predict(
    model: torch.nn.Module,
    x: torch.Tensor,
    timesteps: torch.Tensor,
    condition: torch.Tensor,
    cfg_scale: float,
    null_condition_tensor: torch.Tensor,
) -> torch.Tensor:
    eps_cond = model(x, timesteps, condition)
    if cfg_scale == 1.0:
        return eps_cond
    eps_uncond = model(x, timesteps, null_condition_tensor)
    return eps_uncond + cfg_scale * (eps_cond - eps_uncond)


def ddpm_step(
    model: torch.nn.Module,
    x: torch.Tensor,
    timestep: int,
    condition: torch.Tensor,
    schedule: dict[str, torch.Tensor],
    cfg_scale: float,
    null_condition_tensor: torch.Tensor,
    generator: torch.Generator | None = None,
) -> torch.Tensor:
    """One ancestral DDPM step; ``timestep`` is an integer in [0, T)."""
    t = torch.full((x.shape[0],), timestep, dtype=torch.long, device=x.device)
    eps = _predict(model, x, t, condition, cfg_scale, null_condition_tensor)
    beta = schedule["betas"][timestep]
    alpha = schedule["alphas"][timestep]
    alpha_bar = schedule["alpha_bars"][timestep]
    mean = (x - beta / (1.0 - alpha_bar).sqrt() * eps) / alpha.sqrt()
    if timestep == 0:
        return mean
    alpha_bar_prev = schedule["alpha_bars"][timestep - 1]
    variance = (beta * (1.0 - alpha_bar_prev) / (1.0 - alpha_bar)).clamp(min=1e-20)
    noise = torch.randn(x.shape, generator=generator, device=x.device, dtype=x.dtype)
    return mean + variance.sqrt() * noise


def sample_ddpm(
    model: torch.nn.Module,
    condition: torch.Tensor | tuple[int, int, int] | None,
    n: int,
    cfg_scale: float,
    seed: int,
    schedule: dict[str, torch.Tensor],
    device: str | torch.device = "cpu",
    image_size: int = IMAGE_SIZE,
) -> torch.Tensor:
    """Ancestral DDPM sampling from x_T ~ N(0, I)."""
    device = torch.device(device)
    generator = torch.Generator(device=device).manual_seed(seed)
    cond = _as_condition(condition, n, device)
    null_cond = _as_condition(null_condition(), n, device)
    x = torch.randn(n, 3, image_size, image_size, generator=generator, device=device)
    timesteps = len(schedule["betas"])
    with torch.no_grad():
        for timestep in reversed(range(timesteps)):
            x = ddpm_step(model, x, timestep, cond, schedule, cfg_scale, null_cond, generator)
    return x.clamp(-1.0, 1.0)


def sample_ddim(
    model: torch.nn.Module,
    condition: torch.Tensor | tuple[int, int, int] | None,
    n: int,
    steps: int,
    cfg_scale: float,
    seed: int,
    schedule: dict[str, torch.Tensor],
    device: str | torch.device = "cpu",
    image_size: int = IMAGE_SIZE,
) -> torch.Tensor:
    """Deterministic DDIM sampling with a reduced number of steps.

    DDIM is a chapter 21 extension (L3); the main path uses ``sample_ddpm``.
    """
    if steps < 2:
        raise ValueError("steps must be >= 2")
    device = torch.device(device)
    generator = torch.Generator(device=device).manual_seed(seed)
    cond = _as_condition(condition, n, device)
    null_cond = _as_condition(null_condition(), n, device)
    x = torch.randn(n, 3, image_size, image_size, generator=generator, device=device)
    total = len(schedule["betas"])
    selected = torch.linspace(total - 1, 0, steps, device=device).round().long()
    selected = torch.unique_consecutive(selected)
    with torch.no_grad():
        for index, timestep in enumerate(selected):
            t = int(timestep.item())
            t_tensor = torch.full((n,), t, dtype=torch.long, device=device)
            eps = _predict(model, x, t_tensor, cond, cfg_scale, null_cond)
            alpha_bar = schedule["alpha_bars"][t]
            x0 = (x - (1.0 - alpha_bar).sqrt() * eps) / alpha_bar.sqrt()
            next_t = int(selected[index + 1].item()) if index + 1 < len(selected) else 0
            if next_t == 0:
                x = x0
            else:
                alpha_bar_next = schedule["alpha_bars"][next_t]
                x = alpha_bar_next.sqrt() * x0 + (1.0 - alpha_bar_next).sqrt() * eps
    return x.clamp(-1.0, 1.0)


def generate(
    model: torch.nn.Module,
    condition: torch.Tensor | tuple[int, int, int] | None,
    n: int,
    steps: int,
    cfg_scale: float,
    seed: int,
    schedule: dict[str, torch.Tensor],
    sampler: str = "ddpm",
    device: str | torch.device = "cpu",
) -> torch.Tensor:
    """Dispatch to DDPM (200 steps) or DDIM (fewer steps)."""
    if sampler == "ddpm":
        total = len(schedule["betas"])
        if steps != total:
            raise ValueError(f"ddpm needs steps={total}; use sampler=ddim for fewer steps")
        return sample_ddpm(model, condition, n, cfg_scale, seed, schedule, device)
    if sampler == "ddim":
        return sample_ddim(model, condition, n, steps, cfg_scale, seed, schedule, device)
    raise ValueError(f"unknown sampler: {sampler}")


def save_grid(
    images: torch.Tensor,
    path: Path,
    titles: list[str] | None = None,
    ncols: int = 4,
    title: str | None = None,
) -> None:
    """Save a nearest-neighbour grid; images are in [-1, 1]."""
    import matplotlib.pyplot as plt

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    n = images.shape[0]
    ncols = max(1, min(ncols, n))
    nrows = int(np.ceil(n / ncols))
    fig, axes = plt.subplots(nrows, ncols, figsize=(ncols * 1.6, nrows * 1.75))
    axes = np.atleast_1d(axes).reshape(-1)
    for index in range(nrows * ncols):
        axis = axes[index]
        axis.axis("off")
        if index >= n:
            continue
        image = images[index].detach().cpu().permute(1, 2, 0).numpy()
        image = np.clip((image + 1.0) / 2.0, 0.0, 1.0)
        axis.imshow(image, interpolation="nearest")
        if titles is not None and index < len(titles):
            axis.set_title(titles[index], fontsize=7)
    if title:
        fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
