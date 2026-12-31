"""Train the chapter 17 mean-pooled bi-encoder with InfoNCE."""

from __future__ import annotations

import copy
import json
import random
from dataclasses import asdict, dataclass
from pathlib import Path

import torch

import data as datamod
import encoder as encodermod
import evaluate as evalm
import losses
import text as textmod


@dataclass
class TrainConfig:
    gen_seed: int = 1701
    split_seed: int = 1702
    train_seed: int = 1703
    baseline_seed: int = 1704
    embed_dim: int = 64
    max_len: int = 64
    batch_size: int = 32
    epochs: int = 30
    smoke_epochs: int = 2
    lr: float = 0.001
    tau: float = 0.07
    patience: int = 5
    hard_negatives: bool = True

    @classmethod
    def from_json(cls, path: Path) -> TrainConfig:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return cls(**payload)


def build_vocab(train_listings: list[datamod.Listing]) -> dict[str, int]:
    texts = [textmod.listing_text(item.title, item.desc) for item in train_listings]
    return textmod.build_vocab(texts)


def family_to_index(listings: list[datamod.Listing]) -> dict[str, int]:
    families = sorted({item.family_id for item in listings})
    return {family: index for index, family in enumerate(families)}


def hard_negative_map(train_listings: list[datamod.Listing]) -> dict[str, datamod.Listing]:
    grams = {
        item.listing_id: textmod.char_ngrams(textmod.listing_text(item.title, item.desc))
        for item in train_listings
    }
    result: dict[str, datamod.Listing] = {}
    for anchor in train_listings:
        best: datamod.Listing | None = None
        best_score = -1.0
        for candidate in train_listings:
            if candidate.family_id == anchor.family_id:
                continue
            score = textmod.jaccard(grams[anchor.listing_id], grams[candidate.listing_id])
            if score > best_score or (
                score == best_score and best is not None and candidate.listing_id < best.listing_id
            ):
                best = candidate
                best_score = score
        if best is not None:
            result[anchor.listing_id] = best
    return result


def make_batches(
    pairs: list[tuple[datamod.Listing, datamod.Listing]],
    batch_size: int,
    rng: random.Random,
) -> list[list[tuple[datamod.Listing, datamod.Listing]]]:
    shuffled = pairs[:]
    rng.shuffle(shuffled)
    batches: list[list[tuple[datamod.Listing, datamod.Listing]]] = []
    batch: list[tuple[datamod.Listing, datamod.Listing]] = []
    used_anchors: set[str] = set()
    for anchor, positive in shuffled:
        if anchor.listing_id in used_anchors:
            continue
        batch.append((anchor, positive))
        used_anchors.add(anchor.listing_id)
        if len(batch) == batch_size:
            batches.append(batch)
            batch = []
            used_anchors = set()
    if batch:
        batches.append(batch)
    return batches


def _loss_for_batch(
    model: encodermod.MeanPoolEncoder,
    batch: list[tuple[datamod.Listing, datamod.Listing]],
    hard_map: dict[str, datamod.Listing],
    vocab: dict[str, int],
    family_index: dict[str, int],
    config: TrainConfig,
) -> torch.Tensor:
    anchor_texts = [textmod.listing_text(item.title, item.desc) for item, _ in batch]
    positive_texts = [textmod.listing_text(item.title, item.desc) for _, item in batch]
    anchors = model(
        torch.tensor(
            [textmod.encode(text, vocab, config.max_len) for text in anchor_texts],
            dtype=torch.long,
        )
    )
    positives = model(
        torch.tensor(
            [textmod.encode(text, vocab, config.max_len) for text in positive_texts],
            dtype=torch.long,
        )
    )
    candidate_parts = [positives]
    candidate_families = [family_index[item.family_id] for _, item in batch]
    if config.hard_negatives:
        hard_items = [hard_map[anchor.listing_id] for anchor, _ in batch]
        hard_texts = [textmod.listing_text(item.title, item.desc) for item in hard_items]
        hard_tensor = model(
            torch.tensor(
                [textmod.encode(text, vocab, config.max_len) for text in hard_texts],
                dtype=torch.long,
            )
        )
        candidate_parts.append(hard_tensor)
        candidate_families.extend(family_index[item.family_id] for item in hard_items)
    candidates = torch.cat(candidate_parts, dim=0)
    positive_index = torch.arange(len(batch), dtype=torch.long)
    anchor_families = torch.tensor(
        [family_index[anchor.family_id] for anchor, _ in batch], dtype=torch.long
    )
    candidate_family_tensor = torch.tensor(candidate_families, dtype=torch.long)
    return losses.info_nce(
        anchors,
        candidates,
        positive_index,
        anchor_families,
        candidate_family_tensor,
        tau=config.tau,
    )


