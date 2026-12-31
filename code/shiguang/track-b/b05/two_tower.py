"""b05 双塔向量召回与负样本对照（PyTorch CPU 最小教学实现）。

合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。
教学最小实现，不是生产召回模型；不报模型优劣排名，不对平台效果下结论。
L2 只做精确 top-K 向量打分（不引入 ANN 库）；ANN 索引与重合率回链基础册第 54 章。
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Sequence

import torch
from torch import nn

from data import DemoData, build_index
from metrics import popular_share, recall_at_k

NOTE = "合成演示/测试夹具，不是数据集；只作本机复跑，不用于业务读数"

__all__ = ["TwoTower", "TwoTowerResult", "evaluate_strategies", "leakage_demo", "train_and_evaluate"]


class TwoTower(nn.Module):
    """最小双塔：用户塔与物品塔分开编码，用点积打分。"""

    def __init__(self, n_users: int, n_items: int, n_categories: int, dim: int = 16) -> None:
        super().__init__()
        self.user_id_emb = nn.Embedding(n_users, dim)
        self.user_pref_emb = nn.Embedding(n_categories, dim)
        self.item_id_emb = nn.Embedding(n_items, dim)
        self.item_cat_emb = nn.Embedding(n_categories, dim)
        self.scale = float(dim) ** 0.5

    def encode_user(self, user_ids: torch.Tensor, pref: torch.Tensor) -> torch.Tensor:
        return self.user_id_emb(user_ids) + self.user_pref_emb(pref)

    def encode_item(self, item_ids: torch.Tensor, categories: torch.Tensor) -> torch.Tensor:
        return self.item_id_emb(item_ids) + self.item_cat_emb(categories)

    def score(self, user_vec: torch.Tensor, item_vec: torch.Tensor) -> torch.Tensor:
        return (user_vec * item_vec).sum(dim=-1) / self.scale


@dataclass(frozen=True)
class TwoTowerResult:
    """一次双塔召回训练与精确 top-K 评估的结果。"""

    strategy: str
    n_positives: int
    n_negatives: int
    n_val_users: int
    recall_at_k: float | None
    hot_share: float
    train_seconds: float
    note: str = NOTE


def _tensor_pairs(
    pairs: Sequence[tuple[str, str, int]],
    labels: Sequence[int],
    index: dict[str, Any],
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    user_map = index["user_map"]
    item_map = index["item_map"]
    users = torch.tensor([user_map[uid] for uid, _, _ in pairs], dtype=torch.long)
    items = torch.tensor([item_map[iid] for _, iid, _ in pairs], dtype=torch.long)
    ys = torch.tensor(list(labels), dtype=torch.float32)
    return users, items, ys


def _train(
    demo: DemoData,
    index: dict[str, Any],
    positives: Sequence[tuple[str, str, int]],
    negatives: Sequence[tuple[str, str, int]],
    *,
    dim: int,
    epochs: int,
    seed: int,
    lr: float = 0.05,
) -> tuple[TwoTower, float]:
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    model = TwoTower(len(demo.users), len(demo.items), max(int(row["category"]) for row in demo.items) + 1, dim=dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.BCEWithLogitsLoss()

    pairs = list(positives) + list(negatives)
    labels = [1] * len(positives) + [0] * len(negatives)
    if not pairs:
        return model, 0.0
    u_idx, i_idx, y = _tensor_pairs(pairs, labels, index)
    user_pref = torch.tensor([int(demo.users[idx]["pref_category"]) for idx in u_idx.tolist()], dtype=torch.long)
    item_cat = torch.tensor([int(demo.items[idx]["category"]) for idx in i_idx.tolist()], dtype=torch.long)

    started = time.perf_counter()
    model.train()
    for _ in range(epochs):
        optimizer.zero_grad()
        user_vec = model.encode_user(u_idx, user_pref)
        item_vec = model.encode_item(i_idx, item_cat)
        logits = model.score(user_vec, item_vec)
        loss = loss_fn(logits, y)
        loss.backward()
        optimizer.step()
    elapsed = time.perf_counter() - started
    return model, elapsed


def _full_item_scores(
    model: TwoTower,
    demo: DemoData,
    index: dict[str, Any],
) -> dict[str, dict[str, float]]:
    """每个用户对全部商品的精确点积分（40 件规模，直接算全量；不建 ANN 索引）。"""
    model.eval()
    item_ids = index["item_ids"]
    item_categories = index["item_categories"]
    category_tensor = torch.tensor(item_categories, dtype=torch.long)
    item_idx_tensor = torch.tensor(list(range(len(item_ids))), dtype=torch.long)
    with torch.no_grad():
        item_vecs = model.encode_item(item_idx_tensor, category_tensor)
        scores: dict[str, dict[str, float]] = {}
        for user_id in index["user_ids"]:
            u_idx = torch.tensor([index["user_map"][user_id]], dtype=torch.long)
            pref = torch.tensor([int(demo.users[index["user_map"][user_id]]["pref_category"])], dtype=torch.long)
            user_vec = model.encode_user(u_idx, pref)
            logits = model.score(user_vec.expand_as(item_vecs), item_vecs)
            scores[user_id] = {item_id: float(logits[i].item()) for i, item_id in enumerate(item_ids)}
    return scores


def _top_k(scores: dict[str, dict[str, float]], k: int) -> dict[str, list[str]]:
    ranked: dict[str, list[str]] = {}
    for user_id, item_scores in scores.items():
        ordered = sorted(item_scores.items(), key=lambda pair: (-pair[1], pair[0]))
        ranked[user_id] = [item_id for item_id, _ in ordered[:k]]
    return ranked


def _val_truth(exposures: Sequence[dict[str, Any]], split: str = "val") -> dict[str, set[str]]:
    truth: dict[str, set[str]] = {}
    for row in exposures:
        if row["split"] != split:
            continue
        truth.setdefault(str(row["user_id"]), set())
        if int(row["clicked"]) == 1:
            truth[str(row["user_id"])].add(str(row["item_id"]))
    return truth


def train_and_evaluate(
    demo: DemoData,
    positives: Sequence[tuple[str, str, int]],
    negatives: Sequence[tuple[str, str, int]],
    strategy: str,
    *,
    k: int = 5,
    dim: int = 16,
    epochs: int = 40,
    seed: int = 5303,
) -> TwoTowerResult:
    """训练一组双塔并用精确 top-K 在 val 曝光上评估 Recall@K 与热门占比。"""
    index = build_index(demo)
    model, elapsed = _train(demo, index, positives, negatives, dim=dim, epochs=epochs, seed=seed)
    scores = _full_item_scores(model, demo, index)
    ranked = _top_k(scores, k)
    truth = _val_truth(demo.exposures)
    sorted_items = sorted(
        index["item_ids"],
        key=lambda item_id: (-index["popularity_by_item"][item_id], item_id),
    )
    top_n = max(1, len(sorted_items) // 5)
    hot_items = set(sorted_items[:top_n])
    recall = recall_at_k({uid: items for uid, items in truth.items() if items}, ranked, k)
    share = popular_share(ranked, hot_items)
    return TwoTowerResult(
        strategy=strategy,
        n_positives=len(positives),
        n_negatives=len(negatives),
        n_val_users=len(truth),
        recall_at_k=recall,
        hot_share=round(share, 4),
        train_seconds=round(elapsed, 3),
    )


def evaluate_strategies(
    demo: DemoData,
    negative_set: Any,
    strategies: Sequence[str] = ("random", "exposure_unclicked", "in_batch", "popularity_downsample", "cleaned"),
    *,
    k: int = 5,
    dim: int = 16,
    epochs: int = 40,
    seed: int = 5303,
) -> list[TwoTowerResult]:
    """在同一正样本、同一时间切分上，逐一替换召回负样本策略并记录评估结果。"""
    return [
        train_and_evaluate(
            demo,
            negative_set.positives,
            negative_set.negatives[strategy],
            strategy,
            k=k,
            dim=dim,
            epochs=epochs,
            seed=seed,
        )
        for strategy in strategies
    ]


def leakage_demo(
    demo: DemoData,
    negative_set: Any,
    *,
    k: int = 5,
    seed: int = 5303,
) -> dict[str, Any]:
    """时间窗错配对照：把 val 的正样本混进训练（未来信息泄漏），val 上的 Recall@K 会被抬高。"""
    clean = train_and_evaluate(
        demo,
        negative_set.positives,
        negative_set.negatives["random"],
        "window_clean",
        k=k,
        seed=seed,
    )
    leaked_positives = [
        (str(row["user_id"]), str(row["item_id"]), int(row["exposure_time"]))
        for row in demo.exposures
        if row["split"] == "val" and int(row["clicked"]) == 1
    ]
    leaked = train_and_evaluate(
        demo,
        list(negative_set.positives) + leaked_positives,
        negative_set.negatives["random"],
        "future_leak",
        k=k,
        seed=seed,
    )
    return {
        "note": "构造演示：训练混入未来窗口正样本，只说明时间窗一致的必要性，不构成模型结论",
        "leaked_val_positives": len(leaked_positives),
        "clean": {
            "strategy": clean.strategy,
            "n_positives": clean.n_positives,
            "recall_at_k": clean.recall_at_k,
            "hot_share": clean.hot_share,
        },
        "future_leak": {
            "strategy": leaked.strategy,
            "n_positives": leaked.n_positives,
            "recall_at_k": leaked.recall_at_k,
            "hot_share": leaked.hot_share,
        },
        "delta_recall": None
        if clean.recall_at_k is None or leaked.recall_at_k is None
        else round(leaked.recall_at_k - clean.recall_at_k, 4),
    }
