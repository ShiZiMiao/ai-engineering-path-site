"""Command line entry point for chapter 19 experiments."""

from __future__ import annotations

import argparse
import csv
import json
import logging
from pathlib import Path
from typing import Any

from attrs import attribute_report, confound_report, linear_probe
from clip import (
    load_artifacts,
    retrieval_metrics,
    save_artifacts,
    train_clip,
    zero_shot_report,
)
from config import load_config
from data import (
    build_ocr_rows,
    build_rows,
    load_rows,
    save_ocr_rows,
    save_rows,
    summarize,
    write_summary,
)
from metrics import summary_range
from ocr import run_ocr

ROOT = Path(__file__).resolve().parent
LOG = logging.getLogger("ch19")


def _paths(config: dict[str, Any], smoke: bool) -> tuple[Path, Path, Path]:
    data_dir = ROOT / ("data/smoke" if smoke else "data")
    results_dir = ROOT / ("results/smoke" if smoke else "results")
    artifacts_dir = ROOT / ("results/smoke/artifacts" if smoke else "artifacts")
    return data_dir, results_dir, artifacts_dir


def _smoke_config(config: dict[str, Any]) -> dict[str, Any]:
    config = dict(config)
    config["images_per_combo"] = 4
    config["epochs"] = 1
    config["seeds"] = [1903]
    config["batch_size"] = 16
    return config


def _write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def cmd_data(args: argparse.Namespace, config: dict[str, Any]) -> None:
    data_dir, results_dir, _ = _paths(config, args.smoke)
    rows = build_rows(config)
    ocr_rows = build_ocr_rows(config, smoke=args.smoke)
    save_rows(rows, data_dir)
    save_ocr_rows(ocr_rows, data_dir)
    confound_rows = build_rows(config, confound=True)
    save_rows(confound_rows, data_dir / "confound")
    summary = summarize(rows, ocr_rows, config)
    summary["confound_images"] = len(confound_rows)
    write_summary(summary, results_dir)
    LOG.info("main=%s combos=%s splits=%s", summary["images"], summary["combos"], summary["splits"])
    LOG.info("ocr=%s splits=%s", summary["ocr_images"], summary["ocr_splits"])
    LOG.info("confound=%s", len(confound_rows))


def cmd_train(args: argparse.Namespace, config: dict[str, Any]) -> None:
    data_dir, results_dir, artifacts_dir = _paths(config, args.smoke)
    train_rows = load_rows(data_dir, "train")
    val_rows = load_rows(data_dir, "val")
    seeds = [int(x) for x in args.seeds.split(",")] if args.seeds else [int(config["seeds"][0])]
    if args.smoke:
        seeds = [1903]
    encoder = args.encoder or "cnn"
    config["encoder"] = encoder
    if args.temperature is not None:
        config["temperature"] = args.temperature
    if args.batch_size is not None:
        config["batch_size"] = args.batch_size
    log_rows: list[dict[str, Any]] = []
    for seed in seeds:
        model, vocab, log = train_clip(
            train_rows,
            config,
            seed,
            encoder,
            epochs=args.epochs,
            val_rows=val_rows,
            temperature=config["temperature"],
            batch_size=config["batch_size"],
        )
        seed_dir = results_dir / "seeds" / f"seed_{seed}"
        save_artifacts(model, vocab, config, seed, seed_dir)
        if seed == 1903 or seed == seeds[0]:
            save_artifacts(model, vocab, config, seed, artifacts_dir)
        for item in log:
            log_rows.append({"seed": seed, "encoder": encoder, **item})
        LOG.info(
            "seed=%s encoder=%s final_loss=%.6f val_loss=%.6f",
            seed,
            encoder,
            log[-1]["loss"],
            log[-1].get("val_loss", float("nan")),
        )
    _write_rows(results_dir / "train_log.csv", log_rows)


def _load_seed_models(results_dir: Path, seeds: list[int]) -> list[tuple[int, Any]]:
    loaded = []
    for seed in seeds:
        path = results_dir / "seeds" / f"seed_{seed}"
        if (path / "model.pt").exists():
            loaded.append((seed, load_artifacts(path)))
    return loaded


