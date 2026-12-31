"""Tiny CLIP: symmetric InfoNCE, training, retrieval, and zero-shot scoring."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from config import candidate_captions
from data import load_image
from imageenc import build_encoder
from metrics import accuracy
from textenc import TextEncoder, build_vocab, encode_text


class CLIPModel(nn.Module):
    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 64,
        encoder: str = "cnn",
        image_size: int = 64,
        temperature: float = 0.07,
    ) -> None:
        super().__init__()
        self.image_encoder = build_encoder(encoder, embed_dim, image_size)
        self.text_encoder = TextEncoder(vocab_size, embed_dim)
        self.logit_scale = nn.Parameter(torch.tensor(math.log(1.0 / temperature)))

    def forward(self, images: torch.Tensor, tokens: torch.Tensor) -> tuple[torch.Tensor, ...]:
        image_emb = self.image_encoder(images)
        text_emb = self.text_encoder(tokens)
        return image_emb, text_emb, self.logit_scale


def clip_loss(
    image_emb: torch.Tensor, text_emb: torch.Tensor, logit_scale: torch.Tensor
) -> tuple[torch.Tensor, torch.Tensor]:
    """Symmetric InfoNCE: rows are images, columns are texts."""
    scale = logit_scale.clamp(0.0, math.log(100.0)).exp()
    logits = scale * image_emb @ text_emb.T
    labels = torch.arange(image_emb.shape[0])
    loss = 0.5 * (F.cross_entropy(logits, labels) + F.cross_entropy(logits.T, labels))
    return loss, logits


def rows_to_tensors(
    rows: list[dict[str, Any]], vocab: list[str], image_size: int
) -> tuple[torch.Tensor, torch.Tensor]:
    images = []
    tokens = []
    for row in rows:
        image = row.get("image")
        if image is None:
            image = load_image(row["path"], image_size)
        images.append(image)
        tokens.append(encode_text(row["caption"], vocab))
    image_tensor = torch.from_numpy(np.stack(images)).permute(0, 3, 1, 2).float() / 255.0
    return image_tensor, torch.tensor(tokens, dtype=torch.long)


def _validation_loss(
    model: CLIPModel, images: torch.Tensor, tokens: torch.Tensor, batch_size: int
) -> float:
    was_training = model.training
    model.eval()
    total = 0.0
    count = 0
    with torch.no_grad():
        for start in range(0, images.shape[0], batch_size):
            image_batch = images[start : start + batch_size]
            text_batch = tokens[start : start + batch_size]
            image_emb, text_emb, logit_scale = model(image_batch, text_batch)
            loss, _ = clip_loss(image_emb, text_emb, logit_scale)
            total += float(loss) * image_batch.shape[0]
            count += image_batch.shape[0]
    if was_training:
        model.train()
    return total / max(count, 1)


def train_clip(
    rows: list[dict[str, Any]],
    config: dict[str, Any],
    seed: int,
    encoder: str = "cnn",
    epochs: int | None = None,
    val_rows: list[dict[str, Any]] | None = None,
    temperature: float | None = None,
    batch_size: int | None = None,
) -> tuple[CLIPModel, list[str], list[dict]]:
    torch.manual_seed(seed)
    np.random.seed(seed)
    texts = [row["caption"] for row in rows] + list(config["templates"])
    vocab = build_vocab(texts)
    init_temperature = float(
        config.get("temperature", 0.07) if temperature is None else temperature
    )
    model = CLIPModel(
        len(vocab), int(config["embed_dim"]), encoder, int(config["image_size"]), init_temperature
    )
    images, tokens = rows_to_tensors(rows, vocab, int(config["image_size"]))
    val_images = val_tokens = None
    if val_rows:
        val_images, val_tokens = rows_to_tensors(val_rows, vocab, int(config["image_size"]))
    optimizer = torch.optim.AdamW(model.parameters(), lr=float(config["lr"]))
    epochs = int(config["epochs"] if epochs is None else epochs)
    batch_size = int(config["batch_size"] if batch_size is None else batch_size)
    generator = torch.Generator().manual_seed(seed)
    log: list[dict] = []
    model.train()
    for epoch in range(1, epochs + 1):
        order = torch.randperm(len(rows), generator=generator)
        running = 0.0
        batches = 0
        for start in range(0, len(rows), batch_size):
            index = order[start : start + batch_size]
            if len(index) < 2:
                continue
            image_batch = images[index]
            text_batch = tokens[index]
            image_emb, text_emb, logit_scale = model(image_batch, text_batch)
            loss, _ = clip_loss(image_emb, text_emb, logit_scale)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            running += float(loss.detach())
            batches += 1
        item = {"epoch": epoch, "loss": round(running / max(batches, 1), 6)}
        if val_images is not None:
            item["val_loss"] = round(_validation_loss(model, val_images, val_tokens, batch_size), 6)
        log.append(item)
    return model, vocab, log


def save_artifacts(
    model: CLIPModel, vocab: list[str], config: dict[str, Any], seed: int, artifacts_dir: Path
) -> None:
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    checkpoint = {
        "state_dict": model.state_dict(),
        "vocab": vocab,
        "config": {k: v for k, v in config.items() if k != "root"},
        "seed": seed,
    }
    torch.save(checkpoint, artifacts_dir / "model.pt")
    artifact_config = {
        "encoder": config.get("encoder", "cnn"),
        "embed_dim": config["embed_dim"],
        "image_size": config["image_size"],
        "seed": seed,
        "temperature": config.get("temperature", 0.07),
        "templates": config["templates"],
    }
    (artifacts_dir / "config.json").write_text(
        json.dumps(artifact_config, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    labels = {
        "categories": config["categories"],
        "colors": config["colors"],
        "conditions": config["conditions"],
        "templates": config["templates"],
        "candidates": candidate_captions(config, 0),
    }
    (artifacts_dir / "labels.json").write_text(
        json.dumps(labels, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def load_artifacts(artifacts_dir: Path) -> tuple[CLIPModel, list[str], dict[str, Any], int]:
    checkpoint = torch.load(artifacts_dir / "model.pt", map_location="cpu", weights_only=True)
    config = checkpoint["config"]
    model = CLIPModel(
        len(checkpoint["vocab"]),
        int(config["embed_dim"]),
        config.get("encoder", "cnn"),
        int(config["image_size"]),
        float(config.get("temperature", 0.07)),
    )
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint["vocab"], config, int(checkpoint["seed"])


@torch.no_grad()
def encode_images(model: CLIPModel, rows: list[dict[str, Any]], image_size: int) -> torch.Tensor:
    images = []
    for row in rows:
        image = row.get("image")
        if image is None:
            image = load_image(row["path"], image_size)
        images.append(image)
    tensor = torch.from_numpy(np.stack(images)).permute(0, 3, 1, 2).float() / 255.0
    return model.image_encoder(tensor)


@torch.no_grad()
def encode_texts(model: CLIPModel, texts: list[str], vocab: list[str]) -> torch.Tensor:
    tokens = torch.tensor([encode_text(text, vocab) for text in texts], dtype=torch.long)
    return model.text_encoder(tokens)


@torch.no_grad()
def retrieval_metrics(
    model: CLIPModel, rows: list[dict[str, Any]], vocab: list[str], config: dict[str, Any]
) -> dict[str, float | int]:
    """Retrieval with unique captions, so repeated captions do not break ranks.

    image->text: each image ranks 24 unique attribute captions.
    text->image: each unique test combo ranks the test images; a hit means
    top-k contains any image of that combo.
    """
    candidates = candidate_captions(config, 0)
    index = {(c["category"], c["color"], c["condition"]): i for i, c in enumerate(candidates)}
    image_emb = encode_images(model, rows, int(config["image_size"]))
    text_emb = encode_texts(model, [c["text"] for c in candidates], vocab)
    similarity = (image_emb @ text_emb.T).cpu().numpy()
    true_index = np.array([index[(r["category"], r["color"], r["condition"])] for r in rows])
    order = np.argsort(-similarity, axis=1)

    def image_hit(k: int) -> float:
        return float(np.mean([true_index[i] in order[i, :k] for i in range(len(rows))]))

    unique: dict[tuple[str, str, str], str] = {}
    for row in rows:
        unique.setdefault((row["category"], row["color"], row["condition"]), row["caption"])
    query_keys = list(unique)
    query_emb = encode_texts(model, [unique[key] for key in query_keys], vocab)
    query_sim = (query_emb @ image_emb.T).cpu().numpy()
    query_order = np.argsort(-query_sim, axis=1)

    def text_hit(k: int) -> float:
        hits = []
        for q, key in enumerate(query_keys):
            same = [
                i
                for i, row in enumerate(rows)
                if (row["category"], row["color"], row["condition"]) == key
            ]
            hits.append(any(i in query_order[q, :k] for i in same))
        return float(np.mean(hits))

    return {
        "image_to_text_r1": image_hit(1),
        "image_to_text_r5": image_hit(5),
        "text_to_image_r1": text_hit(1),
        "text_to_image_r5": text_hit(5),
        "image_to_text_candidates": len(candidates),
        "text_to_image_queries": len(query_keys),
    }


@torch.no_grad()
def zero_shot_scores(
    model: CLIPModel,
    rows: list[dict[str, Any]],
    vocab: list[str],
    config: dict[str, Any],
    template_index: int = 0,
) -> tuple[np.ndarray, list[dict]]:
    candidates = candidate_captions(config, template_index)
    image_emb = encode_images(model, rows, int(config["image_size"]))
    text_emb = encode_texts(model, [item["text"] for item in candidates], vocab)
    return (image_emb @ text_emb.T).cpu().numpy(), candidates


def _marginal_predictions(
    scores: np.ndarray, candidates: list[dict], key: str, labels: list[str]
) -> list[str]:
    values = []
    for value in labels:
        columns = [i for i, item in enumerate(candidates) if item[key] == value]
        values.append(scores[:, columns].max(axis=1))
    stacked = np.stack(values, axis=1)
    return [labels[i] for i in stacked.argmax(axis=1)]


def predict_attributes(
    scores: np.ndarray, candidates: list[dict], config: dict[str, Any]
) -> dict[str, list[str]]:
    """Turn a candidate-score matrix into per-dimension predictions."""
    return {
        "category": _marginal_predictions(scores, candidates, "category", config["categories"]),
        "color": _marginal_predictions(scores, candidates, "color", config["colors"]),
        "condition": _marginal_predictions(scores, candidates, "condition", config["conditions"]),
    }


def zero_shot_report(
    model: CLIPModel, rows: list[dict[str, Any]], vocab: list[str], config: dict[str, Any]
) -> dict[str, Any]:
    report: dict[str, Any] = {"templates": []}
    true_cat = [row["category"] for row in rows]
    true_col = [row["color"] for row in rows]
    true_cond = [row["condition"] for row in rows]
    true_joint = [f"{r['category']}|{r['color']}|{r['condition']}" for r in rows]
    for template_index, _ in enumerate(config["templates"]):
        scores, candidates = zero_shot_scores(model, rows, vocab, config, template_index)
        pred_cat = _marginal_predictions(scores, candidates, "category", config["categories"])
        pred_col = _marginal_predictions(scores, candidates, "color", config["colors"])
        pred_cond = _marginal_predictions(scores, candidates, "condition", config["conditions"])
        joint_index = scores.argmax(axis=1)
        pred_joint = [
            f"{candidates[i]['category']}|{candidates[i]['color']}|{candidates[i]['condition']}"
            for i in joint_index
        ]
        report["templates"].append(
            {
                "template": config["templates"][template_index],
                "category_accuracy": accuracy(pred_cat, true_cat),
                "color_accuracy": accuracy(pred_col, true_col),
                "condition_accuracy": accuracy(pred_cond, true_cond),
                "joint_accuracy": accuracy(pred_joint, true_joint),
                "category_predictions": pred_cat,
                "color_predictions": pred_col,
                "condition_predictions": pred_cond,
                "joint_predictions": pred_joint,
                "true_combos": true_joint,
            }
        )
    return report
