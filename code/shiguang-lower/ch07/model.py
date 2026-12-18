"""第 7 章模型：手写 RNN encoder、LSTM 对照与字符级 NER tagger。"""

from __future__ import annotations

import torch
from torch import nn


def manual_rnn_cell(
    x: torch.Tensor,
    h: torch.Tensor,
    w_x: torch.Tensor,
    w_h: torch.Tensor,
    b: torch.Tensor,
) -> torch.Tensor:
    """一个时间步：h_t = tanh(x_t W_x + h_{t-1} W_h + b)。"""
    return torch.tanh(x @ w_x + h @ w_h + b)


class ManualRNNEncoder(nn.Module):
    """逐时间步手写 cell；同一组权重在所有时间步复用。"""

    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 32,
        hidden: int = 48,
        pad_id: int = 0,
    ) -> None:
        super().__init__()
        self.hidden = hidden
        self.pad_id = pad_id
        self.embed = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_id)
        self.w_x = nn.Linear(embed_dim, hidden, bias=False)
        self.w_h = nn.Linear(hidden, hidden, bias=False)
        self.b = nn.Parameter(torch.zeros(hidden))

    def forward(self, ids: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        x = self.embed(ids)
        h = x.new_zeros(x.size(0), self.hidden)
        steps: list[torch.Tensor] = []
        for index in range(x.size(1)):
            h = manual_rnn_cell(x[:, index], h, self.w_x.weight.T, self.w_h.weight.T, self.b)
            steps.append(h)
        h_all = torch.stack(steps, dim=1) if steps else x.new_zeros((x.size(0), 0, self.hidden))
        return h_all, ids != self.pad_id


def masked_mean(h_all: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    """只对真实位置求平均；mask 形状 (B,T)，h_all 形状 (B,T,H)。"""
    weights = mask.unsqueeze(-1).to(h_all.dtype)
    denom = weights.sum(dim=1).clamp(min=1.0)
    return (h_all * weights).sum(dim=1) / denom


class ManualRNNClassifier(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 32,
        hidden: int = 48,
        num_classes: int = 3,
        pad_id: int = 0,
    ) -> None:
        super().__init__()
        self.encoder = ManualRNNEncoder(vocab_size, embed_dim, hidden, pad_id)
        self.head = nn.Linear(hidden, num_classes)

    def forward(
        self,
        ids: torch.Tensor,
        lengths: torch.Tensor | None = None,
        use_mask: bool = True,
    ) -> torch.Tensor:
        h_all, mask = self.encoder(ids)
        pooled = masked_mean(h_all, mask) if use_mask else h_all.mean(dim=1)
        return self.head(pooled)


class LSTMClassifier(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 32,
        hidden: int = 48,
        num_classes: int = 3,
        pad_id: int = 0,
    ) -> None:
        super().__init__()
        self.pad_id = pad_id
        self.embed = nn.Embedding(vocab_size, embed_dim, padding_idx=pad_id)
        self.lstm = nn.LSTM(embed_dim, hidden, batch_first=True)
        self.head = nn.Linear(hidden, num_classes)

    def forward(
        self,
        ids: torch.Tensor,
        lengths: torch.Tensor | None = None,
        use_mask: bool = True,
    ) -> torch.Tensor:
        out, _ = self.lstm(self.embed(ids))
        mask = ids != self.pad_id
        pooled = masked_mean(out, mask) if use_mask else out.mean(dim=1)
        return self.head(pooled)


class RNNTagger(nn.Module):
    """复用同一个 RNN encoder，只把任务头换成逐位置分类。"""

    def __init__(
        self,
        vocab_size: int,
        num_tags: int,
        embed_dim: int = 32,
        hidden: int = 48,
        pad_id: int = 0,
    ) -> None:
        super().__init__()
        self.encoder = ManualRNNEncoder(vocab_size, embed_dim, hidden, pad_id)
        self.head = nn.Linear(hidden, num_tags)

    def forward(
        self,
        ids: torch.Tensor,
        lengths: torch.Tensor | None = None,
    ) -> torch.Tensor:
        h_all, _ = self.encoder(ids)
        return self.head(h_all)


def count_parameters(model: nn.Module) -> int:
    return sum(parameter.numel() for parameter in model.parameters() if parameter.requires_grad)