def cmd_zeroshot(args: argparse.Namespace, config: dict[str, Any]) -> None:
    data_dir, results_dir, artifacts_dir = _paths(config, args.smoke)
    test_rows = load_rows(data_dir, "test")
    if args.all_seeds:
        models = _load_seed_models(results_dir, [int(x) for x in config["seeds"]])
    else:
        model, vocab, model_config, seed = load_artifacts(artifacts_dir)
        models = [(seed, (model, vocab, model_config, seed))]
    rows: list[dict[str, Any]] = []
    by_combo: list[dict[str, Any]] = []
    predictions_rows: list[dict[str, Any]] = []
    per_template: dict[str, list[dict[str, Any]]] = {}
    for seed, (model, vocab, model_config, _) in models:
        for key in ("templates", "categories", "colors", "conditions"):
            model_config[key] = config[key]
        retrieval = retrieval_metrics(model, test_rows, vocab, model_config)
        report = zero_shot_report(model, test_rows, vocab, model_config)
        for item in report["templates"]:
            row = {"seed": seed, "template": item["template"], **retrieval}
            for key in (
                "category_accuracy",
                "color_accuracy",
                "condition_accuracy",
                "joint_accuracy",
            ):
                row[key] = round(item[key], 4)
            rows.append(row)
            per_template.setdefault(item["template"], []).append(row)
            for index, source in enumerate(test_rows):
                predictions_rows.append(
                    {
                        "seed": seed,
                        "template": item["template"],
                        "image_id": source["image_id"],
                        "true_combo": item["true_combos"][index],
                        "pred_combo": item["joint_predictions"][index],
                        "correct": int(
                            item["true_combos"][index] == item["joint_predictions"][index]
                        ),
                    }
                )
            for combo in sorted(set(item["true_combos"])):
                index = [i for i, value in enumerate(item["true_combos"]) if value == combo]
                correct = sum(item["joint_predictions"][i] == combo for i in index)
                by_combo.append(
                    {
                        "seed": seed,
                        "template": item["template"],
                        "combo": combo,
                        "images": len(index),
                        "joint_accuracy": round(correct / len(index), 4),
                    }
                )
        LOG.info(
            "seed=%s joint=%.4f retrieval=%s",
            seed,
            report["templates"][0]["joint_accuracy"],
            retrieval,
        )
    _write_rows(results_dir / "zeroshot.csv", rows)
    _write_rows(results_dir / "zeroshot_by_combo.csv", by_combo)
    _write_rows(results_dir / "zeroshot_predictions.csv", predictions_rows)
    range_rows: list[dict[str, Any]] = []
    metrics = (
        "image_to_text_r1",
        "image_to_text_r5",
        "text_to_image_r1",
        "text_to_image_r5",
        "category_accuracy",
        "color_accuracy",
        "condition_accuracy",
        "joint_accuracy",
    )
    for template, items in per_template.items():
        for metric in metrics:
            stats = summary_range([float(item[metric]) for item in items])
            range_rows.append({"template": template, "metric": metric, **stats})
    _write_rows(results_dir / "zeroshot_range.csv", range_rows)
    LOG.info("zeroshot done: %s rows; range rows %s", len(rows), len(range_rows))


