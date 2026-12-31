"""b05 多目标排序最小实现：共享底层 + 三任务头（点击/转化/停留时长）。

合成演示/测试夹具，不是数据集；不用于业务读数、不进入案例圣经。
三目标：点击（0/1）、转化（0/1，只有点击且标签已到达才算已知，缺失/延迟按掩码处理）、
停留时长（连续秒，取 log1p 归一后回归）。
融合分：固定权重（教学演示，非业务权重）；不展开概率校准与竞价。
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any

import torch
from torch import nn

from data import DemoData, build_index
from metrics import ctr_log_loss, dwell_regression_metrics, rank_correlation, roc_auc_score

NOTE = "合成演示/测试夹具，不是数据集；只作本机复跑，不用于业务读数"
FUSION_WEIGHTS = {"click": 1.0, "convert": 2.0, "dwell": 0.5}
MAX_DWELL = 1800.0
DWELL_SCALE = math.log1p(MAX_DWELL)

__all__ = [
    "FUSION_WEIGHTS",
    "MAX_DWELL",
    "MultiTaskRanker",
    "MultiTaskResult",
    "SingleTaskCTR",
    "evaluate_multitask",
    "fusion_score",
]


def _build_rows(demo: DemoData, index: dict[str, Any], split: str) -> dict[str, Any]:
    rows = [row for row in demo.exposures if row["split"] == split]
    user_map = index["user_map"]
    item_map = index["item_map"]
    category_by_item = index["category_by_item"]
    n_rows = len(rows)
    return {
        "user": torch.tensor([user_map[str(row["user_id"])] for row in rows], dtype=torch.long),
        "item": torch.tensor([item_map[str(row["item_id"])] for row in rows], dtype=torch.long),
        "cat": torch.tensor([category_by_item[str(row["item_id"])] for row in rows], dtype=torch.long),
        "pos": torch.tensor([int(row["position"]) - 1 for row in rows], dtype=torch.long),
        "click": torch.tensor([int(row["clicked"]) for row in rows], dtype=torch.float32),
        "converted": torch.tensor(
            [float(row["converted"]) if row["converted"] is not None else 0.0 for row in rows],
            dtype=torch.float32,
        ),
        "convert_mask": torch.tensor(
            [1.0 if int(row["clicked"]) == 1 and int(row["convert_known"]) == 1 else 0.0 for row in rows],
            dtype=torch.float32,
        ),
        "dwell_norm": torch.tensor(
            [math.log1p(float(row["dwell_seconds"])) / DWELL_SCALE for row in rows],
            dtype=torch.float32,
        ),
        "raw_dwell": torch.tensor([float(row["dwell_seconds"]) for row in rows], dtype=torch.float32),
        "n_rows": n_rows,
    }


class MultiTaskRanker(nn.Module):
    """共享底层 + 三个任务头（点击、转化、停留时长）。"""

    def __init__(self, n_users: int, n_items: int, n_categories: int, dim: int = 12) -> None:
        super().__init__()
        self.user_emb = nn.Embedding(n_users, dim)
        self.item_emb = nn.Embedding(n_items, dim)
        self.cat_emb = nn.Embedding(n_categories, dim)
        self.pos_emb = nn.Embedding(8, dim)
        self.shared = nn.Sequential(nn.Linear(dim, 2 * dim), nn.ReLU())
        self.click_head = nn.Linear(2 * dim, 1)
        self.convert_head = nn.Linear(2 * dim, 1)
        self.dwell_head = nn.Linear(2 * dim, 1)

    def forward(self, batch: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
        x = (
            self.user_emb(batch["user"])
            + self.item_emb(batch["item"])
            + self.cat_emb(batch["cat"])
            + self.pos_emb(batch["pos"])
        )
        hidden = self.shared(x)
        return {
            "click_logit": self.click_head(hidden).squeeze(-1),
            "convert_logit": self.convert_head(hidden).squeeze(-1),
            "dwell_pred": torch.sigmoid(self.dwell_head(hidden).squeeze(-1)),
        }


class SingleTaskCTR(nn.Module):
    """单目标基线：同结构共享底层，只训练点击头。"""

    def __init__(self, n_users: int, n_items: int, n_categories: int, dim: int = 12) -> None:
        super().__init__()
        self.user_emb = nn.Embedding(n_users, dim)
        self.item_emb = nn.Embedding(n_items, dim)
        self.cat_emb = nn.Embedding(n_categories, dim)
        self.pos_emb = nn.Embedding(8, dim)
        self.shared = nn.Sequential(nn.Linear(dim, 2 * dim), nn.ReLU())
        self.click_head = nn.Linear(2 * dim, 1)

    def forward(self, batch: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
        x = (
            self.user_emb(batch["user"])
            + self.item_emb(batch["item"])
            + self.cat_emb(batch["cat"])
            + self.pos_emb(batch["pos"])
        )
        hidden = self.shared(x)
        return {"click_logit": self.click_head(hidden).squeeze(-1)}


@dataclass(frozen=True)
class MultiTaskResult:
    """一次多目标/单目标对照结果（val 上评估）。"""

    model: str
    n_train: int
    n_val: int
    n_val_convert_known: int
    click_auc: float | None
    click_log_loss: float
    convert_auc: float | None
    convert_log_loss: float | None
    dwell_mae: float | None
    dwell_rmse: float | None
    click_convert_rank_corr: float | None
    top20_overlap_click_vs_fusion: float | None
    train_seconds: float
    note: str = NOTE
    fusion_weights: dict[str, float] | None = None


def fusion_score(
    click_prob: torch.Tensor,
    convert_prob: torch.Tensor,
    dwell_norm: torch.Tensor,
) -> torch.Tensor:
    """固定权重融合分：w1*p_click + w2*p_click*p_convert + w3*dwell_norm（教学演示，非业务权重）。"""
    weights = FUSION_WEIGHTS
    return (
        weights["click"] * click_prob + weights["convert"] * click_prob * convert_prob + weights["dwell"] * dwell_norm
    )


def _masked_bce(logits: torch.Tensor, target: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    loss = nn.functional.binary_cross_entropy_with_logits(logits, target, reduction="none")
    return (loss * mask).sum() / mask.sum().clamp(min=1.0)


def _fit(model: nn.Module, train: dict[str, Any], *, epochs: int, seed: int, multitask: bool) -> float:
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.03)
    started = time.perf_counter()
    model.train()
    for _ in range(epochs):
        optimizer.zero_grad()
        out = model(train)
        loss = nn.functional.binary_cross_entropy_with_logits(out["click_logit"], train["click"])
        if multitask:
            loss = loss + _masked_bce(out["convert_logit"], train["converted"], train["convert_mask"])
            loss = loss + nn.functional.mse_loss(out["dwell_pred"], train["dwell_norm"])
        loss.backward()
        optimizer.step()
    return time.perf_counter() - started


def _metrics_for(model: nn.Module, data: dict[str, Any], multitask: bool) -> dict[str, Any]:
    model.eval()
    with torch.no_grad():
        out = model(data)
        click_prob = torch.sigmoid(out["click_logit"])
        probs = click_prob.tolist()
        click_labels = [int(value) for value in data["click"].tolist()]
        result: dict[str, Any] = {
            "click_auc": roc_auc_score(click_labels, probs),
            "click_log_loss": round(ctr_log_loss(click_labels, probs), 4),
            "convert_auc": None,
            "convert_log_loss": None,
            "dwell_mae": None,
            "dwell_rmse": None,
            "click_convert_rank_corr": None,
            "top20_overlap_click_vs_fusion": None,
        }
        if not multitask:
            return result
        mask = data["convert_mask"] > 0.5
        mask_list = [bool(value) for value in mask.tolist()]
        convert_prob = torch.sigmoid(out["convert_logit"])
        if any(mask_list):
            conv_scores = [float(v) for v, keep in zip(convert_prob.tolist(), mask_list) if keep]
            conv_labels = [int(v) for v, keep in zip(data["converted"].tolist(), mask_list) if keep]
            click_on_mask = [float(v) for v, keep in zip(out["click_logit"].tolist(), mask_list) if keep]
            result["convert_auc"] = roc_auc_score(conv_labels, conv_scores)
            result["convert_log_loss"] = round(ctr_log_loss(conv_labels, conv_scores), 4)
            corr = rank_correlation(conv_scores, click_on_mask)
            result["click_convert_rank_corr"] = round(corr, 4) if corr is not None else None
            fused = fusion_score(click_prob, convert_prob, out["dwell_pred"])
            top_k = min(20, len(probs))
            top_click = sorted(range(len(probs)), key=lambda i: (-probs[i], i))[:top_k]
            top_fused = sorted(range(len(probs)), key=lambda i: (-float(fused[i]), i))[:top_k]
            result["top20_overlap_click_vs_fusion"] = round(len(set(top_click) & set(top_fused)) / top_k, 4)
        actual = [float(v) for v in data["raw_dwell"].tolist()]
        pred_norm = out["dwell_pred"].tolist()
        predicted = [float(min(math.expm1(float(v) * DWELL_SCALE), MAX_DWELL)) for v in pred_norm]
        dwell_metrics = dwell_regression_metrics(actual, predicted)["metrics"]
        result["dwell_mae"] = round(float(dwell_metrics["mae"]), 2)
        result["dwell_rmse"] = round(float(dwell_metrics["rmse"]), 2)
        return result


def evaluate_multitask(
    demo: DemoData,
    *,
    dim: int = 12,
    epochs: int = 60,
    seed: int = 5305,
) -> list[MultiTaskResult]:
    """在多标签合成数据上对照：单目标 CTR 与共享底层三目标模型。"""
    index = build_index(demo)
    train_rows = _build_rows(demo, index, "train")
    val_rows = _build_rows(demo, index, "val")
    n_users = len(demo.users)
    n_items = len(demo.items)
    n_categories = max(int(row["category"]) for row in demo.items) + 1
    n_val_known = int(val_rows["convert_mask"].sum().item())

    results: list[MultiTaskResult] = []
    for name, model_cls, multitask in (
        ("single_task_ctr", SingleTaskCTR, False),
        ("multitask", MultiTaskRanker, True),
    ):
        torch.manual_seed(seed)
        model = model_cls(n_users, n_items, n_categories, dim)
        elapsed = _fit(model, train_rows, epochs=epochs, seed=seed, multitask=multitask)
        metrics = _metrics_for(model, val_rows, multitask)
        results.append(
            MultiTaskResult(
                model=name,
                n_train=train_rows["n_rows"],
                n_val=val_rows["n_rows"],
                n_val_convert_known=n_val_known if multitask else 0,
                train_seconds=round(elapsed, 3),
                fusion_weights=dict(FUSION_WEIGHTS) if multitask else None,
                **metrics,
            )
        )
    return results
