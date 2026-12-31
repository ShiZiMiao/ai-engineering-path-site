"""第 10 章实验：scaling 网格、数据配比、污染对照。

这些函数是教学实验，不是 P2 的训练管线：固定小语料、固定步数、CPU 可跑。
"""

from __future__ import annotations

import csv
import math
import time
from pathlib import Path
from typing import Iterable, Sequence

import torch

from data import (
    META_TEXTS,
    SEED,
    SPLIT_SEED,
    build_vocab,
    encode_documents,
    flatten_ids,
    make_corpus,
    make_heldout_corpus,
    make_heldout_documents,
    make_leaky_train,
    n_gram_overlap,
    split_documents,
    texts,
)
from lm import TinyLM, TinyLMConfig, count_parameters, evaluate_lm, train_lm

# 数据/切分/初始化 seed：写进 README、RUNS 与 DATA_NOTES，读者可复现。
MIXTURE_VOCAB_SEED = SEED + 300
HELDOUT_SEED = SEED + 400
MIXTURE_DATA_SEED = SEED + 500
CONTAMINATION_DATA_SEED = SEED + 700
CONTAMINATION_INIT_SEED = SEED + 800
MIXTURE_INIT_SEED = SEED + 900


def heads_for(d_model: int) -> int:
    return 6 if d_model % 6 == 0 and d_model >= 12 else 4


def make_config(vocab_size: int, d_model: int, n_layers: int, seq_len: int) -> TinyLMConfig:
    return TinyLMConfig(
        vocab_size=vocab_size,
        d_model=d_model,
        n_heads=heads_for(d_model),
        n_layers=n_layers,
        d_ff=d_model * 4,
        max_len=seq_len,
        dropout=0.1,
    )


def fit_power_law(points: Sequence[tuple[float, float]]) -> dict[str, float]:
    """对 (参数量, 损失) 做 log-log 直线拟合；返回斜率、截距与 R²。"""
    if len(points) < 2:
        raise ValueError("至少需要两个点")
    xs = [math.log(float(point[0])) for point in points]
    ys = [math.log(float(point[1])) for point in points]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    ss_xx = sum((x - mean_x) ** 2 for x in xs)
    if ss_xx == 0:
        raise ValueError("参数量不能全部相同")
    ss_xy = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    slope = ss_xy / ss_xx
    intercept = mean_y - slope * mean_x
    predicted = [slope * x + intercept for x in xs]
    ss_res = sum((y - p) ** 2 for y, p in zip(ys, predicted))
    ss_tot = sum((y - mean_y) ** 2 for y in ys)
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    return {"slope": float(slope), "intercept": float(intercept), "r2": r2}


def build_bundle(
    n_docs: int = 6000,
    seed: int = SEED,
    seq_len: int = 48,
    heldout_n: int = 1200,
    heldout_seed: int = HELDOUT_SEED,
):
    """train 用正常模板；val/test 用内容级 held-out 模板，3-gram 不与 train 重叠。"""
    train = make_corpus(n_docs=n_docs, seed=seed)
    heldout = make_heldout_corpus(n_docs=heldout_n, seed=heldout_seed)
    _, val, test = split_documents(heldout, val_ratio=0.5, test_ratio=0.5, seed=SPLIT_SEED)
    meta = [("meta", text) for text in META_TEXTS]
    train_with_meta = train + meta
    vocab = build_vocab(train_with_meta)
    train_ids = flatten_ids(encode_documents(vocab, train_with_meta))
    val_ids = flatten_ids(encode_documents(vocab, val))
    test_ids = flatten_ids(encode_documents(vocab, test))
    return {
        "documents": train,
        "train": train,
        "meta": meta,
        "train_with_meta": train_with_meta,
        "val": val,
        "test": test,
        "vocab": vocab,
        "train_ids": train_ids,
        "val_ids": val_ids,
        "test_ids": test_ids,
        "seq_len": seq_len,
    }


def run_scaling(
    sizes: Sequence[int] = (32, 48, 64, 96),
    n_layers: int = 2,
    steps: int = 300,
    batch_size: int = 32,
    seq_len: int = 48,
    device: str = "cpu",
    log=print,
) -> list[dict[str, float | str]]:
    """固定数据/步数，变模型宽度；返回每个尺寸的参数量与 val loss。"""
    bundle = build_bundle(seq_len=seq_len)
    rows: list[dict[str, float | str]] = []
    for d_model in sizes:
        config = make_config(len(bundle["vocab"]), d_model, n_layers, seq_len)
        torch.manual_seed(SEED)
        model = TinyLM(config)
        params = count_parameters(model)
        if log is not None:
            log(f"\n[d_model={d_model} layers={n_layers} params={params}]")
        started = time.perf_counter()
        history = train_lm(
            model,
            bundle["train_ids"],
            bundle["val_ids"],
            steps=steps,
            batch_size=batch_size,
            seq_len=seq_len,
            device=device,
            log=log,
        )
        elapsed = time.perf_counter() - started
        last = history[-1]
        rows.append(
            {
                "d_model": d_model,
                "n_layers": n_layers,
                "params": params,
                "steps": steps,
                "train_tokens": steps * batch_size * seq_len,
                "val_loss": last["val_loss"],
                "val_ppl": last["val_ppl"],
                "elapsed_s": elapsed,
            }
        )
    return rows


