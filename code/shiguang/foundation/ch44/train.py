"""第 8 章训练与评估：同一工单三分类任务上的 Transformer。"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass

import torch
from torch import nn

from data import INTENTS, CharVocab, make_ticket_loader, make_tickets, split_tickets
from model import TransformerClassifier, count_parameters


@dataclass
class TrainConfig:
    seed: int = 727
    epochs: int = 10
    batch_size: int = 32
    lr: float = 3e-4
    clip: float = 1.0
    d_model: int = 64
    n_heads: int = 4
    n_layers: int = 2
    d_ff: int = 256
    dropout: float = 0.1
    max_len: int = 64
    use_pos: bool = True
    use_scale: bool = True


def set_seed(seed: int) -> None:
    random.seed(seed)
    torch.manual_seed(seed)


def _confusion(labels: list[int], preds: list[int], num_classes: int = 3) -> list[list[int]]:
    matrix = [[0] * num_classes for _ in range(num_classes)]
    for label, pred in zip(labels, preds):
        matrix[label][pred] += 1
    return matrix


def _per_class_from_confusion(matrix: list[list[int]]) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    for index in range(len(matrix)):
        tp = matrix[index][index]
        fp = sum(matrix[row][index] for row in range(len(matrix))) - tp
        fn = sum(matrix[index]) - tp
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        rows.append({"precision": precision, "recall": recall, "f1": f1})
    return rows


def _macro_f1(per_class: list[dict[str, float]]) -> float:
    return sum(row["f1"] for row in per_class) / max(len(per_class), 1)


def evaluate_classifier(model: nn.Module, loader, config: TrainConfig) -> dict[str, object]:
    model.eval()
    criterion = nn.CrossEntropyLoss()
    loss_sum = 0.0
    total = 0
    correct = 0
    labels_all: list[int] = []
    preds_all: list[int] = []
    lengths_all: list[int] = []
    correct_all: list[bool] = []

    with torch.no_grad():
        for ids, lengths, _mask, labels in loader:
            logits = model(
                ids,
                lengths,
                use_pos=config.use_pos,
                use_scale=config.use_scale,
            )
            loss = criterion(logits, labels)
            preds = logits.argmax(dim=1)
            loss_sum += float(loss.item()) * labels.size(0)
            total += labels.size(0)
            correct += int((preds == labels).sum().item())
            labels_all.extend(labels.tolist())
            preds_all.extend(preds.tolist())
            lengths_all.extend(lengths.tolist())
            correct_all.extend((preds == labels).tolist())

    matrix = _confusion(labels_all, preds_all, len(INTENTS))
    per_class = _per_class_from_confusion(matrix)
    ordered = sorted(lengths_all)
    if ordered:
        q1 = ordered[len(ordered) // 3]
        q2 = ordered[2 * len(ordered) // 3]
        buckets: dict[str, list[bool]] = {"short": [], "medium": [], "long": []}
        for length, ok in zip(lengths_all, correct_all):
            key = "short" if length <= q1 else "medium" if length <= q2 else "long"
            buckets[key].append(ok)
        thresholds = (q1, q2)
    else:
        buckets = {"short": [], "medium": [], "long": []}
        thresholds = (0, 0)

    return {
        "loss": loss_sum / max(total, 1),
        "accuracy": correct / max(total, 1),
        "macro_f1": _macro_f1(per_class),
        "per_class": per_class,
        "confusion": matrix,
        "buckets": {
            key: (sum(values) / len(values) if values else None) for key, values in buckets.items()
        },
        "bucket_thresholds": thresholds,
        "count": total,
    }


def train_classifier(
    config: TrainConfig | None = None,
    use_test: bool = False,
) -> dict[str, object]:
    config = config or TrainConfig()
    set_seed(config.seed)

    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    train_loader = make_ticket_loader(split.train, vocab, config.batch_size, shuffle=True)
    val_loader = make_ticket_loader(split.val, vocab, config.batch_size)
    test_loader = make_ticket_loader(split.test, vocab, config.batch_size)

    model = TransformerClassifier(
        len(vocab),
        num_classes=len(INTENTS),
        d_model=config.d_model,
        n_heads=config.n_heads,
        n_layers=config.n_layers,
        d_ff=config.d_ff,
        max_len=config.max_len,
        dropout=config.dropout,
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.lr)
    criterion = nn.CrossEntropyLoss()

    best_state = copy.deepcopy(model.state_dict())
    best_epoch = 0
    best_accuracy = -1.0
    history: list[dict[str, float | int]] = []

    for epoch in range(1, config.epochs + 1):
        model.train()
        train_loss = 0.0
        train_total = 0
        for ids, lengths, _mask, labels in train_loader:
            optimizer.zero_grad()
            logits = model(
                ids,
                lengths,
                use_pos=config.use_pos,
                use_scale=config.use_scale,
            )
            loss = criterion(logits, labels)
            loss.backward()
            if config.clip > 0:
                nn.utils.clip_grad_norm_(model.parameters(), config.clip)
            optimizer.step()
            train_loss += float(loss.item()) * labels.size(0)
            train_total += labels.size(0)

        val = evaluate_classifier(model, val_loader, config)
        history.append(
            {
                "epoch": epoch,
                "train_loss": train_loss / max(train_total, 1),
                "val_loss": float(val["loss"]),
                "val_accuracy": float(val["accuracy"]),
                "val_macro_f1": float(val["macro_f1"]),
            }
        )
        if float(val["accuracy"]) > best_accuracy:
            best_accuracy = float(val["accuracy"])
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())

    model.load_state_dict(best_state)
    final_val = evaluate_classifier(model, val_loader, config)
    final_test = evaluate_classifier(model, test_loader, config) if use_test else None

    return {
        "parameters": count_parameters(model),
        "vocab_size": len(vocab),
        "best_epoch": best_epoch,
        "history": history,
        "val": final_val,
        "test": final_test,
        "config": config,
        "data": {
            "tickets": len(tickets),
            "train": len(split.train),
            "val": len(split.val),
            "test": len(split.test),
        },
    }
