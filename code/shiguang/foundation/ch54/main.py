"""Command line entry point for the chapter 18 retrieval labs."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

import ann as annmod
import embed as embedmod
import hybrid as hybridmod
import rerank as rerankmod
from data import (
    Listing,
    family_split,
    make_ann_queries,
    make_ann_vectors,
    read_listings,
    split_indices,
)
from metrics import evaluate_rankings

BASE = Path(__file__).resolve().parent
CONFIG = BASE / "configs" / "retrieval.json"
RESULTS = BASE / "results"
METRIC_FIELDS = [
    "method",
    "queries",
    "candidate_pool",
    "recall@1",
    "recall@5",
    "recall@10",
    "mrr",
    "ndcg@10",
    "no_positive_queries",
]
ERROR_FIELDS = [
    "query_id",
    "query_family",
    "query_category",
    "top1_id",
    "top1_family",
    "top1_title",
    "correct_rank",
]


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def resolve_ch17_dir(value: str | None, config: dict) -> Path:
    raw = value or str(config.get("ch17_dir", "../ch53"))
    path = Path(raw)
    return path if path.is_absolute() else (BASE / path).resolve()


def out_dir(smoke: bool) -> Path:
    return RESULTS / "smoke" if smoke else RESULTS


def write_csv(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    extra = sorted({key for row in rows for key in row} - set(fields))
    if extra:
        fields = [*fields, *extra]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def first_relevant_rank(order: list[int], listings: list[Listing], query_index: int) -> int:
    family = listings[query_index].family_id
    for rank, index in enumerate(order, start=1):
        if index != query_index and listings[index].family_id == family:
            return rank
    return 0


def load_prepared(
    ch17_dir: Path, smoke: bool
) -> tuple[list, dict, np.ndarray, list[int], list[int], list[int]]:
    target = out_dir(smoke)
    embeddings_path = target / "embeddings.npy"
    if not embeddings_path.exists():
        raise FileNotFoundError(
            f"missing {embeddings_path}; run `python main.py prepare"
            + (" --smoke" if smoke else "")
            + "` first"
        )
    listings = read_listings(ch17_dir / "data" / "listings.csv")
    mapping = family_split(listings, seed=1702)
    embeddings = np.load(embeddings_path).astype(np.float32)
    if embeddings.shape != (len(listings), 64):
        raise ValueError(f"unexpected embeddings shape: {embeddings.shape}")
    return (
        listings,
        mapping,
        embeddings,
        split_indices(listings, mapping, "train"),
        split_indices(listings, mapping, "val"),
        split_indices(listings, mapping, "test"),
    )


def cmd_prepare(args: argparse.Namespace) -> None:
    config = load_config()
    ch17_dir = resolve_ch17_dir(args.ch17_dir, config)
    listings = read_listings(ch17_dir / "data" / "listings.csv")
    mapping = family_split(listings, seed=1702)
    train = split_indices(listings, mapping, "train")
    val = split_indices(listings, mapping, "val")
    test = split_indices(listings, mapping, "test")
    if (len(train), len(val), len(test)) != (240, 80, 80):
        raise ValueError(f"unexpected split sizes: {len(train)}/{len(val)}/{len(test)}")
    target = out_dir(args.smoke)
    target.mkdir(parents=True, exist_ok=True)
    if args.smoke:
        print("SMOKE: hash embedding, not ch17 model")
        embeddings = embedmod.encode_listings_hash(listings, dim=64)
        encoder = "hash-smoke"
        model_info = {}
    else:
        model, vocab, model_config = embedmod.load_ch17_encoder(ch17_dir)
        embeddings = embedmod.encode_listings(
            model,
            vocab,
            listings,
            max_len=int(model_config.get("max_len", 64)),
        )
        encoder = "ch17-mean-pool"
        model_path = ch17_dir / "results" / "model.pt"
        model_info = {
            "path": str(model_path),
            "bytes": model_path.stat().st_size,
            "embed_dim": int(model_config["embed_dim"]),
            "vocab_size": len(vocab),
        }
    np.save(target / "embeddings.npy", embeddings)
    summary = {
        "listings": len(listings),
        "families": len({item.family_id for item in listings}),
        "splits": {"train": len(train), "val": len(val), "test": len(test)},
        "embedding_shape": list(embeddings.shape),
        "encoder": encoder,
        "ch17_dir": str(ch17_dir),
        "model": model_info,
        "seeds": {"split_seed": 1702, "ann_seed": 1801, "query_seed": 1802, "rerank_seed": 1803},
    }
    (target / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"listings={len(listings)} families={summary['families']} encoder={encoder}")
    print(f"splits=train:{len(train)} val:{len(val)} test:{len(test)} shape={embeddings.shape}")


def cmd_ann(args: argparse.Namespace) -> None:
    config = load_config()
    target = out_dir(args.smoke)
    target.mkdir(parents=True, exist_ok=True)
    if args.smoke:
        n, dim, clusters, queries = 2_000, 64, 16, 20
        nlist = 20
        nprobe_values = [1, 5, 10, 20]
        repeats = 3
    else:
        n = int(config["ann_n"])
        dim = int(config["ann_dim"])
        clusters = int(config["ann_clusters"])
        queries = int(config["ann_queries"])
        nlist = int(config["ann_nlist"])
        nprobe_values = [int(value) for value in config["ann_nprobe"]]
        repeats = int(config["ann_latency_repeats"])
    vectors, _ = make_ann_vectors(n, dim, clusters, int(config["ann_seed"]))
    query_vectors = make_ann_queries(
        queries, dim, clusters, int(config["query_seed"]), center_seed=int(config["ann_seed"])
    )
    k = int(config["ann_k"])
    exact_orders, exact_seconds = annmod.exact_topk(vectors, query_vectors, k)
    index = annmod.build_ivf(vectors, nlist=nlist, seed=int(config["ann_seed"]))
    rows = []
    for nprobe in nprobe_values:
        metrics = annmod.benchmark_ivf(
            vectors, query_vectors, exact_orders, index, k, nprobe, repeats=repeats
        )
        exact_ms = exact_seconds / len(query_vectors) * 1000.0
        rows.append(
            {
                "nprobe": nprobe,
                "scanned_fraction": metrics["scanned_fraction"],
                "ann_recall@10": metrics["ann_recall@10"],
                "median_ms": metrics["repeat_median_ms"],
                "p95_ms": metrics["repeat_p95_ms"],
                "speedup_median": exact_ms / metrics["repeat_median_ms"]
                if metrics["repeat_median_ms"]
                else 0.0,
            }
        )
    write_csv(
        target / "ann.csv",
        rows,
        ["nprobe", "scanned_fraction", "ann_recall@10", "median_ms", "p95_ms", "speedup_median"],
    )
    print(f"n={n} dim={dim} clusters={clusters} queries={queries} nlist={nlist} k={k}")
    print(
        f"build_seconds={index.build_seconds:.3f} total_mb={index.memory_bytes / 1e6:.1f} "
        f"overhead_kb={index.index_bytes / 1e3:.1f} "
        f"exact_median_ms={exact_seconds / len(query_vectors) * 1000.0:.3f}"
    )
    print("nprobe,scanned,ann_recall@10,median_ms,p95_ms,speedup")
    for row in rows:
        print(
            f"{row['nprobe']},{row['scanned_fraction']:.3f},{row['ann_recall@10']:.4f},"
            f"{row['median_ms']:.3f},{row['p95_ms']:.3f},{row['speedup_median']:.2f}"
        )


def cmd_hybrid(args: argparse.Namespace) -> None:
    config = load_config()
    ch17_dir = resolve_ch17_dir(args.ch17_dir, config)
    listings, _, embeddings, _, val_indices, test_indices = load_prepared(ch17_dir, args.smoke)
    target = out_dir(args.smoke)
    rrf_k, val_scores = hybridmod.tune_rrf_k(
        listings,
        embeddings,
        val_indices,
        [int(value) for value in config["rrf_k_candidates"]],
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    report = hybridmod.build_report(
        listings,
        embeddings,
        test_indices,
        rrf_k=rrf_k,
        top_k=int(config["candidate_top_k"]),
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    rows = []
    for name in report.names:
        metrics = report.metrics[name]
        rows.append({"method": name, **metrics})
    write_csv(
        target / "hybrid.csv",
        rows,
        METRIC_FIELDS,
    )
    detail_rows = []
    for position, query_index in enumerate(test_indices):
        query = listings[query_index]
        detail = {
            "query_id": query.listing_id,
            "query_family": query.family_id,
            "query_category": query.category,
        }
        for name in report.names:
            detail[f"{name}_rank"] = first_relevant_rank(
                report.rankings[name][position], listings, query_index
            )
        detail_rows.append(detail)
    write_csv(
        target / "hybrid_per_query.csv",
        detail_rows,
        [
            "query_id",
            "query_family",
            "query_category",
            "bm25_rank",
            "dense_rank",
            "hybrid_rank",
        ],
    )
    filter_rows = hybridmod.filter_experiment(
        listings,
        embeddings,
        test_indices,
        category="数码",
        top_k=int(config["candidate_top_k"]),
        rrf_k=rrf_k,
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    write_csv(
        target / "filter.csv",
        filter_rows,
        ["mode", "queries", "mean_results", "min_results", "recall@5"],
    )
    print(f"rrf_k={rrf_k} val_mrr_by_k=" + " ".join(f"{k}:{v:.4f}" for k, v in val_scores.items()))
    print("method,queries,recall@1,recall@5,recall@10,mrr,ndcg@10")
    for row in rows:
        print(
            f"{row['method']},{row['queries']},{row['recall@1']:.4f},"
            f"{row['recall@5']:.4f},{row['recall@10']:.4f},{row['mrr']:.4f},{row['ndcg@10']:.4f}"
        )
    print("filter mode,queries,mean_results,min_results,recall@5")
    for row in filter_rows:
        print(
            f"{row['mode']},{row['queries']},{row['mean_results']:.2f},"
            f"{row['min_results']},{row['recall@5']:.4f}"
        )


def cmd_rerank(args: argparse.Namespace) -> None:
    config = load_config()
    ch17_dir = resolve_ch17_dir(args.ch17_dir, config)
    listings, _, embeddings, train_indices, val_indices, test_indices = load_prepared(
        ch17_dir, args.smoke
    )
    target = out_dir(args.smoke)
    rrf_k, _ = hybridmod.tune_rrf_k(
        listings,
        embeddings,
        val_indices,
        [int(value) for value in config["rrf_k_candidates"]],
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    top_k = int(config["candidate_top_k"])
    val_candidates = rerankmod.candidate_lists(
        listings,
        embeddings,
        val_indices,
        rrf_k,
        top_k,
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    test_candidates = rerankmod.candidate_lists(
        listings,
        embeddings,
        test_indices,
        rrf_k,
        top_k,
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    epochs = 50 if args.smoke else int(config["rerank_epochs"])
    standardizer, weights, best_val, l2_scores, _ = rerankmod.train_and_tune(
        listings,
        embeddings,
        train_indices,
        val_indices,
        val_candidates,
        seed=int(config["rerank_seed"]),
        l2_values=tuple(float(value) for value in config["rerank_l2_candidates"]),
        epochs=epochs,
        lr=float(config["rerank_lr"]),
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    baseline = evaluate_rankings(test_candidates, listings, test_indices)
    reranked, metrics = rerankmod.evaluate(
        listings,
        embeddings,
        test_indices,
        test_candidates,
        standardizer,
        weights,
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
        train_indices=train_indices,
    )
    oracle = rerankmod.oracle_recall(test_candidates, listings, test_indices, top_k)
    timing = rerankmod.latency_ms(
        listings,
        embeddings,
        test_indices,
        test_candidates,
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
        train_indices=train_indices,
    )
    rows = [
        {"method": "hybrid_no_rerank", **baseline},
        {"method": "pairwise_feature_rerank", **metrics},
    ]
    write_csv(
        target / "rerank.csv",
        rows,
        METRIC_FIELDS,
    )
    feature_rows = [{"feature": "bias", "weight": float(weights[0])}]
    for name, weight in zip(rerankmod.FEATURE_NAMES, weights[1:], strict=True):
        feature_rows.append({"feature": name, "weight": float(weight)})
    write_csv(target / "rerank_features.csv", feature_rows, ["feature", "weight"])
    errors = []
    for query_index, order in zip(test_indices, reranked, strict=True):
        query = listings[query_index]
        top_index = order[0] if order else None
        if top_index is None:
            continue
        top = listings[top_index]
        if top.family_id == query.family_id:
            continue
        correct_rank = next(
            (
                rank
                for rank, index in enumerate(order, start=1)
                if listings[index].family_id == query.family_id
            ),
            0,
        )
        errors.append(
            {
                "query_id": query.listing_id,
                "query_family": query.family_id,
                "query_category": query.category,
                "top1_id": top.listing_id,
                "top1_family": top.family_id,
                "top1_title": top.title,
                "correct_rank": correct_rank,
            }
        )
    write_csv(
        target / "errors_rerank.csv",
        errors,
        ERROR_FIELDS,
    )
    # Ablate the category-match feature (index 4) and retrain.
    best_l2 = max(l2_scores, key=lambda key: l2_scores[key])
    keep = tuple(index for index in range(len(rerankmod.FEATURE_NAMES)) if index != 4)
    ablation_standardizer, ablation_weights, _, _, _ = rerankmod.train_and_tune(
        listings,
        embeddings,
        train_indices,
        val_indices,
        val_candidates,
        seed=int(config["rerank_seed"]),
        l2_values=(best_l2,),
        epochs=epochs,
        lr=float(config["rerank_lr"]),
        feature_ids=keep,
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
    )
    _, ablation_metrics = rerankmod.evaluate(
        listings,
        embeddings,
        val_indices,
        val_candidates,
        ablation_standardizer,
        ablation_weights,
        feature_ids=keep,
        bm25_k1=float(config["bm25_k1"]),
        bm25_b=float(config["bm25_b"]),
        train_indices=train_indices,
    )
    write_csv(
        target / "rerank_ablation.csv",
        [{"method": "drop_category_match_val", **ablation_metrics}],
        METRIC_FIELDS,
    )
    print(f"rrf_k={rrf_k} best_l2={best_l2} val_mrr={best_val:.4f} epochs={epochs}")
    print("method,queries,recall@1,recall@5,recall@10,mrr,ndcg@10")
    for row in rows:
        print(
            f"{row['method']},{row['queries']},{row['recall@1']:.4f},"
            f"{row['recall@5']:.4f},{row['recall@10']:.4f},{row['mrr']:.4f},{row['ndcg@10']:.4f}"
        )
    print(
        f"oracle_recall@{top_k}={oracle:.4f} rerank_median_ms={timing['median_ms']:.3f} "
        f"rerank_p95_ms={timing['p95_ms']:.3f}"
    )
    print("feature,weight")
    for row in feature_rows:
        print(f"{row['feature']},{row['weight']:+.4f}")
    print(
        f"ablation (val) drop_category_match: mrr={ablation_metrics['mrr']:.4f} "
        f"ndcg@10={ablation_metrics['ndcg@10']:.4f}"
    )


def cmd_all(args: argparse.Namespace) -> None:
    if args.smoke:
        print("SMOKE: hash embedding, not ch17 model; results go to results/smoke/")
    cmd_prepare(args)
    cmd_ann(args)
    cmd_hybrid(args)
    cmd_rerank(args)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="chapter 18 retrieval labs")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "ann", "hybrid", "rerank", "all"):
        command = sub.add_parser(name)
        command.add_argument("--smoke", action="store_true", help="small hash-encoder smoke run")
        command.add_argument(
            "--ch17-dir", default=None, help="path to code/shiguang/foundation/ch53"
        )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.command == "prepare":
        cmd_prepare(args)
    elif args.command == "ann":
        cmd_ann(args)
    elif args.command == "hybrid":
        cmd_hybrid(args)
    elif args.command == "rerank":
        cmd_rerank(args)
    elif args.command == "all":
        cmd_all(args)
    else:
        raise SystemExit(f"unknown command: {args.command}")


if __name__ == "__main__":
    main()
