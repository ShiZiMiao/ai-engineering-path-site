"""Route baselines and comparison for P3: seller, CNN, OCR, VLM cost model."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import VLM_ASSUMPTIONS
from data import load_gold, load_images, load_items
from metrics import accuracy, item_consistency, joint_exact, per_class_recall, wilson_interval

DIMS = ("category", "color", "condition")


def _items(data_dir: Path) -> dict[str, dict[str, str]]:
    return {row["item_id"]: row for row in load_items(data_dir)}


def seller_predictions(
    data_dir: Path, split: str = "test", gold_path: Path | None = None
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Use the constructed seller fields as the no-image baseline."""
    items = _items(data_dir)
    images = [row for row in load_images(data_dir) if row["split"] == split]
    gold = load_gold(gold_path) if gold_path is not None else {}
    rows: list[dict[str, str]] = []
    preds: list[dict[str, str]] = []
    for image in images:
        item = items[image["item_id"]]
        label_source = gold.get(image["image_id"], item)
        rows.append(
            {
                "image_id": image["image_id"],
                "item_id": image["item_id"],
                "category": label_source["category"],
                "color": label_source["color"],
                "condition": label_source["condition"],
                "text": label_source.get("text", ""),
            }
        )
        preds.append(
            {
                "category": item["seller_category"],
                "color": item["seller_color"],
                "condition": item["seller_condition"],
                "text": item["seller_text"],
            }
        )
    return rows, preds


def combine_cnn_ocr(
    rows: list[dict[str, str]],
    cnn_preds: list[dict[str, str]],
    ocr_preds: dict[str, str],
) -> list[dict[str, str]]:
    """CNN predicts the three attributes; OCR fills the text field."""
    combined: list[dict[str, str]] = []
    for row, cnn in zip(rows, cnn_preds):
        combined.append(
            {
                "category": cnn["category"],
                "color": cnn["color"],
                "condition": cnn["condition"],
                "text": ocr_preds.get(row["image_id"], ""),
                "confidence": str(cnn.get("confidence", "")),
            }
        )
    return combined


def evaluate_predictions(
    rows: list[dict[str, str]],
    preds: list[dict[str, str]],
    dims: tuple[str, ...] = DIMS,
) -> dict[str, Any]:
    """Per-dimension and joint metrics plus Wilson interval and item consistency.

    The ``text`` dimension is scored only on rows whose gold text is non-empty;
    otherwise empty non-text predictions would be counted as errors and the
    same routes file would show two different "text accuracies".
    """
    hits = sum(
        1 for row, pred in zip(rows, preds) if all(pred.get(dim, "") == row[dim] for dim in dims)
    )
    low, high = wilson_interval(hits, len(rows))
    per_dim: dict[str, float] = {}
    per_class: dict[str, dict[str, float]] = {}
    for dim in dims:
        indices = (
            [i for i, row in enumerate(rows) if row["text"]]
            if dim == "text"
            else list(range(len(rows)))
        )
        per_dim[dim] = accuracy(
            [rows[i][dim] for i in indices], [preds[i].get(dim, "") for i in indices]
        )
        per_class[dim] = per_class_recall(
            [rows[i][dim] for i in indices],
            [preds[i].get(dim, "") for i in indices],
            sorted({rows[i][dim] for i in indices}),
        )
    return {
        "n": len(rows),
        "per_dim": per_dim,
        "per_class_recall": per_class,
        "joint": joint_exact(rows, preds, dims),
        "joint_ci": [low, high],
        "item_consistency": item_consistency(rows, preds),
    }


def text_metrics(rows: list[dict[str, str]], preds: list[dict[str, str]]) -> dict[str, Any]:
    subset = [(row, pred) for row, pred in zip(rows, preds) if row["text"]]
    n = len(subset)
    if not n:
        return {"n": 0, "exact": 0.0, "char_acc": 0.0}
    exact = sum(1 for row, pred in subset if pred.get("text", "") == row["text"]) / n
    char_hits = 0
    char_total = 0
    for row, pred in subset:
        pred_text = pred.get("text", "")
        char_total += len(row["text"])
        if len(pred_text) == len(row["text"]):
            char_hits += sum(1 for a, b in zip(row["text"], pred_text) if a == b)
    return {
        "n": n,
        "exact": exact,
        "char_acc": char_hits / char_total if char_total else 0.0,
    }


def vlm_cost_model(n_images: int = 1000) -> dict[str, float | int | str]:
    """Arithmetic token estimate; no price, model name, or measured accuracy."""
    image_tokens = VLM_ASSUMPTIONS["image_tokens_per_image"] * n_images
    output_tokens = VLM_ASSUMPTIONS["output_tokens_per_image"] * n_images
    retry = VLM_ASSUMPTIONS["retry_rate"]
    total = (image_tokens + output_tokens) * (1.0 + retry)
    return {
        "n_images": n_images,
        "image_tokens_per_image": VLM_ASSUMPTIONS["image_tokens_per_image"],
        "image_tokens": image_tokens,
        "output_tokens": output_tokens,
        "retry_rate": retry,
        "total_tokens": total,
        "accuracy": "未实测",
        "cost": "估算（按 p_in/p_out 单价填公式）",
    }


def route_table(
    data_dir: Path,
    cnn_metrics: dict[str, Any],
    ocr_metrics: dict[str, Any],
    seller_metrics: dict[str, Any],
    combined_metrics: dict[str, Any],
    combined_text: dict[str, Any],
) -> list[dict[str, Any]]:
    """One row per route; coverage differs, so joint numbers are not always comparable."""
    vlm = vlm_cost_model()
    return [
        {
            "route": "seller 手填（构造基线）",
            "coverage": "category/color/condition",
            "needs_labels": "无（卖家填写）",
            "joint": seller_metrics["joint"],
            "joint_dims": "三维",
            "per_dim": seller_metrics["per_dim"],
            "text_exact": None,
            "accuracy_type": "本机实测（构造基线）",
        },
        {
            "route": "CNN 自训",
            "coverage": "category/color/condition",
            "needs_labels": "72 个 train item",
            "joint": cnn_metrics["test_joint"],
            "joint_dims": "三维",
            "per_dim": cnn_metrics["per_dim"],
            "text_exact": None,
            "accuracy_type": "本机实测",
        },
        {
            "route": "OCR + 规则",
            "coverage": "text（文字子集）",
            "needs_labels": "文字子集人工核对",
            "joint": None,
            "joint_dims": None,
            "per_dim": {},
            "text_exact": ocr_metrics["test_exact"],
            "accuracy_type": "本机实测（仅文字子集）",
        },
        {
            "route": "CNN + OCR",
            "coverage": "category/color/condition + text",
            "needs_labels": "72 个 train item + 文字核对",
            "joint": combined_metrics["joint"],
            "joint_dims": "四维",
            "per_dim": combined_metrics["per_dim"],
            "text_exact": combined_text["exact"],
            "accuracy_type": "本机实测",
        },
        {
            "route": "VLM",
            "coverage": "开放描述/兜底（理论上 3 维 + text）",
            "needs_labels": "无（预训练）",
            "joint": None,
            "joint_dims": None,
            "per_dim": {},
            "text_exact": None,
            "accuracy_type": "未实测（成本模型 + 构造示例）",
            "vlm_tokens_per_1000": vlm["total_tokens"],
        },
    ]


def write_route_table(out_dir: Path, rows: list[dict[str, Any]]) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "routes.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