def cmd_attrs(args: argparse.Namespace, config: dict[str, Any]) -> None:
    data_dir, results_dir, artifacts_dir = _paths(config, args.smoke)
    results_dir.mkdir(parents=True, exist_ok=True)
    all_rows = load_rows(data_dir)
    if args.all_seeds:
        models = _load_seed_models(results_dir, [int(x) for x in config["seeds"]])
    else:
        model, vocab, model_config, seed = load_artifacts(artifacts_dir)
        models = [(seed, (model, vocab, model_config, seed))]
    rows: list[dict[str, Any]] = []
    size_rows: list[dict[str, Any]] = []
    for seed, (model, vocab, model_config, _) in models:
        for key in ("templates", "categories", "colors", "conditions"):
            model_config[key] = config[key]
        if args.head == "linear":
            result = linear_probe(model, all_rows, model_config, seed=seed)
            for split in ("val", "test"):
                row = {
                    "seed": seed,
                    "head": "linear",
                    "split": split,
                    **{k: round(v, 4) for k, v in result[split].items()},
                }
                rows.append(row)
            for size, by_size in result["by_size"].items():
                for split in ("val", "test"):
                    size_rows.append(
                        {
                            "seed": seed,
                            "train_size": int(size),
                            "split": split,
                            **{k: round(v, 4) for k, v in by_size[split].items()},
                        }
                    )
        else:
            result = attribute_report(model, all_rows, vocab, model_config)
            (results_dir / f"attrs_zero_confusion_{seed}.json").write_text(
                json.dumps(
                    {
                        "per_dim": result["confusion"],
                        "joint": result["joint_confusion"],
                        "joint_labels": result["joint_labels"],
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            row = {"seed": seed, "head": "zero", "split": "test"}
            for key in (
                "category_accuracy",
                "color_accuracy",
                "condition_accuracy",
                "joint_accuracy",
            ):
                row[key] = round(result[key], 4)
            rows.append(row)
        LOG.info("seed=%s head=%s done", seed, args.head)
    _write_rows(results_dir / f"attrs_{args.head}.csv", rows)
    if size_rows:
        _write_rows(results_dir / "attrs_linear_by_size.csv", size_rows)


def cmd_confound(args: argparse.Namespace, config: dict[str, Any]) -> None:
    data_dir, results_dir, artifacts_dir = _paths(config, args.smoke)
    balanced = load_artifacts(artifacts_dir)
    balanced_model, vocab, model_config, balanced_seed = balanced
    for key in ("templates", "categories", "colors", "conditions"):
        model_config[key] = config[key]
    model_seed = balanced_seed if args.seed is None else args.seed
    confound_rows = load_rows(data_dir / "confound", "train")
    confound_val = load_rows(data_dir / "confound", "val")
    model, confound_vocab, _ = train_clip(
        confound_rows,
        model_config,
        model_seed,
        model_config.get("encoder", "cnn"),
        val_rows=confound_val,
        temperature=model_config.get("temperature", 0.07),
        batch_size=model_config.get("batch_size", 32),
    )
    save_artifacts(model, confound_vocab, model_config, model_seed, results_dir / "confound_model")
    test_rows = load_rows(data_dir, "test")
    report = confound_report(balanced_model, model, test_rows, vocab, model_config)
    (results_dir / "confound.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    LOG.info("confound: %s", report)


def cmd_ocr(args: argparse.Namespace, config: dict[str, Any]) -> None:
    data_dir, results_dir, _ = _paths(config, args.smoke)
    report = run_ocr(config, data_dir, results_dir, smoke=args.smoke)
    (results_dir / "ocr.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    LOG.info("ocr: %s", report)


def cmd_all(args: argparse.Namespace, config: dict[str, Any]) -> None:
    for name, func in (
        ("data", cmd_data),
        ("train", cmd_train),
        ("zeroshot", cmd_zeroshot),
        ("attrs", cmd_attrs),
        ("confound", cmd_confound),
        ("ocr", cmd_ocr),
    ):
        LOG.info("== %s ==", name)
        func(args, config)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--smoke", action="store_true", help="small subset + 1 epoch; writes results/smoke/"
    )
    common.add_argument("--config", default=None, help="path to multimodal.json")
    parser = argparse.ArgumentParser(description="chapter 19 experiments")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("data", parents=[common])
    p.set_defaults(func=cmd_data)
    p = sub.add_parser("train", parents=[common])
    p.add_argument("--seeds", default=None, help="comma-separated, e.g. 1903,1904")
    p.add_argument("--encoder", choices=["cnn", "vit"], default="cnn")
    p.add_argument("--epochs", type=int, default=None)
    p.add_argument("--temperature", type=float, default=None)
    p.add_argument("--batch-size", type=int, default=None)
    p.set_defaults(func=cmd_train)
    p = sub.add_parser("zeroshot", parents=[common])
    p.add_argument("--all-seeds", action="store_true")
    p.set_defaults(func=cmd_zeroshot)
    p = sub.add_parser("attrs", parents=[common])
    p.add_argument("--head", choices=["zero", "linear"], default="zero")
    p.add_argument("--all-seeds", action="store_true")
    p.set_defaults(func=cmd_attrs)
    p = sub.add_parser("confound", parents=[common])
    p.add_argument(
        "--seed",
        type=int,
        default=None,
        help="model init seed; default uses the balanced artifact seed",
    )
    p.set_defaults(func=cmd_confound)
    p = sub.add_parser("ocr", parents=[common])
    p.set_defaults(func=cmd_ocr)
    p = sub.add_parser("all", parents=[common])
    p.add_argument("--seeds", default=None)
    p.add_argument("--encoder", choices=["cnn", "vit"], default="cnn")
    p.add_argument("--epochs", type=int, default=None)
    p.add_argument("--temperature", type=float, default=None)
    p.add_argument("--batch-size", type=int, default=None)
    p.add_argument("--all-seeds", action="store_true")
    p.add_argument("--head", choices=["zero", "linear"], default="zero")
    p.add_argument(
        "--seed",
        type=int,
        default=None,
        help="confound model init seed; use 1903 to match balanced",
    )
    p.set_defaults(func=cmd_all)
    return parser


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = build_parser().parse_args()
    config = load_config(args.config)
    if args.smoke:
        config = _smoke_config(config)
        LOG.info("SMOKE: subset data + 1 epoch; results go to results/smoke/")
    args.func(args, config)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
