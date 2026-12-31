"""第 10 章 MoE 路由玩具：只演示“总参数 ≠ 激活参数”。

这里不训练 MoE，也不实现负载均衡损失、专家并行或分布式；这些留给方向册。
"""

from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn


class Expert(nn.Module):
    def __init__(self, d_model: int, d_ff: int) -> None:
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(d_model, d_ff),
            nn.GELU(),
            nn.Linear(d_ff, d_model),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


@dataclass
class MoEOutput:
    output: torch.Tensor
    expert_ids: torch.Tensor
    gates: torch.Tensor
    routing_counts: list[int]


class TopKMoE(nn.Module):
    """每个 token 只走 top-k 个专家；k=1 就是本章的主线玩具。"""

    def __init__(
        self,
        d_model: int = 32,
        d_ff: int = 64,
        n_experts: int = 4,
        top_k: int = 1,
    ) -> None:
        super().__init__()
        if top_k > n_experts:
            raise ValueError("top_k 不能大于专家数")
        self.d_model = d_model
        self.d_ff = d_ff
        self.n_experts = n_experts
        self.top_k = top_k
        self.router = nn.Linear(d_model, n_experts)
        self.experts = nn.ModuleList([Expert(d_model, d_ff) for _ in range(n_experts)])

    def forward(self, x: torch.Tensor) -> MoEOutput:
        """x: (B,T,D) → 每个 token 走 top-k 专家，再按 gate 加权。"""
        batch, length, dim = x.shape
        flat = x.reshape(batch * length, dim)
        logits = self.router(flat)
        gates, expert_ids = torch.topk(torch.softmax(logits, dim=-1), self.top_k, dim=-1)
        # top-k gate 再归一化：top-1 时 gate=1，top-2 时两个 gate 和为 1。
        gates = gates / gates.sum(dim=-1, keepdim=True)
        output = torch.zeros_like(flat)
        counts = [0] * self.n_experts
        for slot in range(self.top_k):
            slot_ids = expert_ids[:, slot]
            slot_gates = gates[:, slot]
            for expert_index, expert in enumerate(self.experts):
                mask = slot_ids == expert_index
                if not bool(mask.any()):
                    continue
                selected = flat[mask]
                output[mask] += slot_gates[mask].unsqueeze(-1) * expert(selected)
                counts[expert_index] += int(mask.sum().item())
        return MoEOutput(
            output=output.reshape(batch, length, dim),
            expert_ids=expert_ids.reshape(batch, length, -1),
            gates=gates.reshape(batch, length, -1),
            routing_counts=counts,
        )


def count_parameters(module: nn.Module) -> int:
    return sum(parameter.numel() for parameter in module.parameters() if parameter.requires_grad)


def active_parameters(moe: TopKMoE) -> int:
    """单个 token 前向实际用到的参数：router + top_k 个专家。"""
    expert_params = count_parameters(moe.experts[0])
    return count_parameters(moe.router) + moe.top_k * expert_params


def demo(seed: int = 1010) -> dict[str, object]:
    torch.manual_seed(seed)
    moe = TopKMoE(d_model=32, d_ff=64, n_experts=4, top_k=1)
    x = torch.randn(8, 12, 32)
    result = moe(x)
    return {
        "total_parameters": count_parameters(moe),
        "active_parameters": active_parameters(moe),
        "n_experts": moe.n_experts,
        "top_k": moe.top_k,
        "routing_counts": result.routing_counts,
        "output_shape": tuple(result.output.shape),
        "gate_sum_per_token": float(result.gates.sum(dim=-1).mean().item()),
    }
