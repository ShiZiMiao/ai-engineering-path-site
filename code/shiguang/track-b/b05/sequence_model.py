"""b05 序列兴趣建模：DIN 与两个基线（PyTorch CPU 最小教学实现）。

合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。
L2 必做：候选感知注意力（DIN）对照 无序列特征 与 平均池化 两个基线；
DIEN 的兴趣演化（门控/GRU + 辅助损失）结构只在正文讲清，最小演化实现作为选做、不纳入验收。
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import torch
from torch import nn

from data import DemoData, build_index
from metrics import ctr_log_loss, roc_auc_score

NOTE = "合成演示/测试夹具，不是数据集；只作本机复跑，不用于业务读数"
MAX_SEQ_LEN = 8
TIME_BUCKETS = 4

__all__ = ["DIN", "SequenceResult", "build_sequences", "evaluate_sequence_models"]


@dataclass(frozen=True)
class SequenceResult:
    """一组序列模型在 val 上的对照结果。"""

    model: str
    n_train: int
    n_val: int
    n_val_with_history: int
    auc: float | None
    log_loss: float
    train_seconds: float
    note: str = NOTE


def _time_bucket(exposure_time: int, event_time: int) -> int:
    gap = max(0, exposure_time - event_time)
    if gap < 3600:
        return 0
    if gap < 6 * 3600:
        return 1
    if gap < 24 * 3600:
        return 2
    return 3


def build_sequences(
    demo: DemoData,
    index: dict[str, Any],
    split: str,
) -> list[dict[str, Any]]:
    """按样本时点构造行为序列：只取 event_time < exposure_time 的记录（严格过去）。"""
    history: dict[str, list[tuple[int, str]]] = {}
    for row in demo.behaviors:
        history.setdefault(str(row["user_id"]), []).append((int(row["event_time"]), str(row["item_id"])))
    for rows in history.values():
        rows.sort()

    item_map = index["item_map"]
    examples: list[dict[str, Any]] = []
    for row in demo.exposures:
        if row["split"] != split:
            continue
        user_id = str(row["user_id"])
        exposure_time = int(row["exposure_time"])
        past = [(t, iid) for t, iid in history.get(user_id, []) if t < exposure_time]
        past = past[-MAX_SEQ_LEN:]
        seq_ids = [item_map[iid] + 1 for _, iid in past]  # +1：0 留给 padding
        seq_buckets = [_time_bucket(exposure_time, t) for t, _ in past]
        seq_event_times = [t for t, _ in past]
        pad = MAX_SEQ_LEN - len(seq_ids)
        examples.append(
            {
                "user_id": user_id,
                "exposure_time": exposure_time,
                "user_idx": index["user_map"][user_id],
                "item_idx": item_map[str(row["item_id"])],
                "item_cat": int(demo.items[item_map[str(row["item_id"])]]["category"]),
                "position": int(row["position"]),
                "label": int(row["clicked"]),
                "seq_ids": seq_ids + [0] * pad,
                "seq_buckets": seq_buckets + [0] * pad,
                "seq_event_times": seq_event_times + [0] * pad,
                "seq_mask": [1] * len(seq_ids) + [0] * pad,
                "has_history": bool(seq_ids),
            }
        )
    return examples


def _stack(examples: list[dict[str, Any]]) -> dict[str, torch.Tensor]:
    return {
        "user": torch.tensor([row["user_idx"] for row in examples], dtype=torch.long),
        "item": torch.tensor([row["item_idx"] for row in examples], dtype=torch.long),
        "cat": torch.tensor([row["item_cat"] for row in examples], dtype=torch.long),
        "pos": torch.tensor([row["position"] - 1 for row in examples], dtype=torch.long),
        "label": torch.tensor([row["label"] for row in examples], dtype=torch.float32),
        "seq_ids": torch.tensor([row["seq_ids"] for row in examples], dtype=torch.long),
        "seq_buckets": torch.tensor([row["seq_buckets"] for row in examples], dtype=torch.long),
        "seq_mask": torch.tensor([row["seq_mask"] for row in examples], dtype=torch.float32),
    }


class BaseModel(nn.Module):
    def __init__(self, n_users: int, n_items: int, n_categories: int, dim: int = 12) -> None:
        super().__init__()
        self.user_emb = nn.Embedding(n_users, dim)
        self.item_emb = nn.Embedding(n_items + 1, dim, padding_idx=0)
        self.cat_emb = nn.Embedding(n_categories, dim)
        self.pos_emb = nn.Embedding(8, dim)
        self.dim = dim

    def _context(self, b: dict[str, torch.Tensor]) -> torch.Tensor:
        return self.user_emb(b["user"]) + self.item_emb(b["item"] + 1) + self.cat_emb(b["cat"]) + self.pos_emb(b["pos"])


class NoSeqModel(BaseModel):
    """基线 A：不使用行为序列，只用用户、候选商品、品类与位置。"""

    def __init__(self, n_users: int, n_items: int, n_categories: int, dim: int = 12) -> None:
        super().__init__(n_users, n_items, n_categories, dim)
        self.head = nn.Sequential(nn.Linear(dim, dim), nn.ReLU(), nn.Linear(dim, 1))

    def forward(self, b: dict[str, torch.Tensor]) -> torch.Tensor:
        ctx = self._context(b)
        return self.head(ctx).squeeze(-1)


class MeanPoolModel(BaseModel):
    """基线 B：对行为序列做平均池化（不考虑当前候选）。"""

    def __init__(self, n_users: int, n_items: int, n_categories: int, dim: int = 12) -> None:
        super().__init__(n_users, n_items, n_categories, dim)
        self.head = nn.Sequential(nn.Linear(2 * dim, dim), nn.ReLU(), nn.Linear(dim, 1))

    def forward(self, b: dict[str, torch.Tensor]) -> torch.Tensor:
        ctx = self._context(b)
        hist = self.item_emb(b["seq_ids"])
        mask = b["seq_mask"].unsqueeze(-1)
        pooled = (hist * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1.0)
        return self.head(torch.cat([ctx, pooled], dim=-1)).squeeze(-1)


class DIN(BaseModel):
    """DIN：行为序列 Embedding + 与候选商品的候选感知注意力加权聚合。"""

    def __init__(self, n_users: int, n_items: int, n_categories: int, dim: int = 12) -> None:
        super().__init__(n_users, n_items, n_categories, dim)
        self.bucket_emb = nn.Embedding(TIME_BUCKETS, dim)
        self.attn = nn.Sequential(nn.Linear(3 * dim, dim), nn.ReLU(), nn.Linear(dim, 1))
        self.head = nn.Sequential(nn.Linear(2 * dim, dim), nn.ReLU(), nn.Linear(dim, 1))

    def forward(self, b: dict[str, torch.Tensor]) -> torch.Tensor:
        ctx = self._context(b)
        candidate = self.item_emb(b["item"] + 1) + self.cat_emb(b["cat"])
        hist = self.item_emb(b["seq_ids"]) + self.bucket_emb(b["seq_buckets"])
        expanded = candidate.unsqueeze(1).expand(-1, hist.size(1), -1)
        scores = self.attn(torch.cat([hist, expanded, hist * expanded], dim=-1)).squeeze(-1)
        mask = b["seq_mask"]
        scores = scores.masked_fill(mask == 0, -1e9)
        weights = torch.softmax(scores, dim=1) * mask
        weights = weights / weights.sum(dim=1, keepdim=True).clamp(min=1e-9)
        interest = (hist * weights.unsqueeze(-1)).sum(dim=1)
        return self.head(torch.cat([ctx, interest], dim=-1)).squeeze(-1)


def _fit_one(
    model: nn.Module, train: dict[str, torch.Tensor], val: dict[str, torch.Tensor], seed: int, epochs: int
) -> tuple[list[float], float]:
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.03)
    loss_fn = nn.BCEWithLogitsLoss()
    started = time.perf_counter()
    model.train()
    for _ in range(epochs):
        optimizer.zero_grad()
        logits = model(train)
        loss = loss_fn(logits, train["label"])
        loss.backward()
        optimizer.step()
    elapsed = time.perf_counter() - started
    model.eval()
    with torch.no_grad():
        probs = torch.sigmoid(model(val)).tolist()
    return probs, elapsed


def evaluate_sequence_models(
    demo: DemoData,
    *,
    dim: int = 12,
    epochs: int = 40,
    seed: int = 5304,
) -> list[SequenceResult]:
    """在同一合成数据与同一时间切分上对照 DIN 与两个基线。"""
    index = build_index(demo)
    train_examples = build_sequences(demo, index, "train")
    val_examples = build_sequences(demo, index, "val")
    train = _stack(train_examples)
    val = _stack(val_examples)
    labels = [row["label"] for row in val_examples]
    n_categories = max(int(row["category"]) for row in demo.items) + 1

    results: list[SequenceResult] = []
    for name, model_cls in (
        ("no_sequence", NoSeqModel),
        ("mean_pool", MeanPoolModel),
        ("din", DIN),
    ):
        torch.manual_seed(seed)
        model = model_cls(len(demo.users), len(demo.items), n_categories, dim)
        probs, elapsed = _fit_one(model, train, val, seed=seed, epochs=epochs)
        results.append(
            SequenceResult(
                model=name,
                n_train=len(train_examples),
                n_val=len(val_examples),
                n_val_with_history=sum(1 for row in val_examples if row["has_history"]),
                auc=roc_auc_score(labels, probs),
                log_loss=round(ctr_log_loss(labels, probs), 4),
                train_seconds=round(elapsed, 3),
            )
        )
    return results