def train_model(
    split_mode: str = "family",
    epochs: int | None = None,
    config: TrainConfig | None = None,
    verbose: bool = True,
    evaluate_test: bool = False,
) -> dict[str, object]:
    config = config or TrainConfig()
    epochs = config.epochs if epochs is None else epochs
    random.seed(config.train_seed)
    torch.manual_seed(config.train_seed)
    torch.set_num_threads(1)
    listings, families = datamod.make_dataset(seed=config.gen_seed)
    if split_mode == "family":
        mapping = datamod.family_split(families, seed=config.split_seed)
        train = datamod.family_select(listings, mapping, "train")
        val = datamod.family_select(listings, mapping, "val")
        test = datamod.family_select(listings, mapping, "test")
    elif split_mode == "item":
        mapping = datamod.item_split(listings, seed=config.split_seed)
        train = datamod.select_split(listings, mapping, "train")
        val = datamod.select_split(listings, mapping, "val")
        test = datamod.select_split(listings, mapping, "test")
    else:
        raise ValueError("split_mode must be 'family' or 'item'")

    vocab = build_vocab(train)
    index = family_to_index(listings)
    model = encodermod.MeanPoolEncoder(len(vocab), dim=config.embed_dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=config.lr)
    hard_map = hard_negative_map(train)
    pairs = datamod.positive_pairs(train)
    rng = random.Random(config.train_seed)
    history: list[dict[str, float | int]] = []
    best_state = copy.deepcopy(model.state_dict())
    best_val = -1.0
    best_epoch = 0
    stale = 0
    for epoch in range(1, epochs + 1):
        model.train()
        batches = make_batches(pairs, config.batch_size, rng)
        total_loss = 0.0
        for batch in batches:
            optimizer.zero_grad()
            loss = _loss_for_batch(model, batch, hard_map, vocab, index, config)
            loss.backward()
            optimizer.step()
            total_loss += float(loss.item())
        val_metrics = evalm.evaluate_model(model, val, vocab, config.max_len)
        mean_loss = total_loss / max(len(batches), 1)
        history.append(
            {
                "epoch": epoch,
                "train_loss": mean_loss,
                "val_recall@1": float(val_metrics["recall@1"]),
                "val_recall@5": float(val_metrics["recall@5"]),
                "val_mrr": float(val_metrics["mrr"]),
            }
        )
        if verbose:
            print(
                f"epoch={epoch} loss={mean_loss:.4f} "
                f"val_recall@1={val_metrics['recall@1']:.4f} "
                f"val_recall@5={val_metrics['recall@5']:.4f}"
            )
        if float(val_metrics["recall@1"]) > best_val:
            best_val = float(val_metrics["recall@1"])
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())
            stale = 0
        else:
            stale += 1
            if stale >= config.patience:
                break
    model.load_state_dict(best_state)
    val_metrics = evalm.evaluate_model(model, val, vocab, config.max_len)
    test_metrics = (
        evalm.evaluate_model(model, test, vocab, config.max_len) if evaluate_test else None
    )
    return {
        "model": model,
        "vocab": vocab,
        "config": asdict(config),
        "history": history,
        "best_epoch": best_epoch,
        "val": val_metrics,
        "test": test_metrics,
        "train_size": len(train),
        "val_size": len(val),
        "test_size": len(test),
    }


def save_checkpoint(
    path: Path,
    model: encodermod.MeanPoolEncoder,
    vocab: dict[str, int],
    config: TrainConfig,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {"state_dict": model.state_dict(), "vocab": vocab, "config": asdict(config)},
        path,
    )


def load_checkpoint(path: Path) -> tuple[encodermod.MeanPoolEncoder, dict[str, int], dict]:
    payload = torch.load(path, map_location="cpu")
    config = TrainConfig(**payload["config"])
    model = encodermod.MeanPoolEncoder(len(payload["vocab"]), dim=config.embed_dim)
    model.load_state_dict(payload["state_dict"])
    model.eval()
    return model, payload["vocab"], payload["config"]