def run_mixture(
    weights_list: Sequence[dict[str, float]] | None = None,
    n_docs: int = 4000,
    steps: int = 250,
    batch_size: int = 32,
    seq_len: int = 48,
    device: str = "cpu",
    log=print,
) -> list[dict[str, float | str]]:
    """固定词表与验证集，变领域权重；看两个领域的 val loss 取舍。"""
    if weights_list is None:
        weights_list = [
            {"keyboard": 0.9, "earbud": 0.1, "cookware": 0.0},
            {"keyboard": 0.5, "earbud": 0.5, "cookware": 0.0},
            {"keyboard": 0.1, "earbud": 0.9, "cookware": 0.0},
        ]
    # 固定词表：三领域等权语料的训练切分；所有配比共用，避免词表变化混淆。
    vocab_bundle = build_bundle(
        n_docs=3000,
        seed=MIXTURE_VOCAB_SEED,
        seq_len=seq_len,
        heldout_n=600,
        heldout_seed=HELDOUT_SEED,
    )
    vocab = vocab_bundle["vocab"]

    val_sets: dict[str, list[int]] = {}
    for index, domain in enumerate(("keyboard", "earbud")):
        docs = make_heldout_documents(domain, n=180, seed=HELDOUT_SEED + index)
        val_sets[domain] = flatten_ids(encode_documents(vocab, docs[-60:]))

    rows: list[dict[str, float | str]] = []
    for weights in weights_list:
        documents = make_corpus(weights=weights, n_docs=n_docs, seed=MIXTURE_DATA_SEED)
        train_ids = flatten_ids(encode_documents(vocab, documents + vocab_bundle["meta"]))
        config = make_config(len(vocab), 64, 2, seq_len)
        torch.manual_seed(MIXTURE_INIT_SEED)
        model = TinyLM(config)
        if log is not None:
            log(f"\n[mixture={weights}]")
        train_lm(
            model,
            train_ids,
            vocab_bundle["val_ids"],
            steps=steps,
            batch_size=batch_size,
            seq_len=seq_len,
            device=device,
            log=log,
        )
        row: dict[str, float | str] = {"mixture": str(weights)}
        for domain, val_ids in val_sets.items():
            row[f"{domain}_val_loss"] = evaluate_lm(
                model,
                val_ids,
                seq_len=seq_len,
                batch_size=batch_size,
                device=device,
            )
        rows.append(row)
    return rows


def run_contamination(
    n_leak: int = 80,
    steps: int = 220,
    batch_size: int = 32,
    seq_len: int = 48,
    device: str = "cpu",
    log=print,
) -> list[dict[str, float | str]]:
    """clean vs leak：把验证文档混进训练集，看 val loss 是否变得乐观。"""
    bundle = build_bundle(
        n_docs=4000,
        seed=CONTAMINATION_DATA_SEED,
        seq_len=seq_len,
        heldout_n=1200,
        heldout_seed=HELDOUT_SEED,
    )
    vocab = bundle["vocab"]
    clean_docs = bundle["train"] + bundle["meta"]
    leaky_docs = make_leaky_train(clean_docs, bundle["val"], n=n_leak)
    val_texts = texts(bundle["val"])
    rows: list[dict[str, float | str]] = []
    for name, documents in (("clean", clean_docs), ("leak", leaky_docs)):
        train_ids = flatten_ids(encode_documents(vocab, documents))
        config = make_config(len(vocab), 64, 2, seq_len)
        torch.manual_seed(CONTAMINATION_INIT_SEED)
        model = TinyLM(config)
        if log is not None:
            log(f"\n[contamination={name}]")
        train_lm(
            model,
            train_ids,
            bundle["val_ids"],
            steps=steps,
            batch_size=batch_size,
            seq_len=seq_len,
            device=device,
            log=log,
        )
        rows.append(
            {
                "condition": name,
                "val_loss": evaluate_lm(model, bundle["val_ids"], seq_len=seq_len, device=device),
                "test_loss": evaluate_lm(model, bundle["test_ids"], seq_len=seq_len, device=device),
                "leaked_docs": n_leak if name == "leak" else 0,
                "val_token_3gram_overlap": n_gram_overlap(texts(documents), val_texts, n=3),
            }
        )
    return rows


def write_csv(path: str | Path, rows: Iterable[dict[str, object]]) -> Path:
    rows = list(rows)
    if not rows:
        raise ValueError("没有可写的数据")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return target


def pretty_table(rows: Sequence[dict[str, object]]) -> str:
    if not rows:
        return "(empty)"
    headers = list(rows[0].keys())
    widths = {
        header: max(
            len(header),
            *(
                len(f"{row[header]:.4g}" if isinstance(row[header], float) else str(row[header]))
                for row in rows
            ),
        )
        for header in headers
    }
    lines = ["  ".join(header.rjust(widths[header]) for header in headers)]
    for row in rows:
        cells = []
        for header in headers:
            value = row[header]
            text = f"{value:.4g}" if isinstance(value, float) else str(value)
            cells.append(text.rjust(widths[header]))
        lines.append("  ".join(cells))
    return "\n".join(lines)


def power_law_text(rows: Sequence[dict[str, object]]) -> str:
    points = [(float(row["params"]), float(row["val_loss"])) for row in rows]
    fit = fit_power_law(points)
    return f"slope={fit['slope']:.4f} intercept={fit['intercept']:.4f} r2={fit['r2']:.4f}"
