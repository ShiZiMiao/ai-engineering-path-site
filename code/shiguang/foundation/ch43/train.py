"""第 7 章训练与评估：分类器、NER tagger、指标与梯度诊断。"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass

import torch
from torch import nn

from data import (
    BIO_TAGS,
    INTENTS,
    PAD_TAG_ID,
    CharVocab,
    make_ner_loader,
    make_ticket_loader,
    make_tickets,
    split_tickets,
)
from model import LSTMClassifier, ManualRNNClassifier, RNNTagger, count_parameters
from tasks import decode_bio, span_micro_f1, span_prf_per_type


@dataclass
class TrainConfig:
    seed: int = 727
    epochs: int = 10
    batch_size: int = 32
    lr: float = 3e-3
    clip: float = 1.0
    embed_dim: int = 32
    hidden: int = 48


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


def evaluate_classifier(
    model: nn.Module,
    loader,
    use_mask: bool = True,
) -> dict[str, object]:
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
            logits = model(ids, lengths, use_mask=use_mask)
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
    if lengths_all:
        ordered = sorted(lengths_all)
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
    model_name: str = "rnn",
    config: TrainConfig | None = None,
    no_mask: bool = False,
    use_test: bool = False,
) -> dict[str, object]:
    if model_name not in {"rnn", "lstm"}:
        raise ValueError("model_name 只能是 'rnn' 或 'lstm'")
    config = config or TrainConfig()
    set_seed(config.seed)

    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    train_loader = make_ticket_loader(split.train, vocab, config.batch_size, shuffle=True)
    val_loader = make_ticket_loader(split.val, vocab, config.batch_size)
    test_loader = make_ticket_loader(split.test, vocab, config.batch_size)

    model: nn.Module
    if model_name == "rnn":
        model = ManualRNNClassifier(
            len(vocab), config.embed_dim, config.hidden, len(INTENTS), pad_id=0
        )
    else:
        model = LSTMClassifier(len(vocab), config.embed_dim, config.hidden, len(INTENTS), pad_id=0)

    optimizer = torch.optim.AdamW(model.parameters(), lr=config.lr)
    criterion = nn.CrossEntropyLoss()
    use_mask = not no_mask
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
            logits = model(ids, lengths, use_mask=use_mask)
            loss = criterion(logits, labels)
            loss.backward()
            if config.clip > 0:
                nn.utils.clip_grad_norm_(model.parameters(), config.clip)
            optimizer.step()
            train_loss += float(loss.item()) * labels.size(0)
            train_total += labels.size(0)

        val = evaluate_classifier(model, val_loader, use_mask=use_mask)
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
    final_val = evaluate_classifier(model, val_loader, use_mask=use_mask)
    final_test = evaluate_classifier(model, test_loader, use_mask=use_mask) if use_test else None

    return {
        "model_name": model_name,
        "parameters": count_parameters(model),
        "vocab_size": len(vocab),
        "use_mask": use_mask,
        "best_epoch": best_epoch,
        "history": history,
        "val": final_val,
        "test": final_test,
        "config": config,
    }


def _shift_tags(tags: torch.Tensor, shift: int) -> torch.Tensor:
    if shift <= 0:
        return tags
    shifted = torch.full_like(tags, PAD_TAG_ID)
    shifted[:, : tags.size(1) - shift] = tags[:, shift:]
    return shifted


def evaluate_tagger(model: nn.Module, loader) -> dict[str, object]:
    model.eval()
    criterion = nn.CrossEntropyLoss(ignore_index=PAD_TAG_ID)
    loss_sum = 0.0
    total_tokens = 0
    correct = 0
    o_tokens = 0
    gold_spans: list[tuple[int, int, str]] = []
    pred_spans: list[tuple[int, int, str]] = []

    with torch.no_grad():
        for ids, lengths, _mask, tags in loader:
            logits = model(ids, lengths)
            loss = criterion(logits.reshape(-1, len(BIO_TAGS)), tags.reshape(-1))
            preds = logits.argmax(dim=-1)
            valid = tags != PAD_TAG_ID
            valid_count = int(valid.sum().item())
            loss_sum += float(loss.item()) * valid_count
            total_tokens += valid_count
            correct += int(((preds == tags) & valid).sum().item())
            o_tokens += int(((tags == 0) & valid).sum().item())
            for row in range(ids.size(0)):
                length = int(lengths[row].item())
                gold = [BIO_TAGS[int(tag)] for tag in tags[row, :length].tolist()]
                predicted = [BIO_TAGS[int(tag)] for tag in preds[row, :length].tolist()]
                gold_spans.extend(decode_bio(gold))
                pred_spans.extend(decode_bio(predicted))

    micro = span_micro_f1(gold_spans, pred_spans)
    return {
        "loss": loss_sum / max(total_tokens, 1),
        "token_accuracy": correct / max(total_tokens, 1),
        "all_o_accuracy": o_tokens / max(total_tokens, 1),
        "span_micro": micro,
        "span_per_type": span_prf_per_type(gold_spans, pred_spans),
        "count": total_tokens,
    }


def train_tagger(
    config: TrainConfig | None = None,
    shift: int = 0,
    use_test: bool = False,
) -> dict[str, object]:
    config = config or TrainConfig(seed=737)
    set_seed(config.seed)

    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    train_loader = make_ner_loader(split.train, vocab, config.batch_size, shuffle=True)
    val_loader = make_ner_loader(split.val, vocab, config.batch_size)
    test_loader = make_ner_loader(split.test, vocab, config.batch_size)

    model = RNNTagger(len(vocab), len(BIO_TAGS), config.embed_dim, config.hidden, pad_id=0)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.lr)
    criterion = nn.CrossEntropyLoss(ignore_index=PAD_TAG_ID)
    best_state = copy.deepcopy(model.state_dict())
    best_epoch = 0
    best_f1 = -1.0
    history: list[dict[str, float | int]] = []

    for epoch in range(1, config.epochs + 1):
        model.train()
        train_loss = 0.0
        train_total = 0
        for ids, lengths, _mask, tags in train_loader:
            optimizer.zero_grad()
            logits = model(ids, lengths)
            shifted = _shift_tags(tags, shift)
            loss = criterion(logits.reshape(-1, len(BIO_TAGS)), shifted.reshape(-1))
            loss.backward()
            if config.clip > 0:
                nn.utils.clip_grad_norm_(model.parameters(), config.clip)
            optimizer.step()
            valid_count = int((tags != PAD_TAG_ID).sum().item())
            train_loss += float(loss.item()) * valid_count
            train_total += valid_count

        val = evaluate_tagger(model, val_loader)
        val_f1 = float(val["span_micro"]["f1"])
        history.append(
            {
                "epoch": epoch,
                "train_loss": train_loss / max(train_total, 1),
                "val_loss": float(val["loss"]),
                "val_span_f1": val_f1,
            }
        )
        if val_f1 > best_f1:
            best_f1 = val_f1
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())

    model.load_state_dict(best_state)
    final_val = evaluate_tagger(model, val_loader)
    final_test = evaluate_tagger(model, test_loader) if use_test else None

    return {
        "parameters": count_parameters(model),
        "vocab_size": len(vocab),
        "best_epoch": best_epoch,
        "history": history,
        "val": final_val,
        "test": final_test,
        "shift": shift,
        "config": config,
    }


def _gradient_norm(
    kind: str, length: int, seed: int, hidden: int = 32, input_dim: int = 16
) -> float:
    torch.manual_seed(seed)
    x = torch.randn(1, length, input_dim)
    if kind == "rnn":
        cell = nn.RNNCell(input_dim, hidden)
        h = torch.zeros(1, hidden, requires_grad=True)
        h0 = h
        for index in range(length):
            h = cell(x[:, index], h)
        (grad,) = torch.autograd.grad(h.sum(), h0)
    else:
        cell = nn.LSTMCell(input_dim, hidden)
        h = torch.zeros(1, hidden, requires_grad=True)
        c = torch.zeros(1, hidden)
        h0 = h
        for index in range(length):
            h, c = cell(x[:, index], (h, c))
        (grad,) = torch.autograd.grad(h.sum(), h0)
    return float(grad.norm().item())


def gradient_norms(
    lengths: tuple[int, ...] = (20, 50, 100, 200), seed: int = 747
) -> list[dict[str, float | int | str]]:
    rows: list[dict[str, float | int | str]] = []
    for length in lengths:
        for kind in ("rnn", "lstm"):
            rows.append(
                {
                    "kind": kind,
                    "length": length,
                    "grad_norm": _gradient_norm(kind, length, seed),
                }
            )
    return rows
