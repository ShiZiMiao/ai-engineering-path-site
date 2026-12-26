"""Command line entry point for the chapter 17 embedding labs."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import torch

import baseline
import data as datamod
import encoder as encodermod
import evaluate as evalm
import leak as leakmod
import text as textmod
import toy as toymod
import train as trainmod

BASE = Path(__file__).resolve().parent
CONFIG = BASE / "configs" / "contrast.json"
RESULTS = BASE / "results"
DATA = BASE / "data"


def write_rows(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def load_config() -> trainmod.TrainConfig:
    return trainmod.TrainConfig.from_json(CONFIG)


def cmd_data() -> None:
    config = load_config()
    listings, families = datamod.make_dataset(seed=config.gen_seed)
    mapping = datamod.family_split(families, seed=config.split_seed)
    datamod.write_listings(listings, DATA / "listings.csv")
    seeds = {
        "gen_seed": config.gen_seed,
        "split_seed": config.split_seed,
        "train_seed": config.train_seed,
        "baseline_seed": config.baseline_seed,
    }
    datamod.write_summary(listings, families, mapping, DATA / "summary.json", seeds)
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    print(f"listings={summary['count']} families={summary['families']}")
    for split, counts in summary["splits"].items():
        print(f"{split}: families={counts['families']} listings={counts['listings']}")
    print(f"train_positive_pairs={summary['train_positive_pairs']}")


def cmd_demo() -> None:
    texts = [
        "K87 机械键盘 青轴 九成新",
        "K87 键盘腕托 灰色",
        "K104 机械键盘 茶轴 八成新",
    ]
    vocab = textmod.build_vocab(texts)
    ids = torch.tensor(
        [textmod.encode(item, vocab, max_len=24) for item in texts], dtype=torch.long
    )
    torch.manual_seed(1704)
    model = encodermod.MeanPoolEncoder(len(vocab), dim=4)
    raw = model.pool(ids)
    normed = model(ids)
    similarity = normed @ normed.T
    print(f"ids.shape={tuple(ids.shape)} pooled.shape={tuple(raw.shape)}")
    print("raw_norms=" + " ".join(f"{value:.3f}" for value in raw.norm(dim=1).tolist()))
    print("normed_norms=" + " ".join(f"{value:.3f}" for value in normed.norm(dim=1).tolist()))
    print("cosine_matrix:")
    for row in similarity.tolist():
        print("  " + " ".join(f"{value:+.3f}" for value in row))


def cmd_toy(steps: int = 120) -> None:
    toymod.run_toy(steps=steps)


def cmd_baseline() -> None:
    config = load_config()
    listings, families = datamod.make_dataset(seed=config.gen_seed)
    mapping = datamod.family_split(families, seed=config.split_seed)
    train = datamod.family_select(listings, mapping, "train")
    test = datamod.family_select(listings, mapping, "test")
    vocab = trainmod.build_vocab(train)
    random_metrics = baseline.analytic_random(len(test) - 1, positives=3)
    untrained = baseline.untrained_metrics(test, vocab, seed=config.baseline_seed)
    lexical = baseline.lexical_metrics(test)
    rows = [
        {"method": "random_analytic", "queries": len(test), **random_metrics},
        {"method": "untrained_mean_pool", **untrained},
        {"method": "lexical_char_bigram", **lexical},
    ]
    fields = ["method", "queries", "recall@1", "recall@5", "mrr"]
    rows = [{key: row.get(key) for key in fields} for row in rows]
    write_rows(RESULTS / "baseline.csv", rows, fields)
    print("method,queries,recall@1,recall@5,mrr")
    for row in rows:
        print(
            f"{row['method']},{row['queries']},{row['recall@1']:.4f},"
            f"{row['recall@5']:.4f},{row['mrr']:.4f}"
        )


def run_train(smoke: bool, epochs_override: int | None = None) -> None:
    config = load_config()
    epochs = config.smoke_epochs if smoke else config.epochs
    if epochs_override is not None:
        epochs = epochs_override
    result = trainmod.train_model("family", epochs=epochs, config=config, verbose=True)
    outdir = RESULTS / ("smoke" if smoke else "")
    outdir.mkdir(parents=True, exist_ok=True)
    trainmod.save_checkpoint(outdir / "model.pt", result["model"], result["vocab"], config)
    history = result["history"]
    write_rows(
        outdir / "train_log.csv",
        history,  # type: ignore[arg-type]
        ["epoch", "train_loss", "val_recall@1", "val_recall@5", "val_mrr"],
    )
    print(f"best_epoch={result['best_epoch']}")
    print("test: 由 python main.py eval 单独跑一次（train 不评估 test）")


def cmd_eval(smoke: bool = False) -> None:
    config = load_config()
    checkpoint = RESULTS / ("smoke" if smoke else "") / "model.pt"
    model, vocab, ckpt_config = trainmod.load_checkpoint(checkpoint)
    max_len = int(ckpt_config.get("max_len", config.max_len))
    listings, families = datamod.make_dataset(seed=config.gen_seed)
    mapping = datamod.family_split(families, seed=config.split_seed)
    test = datamod.family_select(listings, mapping, "test")
    metrics = evalm.evaluate_model(model, test, vocab, max_len)
    print("test " + evalm.format_metrics(metrics))
    texts = [textmod.listing_text(item.title, item.desc) for item in test]
    embeddings = encodermod.encode_texts(model, texts, vocab, max_len=max_len)
    for name, group in evalm.group_metrics(embeddings, test, lambda item: item.category).items():
        print(f"category={name} " + evalm.format_metrics(group))
    for name, group in evalm.group_metrics(
        embeddings, test, lambda item: "accessory" if item.is_accessory else "main"
    ).items():
        print(f"kind={name} " + evalm.format_metrics(group))
    errors = evalm.error_rows(model, test, vocab, max_len=max_len, limit=0)
    outdir = RESULTS / ("smoke" if smoke else "")
    outdir.mkdir(parents=True, exist_ok=True)
    write_rows(
        outdir / "errors.csv",
        errors,
        [
            "query_id",
            "query_family",
            "query_category",
            "query_title",
            "top1_id",
            "top1_family",
            "top1_category",
            "top1_title",
            "top1_score",
            "correct_best_id",
            "correct_best_title",
            "correct_best_score",
            "correct_rank",
            "query_is_accessory",
            "top1_is_accessory",
        ],
    )
    (outdir / "eval.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"errors={len(errors)} ({outdir / 'errors.csv'})")


def cmd_leak(epochs: int | None = None, smoke: bool = False) -> None:
    config = load_config()
    result = leakmod.run_leak(config, epochs=epochs)
    rows = []
    for model_name in ("family", "item"):
        for subset in ("all", "seen"):
            metrics = result[f"{model_name}_{subset}"]
            rows.append({"model": model_name, "subset": subset, **metrics})
    outdir = RESULTS / ("smoke" if smoke else "")
    outdir.mkdir(parents=True, exist_ok=True)
    write_rows(
        outdir / "leak.csv",
        rows,
        [
            "model",
            "subset",
            "queries",
            "no_positive_queries",
            "candidate_pool",
            "recall@1",
            "recall@5",
            "mrr",
        ],
    )
    print("model,subset,queries,no_positive,candidate_pool,recall@1,recall@5,mrr")
    for row in rows:
        print(
            f"{row['model']},{row['subset']},{row['queries']},"
            f"{row['no_positive_queries']},{row['candidate_pool']},"
            f"{row['recall@1']:.4f},{row['recall@5']:.4f},{row['mrr']:.4f}"
        )
    print(f"test_queries={result['test_queries']} seen_queries={result['seen_queries']}")


def cmd_all(smoke: bool) -> None:
    cmd_data()
    cmd_demo()
    cmd_baseline()
    run_train(smoke)
    cmd_eval(smoke)
    cmd_leak(epochs=2 if smoke else 10, smoke=smoke)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="chapter 17 embedding labs")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("data", help="write listings.csv and summary.json")
    sub.add_parser("demo", help="run the 4-dimensional pooling demo")
    toy_parser = sub.add_parser("toy", help="train the 6-text InfoNCE toy")
    toy_parser.add_argument("--steps", type=int, default=120)
    sub.add_parser("baseline", help="run analytic/untrained/lexical baselines")
    train_parser = sub.add_parser("train", help="train the bi-encoder")
    train_parser.add_argument("--epochs", type=int, default=None)
    train_parser.add_argument("--smoke", action="store_true")
    eval_parser = sub.add_parser("eval", help="evaluate a saved checkpoint")
    eval_parser.add_argument("--smoke", action="store_true")
    leak_parser = sub.add_parser("leak", help="compare family-level and item-level splits")
    leak_parser.add_argument("--epochs", type=int, default=None)
    all_parser = sub.add_parser("all", help="run the offline suite")
    all_parser.add_argument("--smoke", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.command == "data":
        cmd_data()
    elif args.command == "demo":
        cmd_demo()
    elif args.command == "toy":
        cmd_toy(args.steps)
    elif args.command == "baseline":
        cmd_baseline()
    elif args.command == "train":
        run_train(args.smoke, args.epochs)
    elif args.command == "eval":
        cmd_eval(args.smoke)
    elif args.command == "leak":
        cmd_leak(args.epochs)
    elif args.command == "all":
        cmd_all(args.smoke)
    else:
        raise SystemExit(f"unknown command: {args.command}")


if __name__ == "__main__":
    main()
