"""Command line entry point for chapter 20 (P3 image understanding)."""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from annotate import run_annotate
from cards import write_data_card, write_model_card
from cnn import (
    balanced_subset,
    load_artifacts,
    load_split,
    predict_model,
    predict_paths,
    run_train,
    train_one,
)
from config import ARTIFACTS_DIR, CNN_CONFIG, DATA_DIR, RESULTS_DIR, SEEDS
from cost import human_review_scenario, inference_seconds_per_1000, run_cost
from data import load_images, load_items, make_dataset
from metrics import confusion
from ocr_route import evaluate_ocr, read_text
from routes import (
    DIMS,
    combine_cnn_ocr,
    evaluate_predictions,
    route_table,
    seller_predictions,
    text_metrics,
    vlm_cost_model,
    write_route_table,
)


def _read_json(path: Path) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _parse_seeds(text: str | None) -> list[int]:
    if not text:
        return [SEEDS["train"][0]]
    return [int(item.strip()) for item in text.split(",") if item.strip()]


def _parse_labelers(text: str | None) -> tuple[Path, Path] | None:
    if not text:
        return None
    parts = [item.strip() for item in text.split(",") if item.strip()]
    if len(parts) != 2:
        raise SystemExit("--labelers needs two CSV paths: a1.csv,a2.csv")
    return Path(parts[0]), Path(parts[1])


def _group_joint(
    rows: list[dict[str, str]],
    preds: list[dict[str, str]],
    key_fn,
) -> dict[str, dict[str, float | int]]:
    groups: dict[str, dict[str, float | int]] = {}
    for row, pred in zip(rows, preds):
        key = str(key_fn(row))
        hit = int(all(pred.get(dim, "") == row[dim] for dim in DIMS))
        bucket = groups.setdefault(key, {"n": 0, "joint": 0.0})
        bucket["n"] += 1
        bucket["joint"] += hit
    for bucket in groups.values():
        bucket["joint"] = bucket["joint"] / bucket["n"]
    return groups


def do_eval(data_dir: Path, artifacts_dir: Path, results_dir: Path) -> dict[str, Any]:
    gold_path = Path(results_dir) / "annotation.csv"
    test = load_split(data_dir, "test", gold_path)
    preds = predict_paths(artifacts_dir, test["paths"])
    metrics = evaluate_predictions(test["rows"], preds, DIMS)
    metrics["per_dim_confusion"] = {
        dim: confusion(
            [row[dim] for row in test["rows"]],
            [p.get(dim, "") for p in preds],
            sorted({row[dim] for row in test["rows"]}),
        )
        for dim in DIMS
    }
    images = {row["image_id"]: row for row in load_images(data_dir)}
    metrics["slices"] = {
        "category": _group_joint(test["rows"], preds, lambda row: row["category"]),
        "color": _group_joint(test["rows"], preds, lambda row: row["color"]),
        "condition": _group_joint(test["rows"], preds, lambda row: row["condition"]),
        "lighting": _group_joint(
            test["rows"], preds, lambda row: images[row["image_id"]]["lighting"]
        ),
        "occlusion": _group_joint(
            test["rows"],
            preds,
            lambda row: "yes" if images[row["image_id"]]["occlusion"] == "1" else "no",
        ),
        "has_text": _group_joint(test["rows"], preds, lambda row: "yes" if row["text"] else "no"),
        "view": _group_joint(test["rows"], preds, lambda row: images[row["image_id"]]["view"]),
    }
    rows = []
    for row, pred in zip(test["rows"], preds):
        rows.append(
            {
                "image_id": row["image_id"],
                "item_id": row["item_id"],
                "true_category": row["category"],
                "true_color": row["color"],
                "true_condition": row["condition"],
                "pred_category": pred.get("category", ""),
                "pred_color": pred.get("color", ""),
                "pred_condition": pred.get("condition", ""),
                "confidence": pred.get("confidence", ""),
            }
        )
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    with (results_dir / "test_predictions.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    _write_json(results_dir / "eval.json", metrics)
    return metrics


def _load_ocr_map(results_dir: Path) -> dict[str, str]:
    path = Path(results_dir) / "ocr_predictions.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        return {row["image_id"]: row["pred"] for row in csv.DictReader(handle)}


def do_compare(data_dir: Path, results_dir: Path, artifacts_dir: Path) -> list[dict[str, Any]]:
    gold_path = Path(results_dir) / "annotation.csv"
    test = load_split(data_dir, "test", gold_path)
    rows = test["rows"]
    _, seller_preds = seller_predictions(data_dir, "test", gold_path)
    cnn_preds = predict_paths(artifacts_dir, test["paths"])
    ocr_map = _load_ocr_map(results_dir)
    combined = combine_cnn_ocr(rows, cnn_preds, ocr_map)
    seller_metrics = evaluate_predictions(rows, seller_preds, DIMS)
    cnn_eval = evaluate_predictions(rows, cnn_preds, DIMS)
    cnn_metrics = {"test_joint": cnn_eval["joint"], "per_dim": cnn_eval["per_dim"]}
    combined_metrics = evaluate_predictions(rows, combined, DIMS + ("text",))
    combined_text = text_metrics(rows, combined)
    ocr_metrics = _read_json(Path(results_dir) / "ocr.json")
    ocr_metrics.setdefault("test_exact", 0.0)
    table = route_table(
        data_dir,
        cnn_metrics,
        ocr_metrics,
        seller_metrics,
        combined_metrics,
        combined_text,
    )
    write_route_table(results_dir, table)
    with (Path(results_dir) / "compare.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["route", "coverage", "joint_dims", "joint", "text_exact", "accuracy_type"])
        for row in table:
            writer.writerow(
                [
                    row["route"],
                    row["coverage"],
                    row.get("joint_dims"),
                    row.get("joint"),
                    row.get("text_exact"),
                    row["accuracy_type"],
                ]
            )
    return table


def _auto_ok(row: dict[str, str], pred: dict[str, str]) -> bool:
    if not all(pred.get(dim, "") == row[dim] for dim in DIMS):
        return False
    if row["text"] and pred.get("text", "") != row["text"]:
        return False
    return True


def do_prefill(
    data_dir: Path,
    results_dir: Path,
    artifacts_dir: Path,
    target_error: float = 0.05,
) -> dict[str, Any]:
    """Choose a confidence threshold on val; test is reported by eval once."""
    model, _ = load_artifacts(artifacts_dir)
    ocr_map = _load_ocr_map(results_dir)
    gold_path = Path(results_dir) / "annotation.csv"
    val = load_split(data_dir, "val", gold_path)
    val_pred = combine_cnn_ocr(val["rows"], predict_model(model, val["paths"]), ocr_map)

    def score(rows: list[dict[str, str]], preds: list[dict[str, str]], threshold: float):
        accepted = [
            i
            for i, (row, pred) in enumerate(zip(rows, preds))
            if float(pred.get("confidence", 0.0) or 0.0) >= threshold
            and (not row["text"] or pred.get("text", ""))
        ]
        if not accepted:
            return {"coverage": 0.0, "error": 0.0, "accepted": 0}
        errors = sum(0 if _auto_ok(rows[i], preds[i]) else 1 for i in accepted)
        return {
            "coverage": len(accepted) / len(rows),
            "error": errors / len(accepted),
            "accepted": len(accepted),
        }

    thresholds = [round(0.4 + 0.05 * step, 2) for step in range(11)]
    rows = []
    chosen = thresholds[-1]
    best_coverage = -1.0
    for threshold in thresholds:
        val_score = score(val["rows"], val_pred, threshold)
        rows.append({"threshold": threshold, **val_score})
        if val_score["error"] <= target_error and val_score["coverage"] > best_coverage:
            chosen = threshold
            best_coverage = val_score["coverage"]
    val_result = score(val["rows"], val_pred, chosen)
    payload = {
        "target_error": target_error,
        "chosen_threshold": chosen,
        "val": rows,
        "val_at_chosen": val_result,
        "note": (
            "Threshold chosen on val only; test is reported by `eval` once. "
            "Confidence is the minimum max-prob of the three CNN heads; OCR must pass "
            "the whitelist."
        ),
    }
    _write_json(Path(results_dir) / "prefill.json", payload)
    return payload


def do_cost(data_dir: Path, results_dir: Path, artifacts_dir: Path) -> dict[str, Any]:
    routes = _read_json(Path(results_dir) / "routes.json")
    if not routes:
        routes = []
    gold_path = Path(results_dir) / "annotation.csv"
    test = load_split(data_dir, "test", gold_path)
    model, _ = load_artifacts(artifacts_dir)
    cnn_seconds = inference_seconds_per_1000(
        test["paths"], lambda paths: predict_model(model, paths)
    )
    # A real system does not know which images contain text; time OCR on all test images.
    test_paths = [row["path"] for row in load_images(data_dir) if row["split"] == "test"]
    ocr_seconds = 0.0
    if test_paths:
        ocr_seconds = inference_seconds_per_1000(
            test_paths, lambda paths: [read_text(path) for path in paths]
        )["seconds_per_1000"]
    for row in routes:
        name = row["route"]
        if name.startswith("seller"):
            row["inference_seconds_per_1000"] = 0.0
        elif name == "CNN 自训":
            row["inference_seconds_per_1000"] = cnn_seconds["seconds_per_1000"]
        elif name == "OCR + 规则":
            row["inference_seconds_per_1000"] = ocr_seconds
        elif name == "CNN + OCR":
            row["inference_seconds_per_1000"] = cnn_seconds["seconds_per_1000"] + ocr_seconds
        else:
            row["inference_seconds_per_1000"] = None
    train_data = _read_json(Path(results_dir) / "train.json")
    runs = train_data.get("runs", [])
    first_run = runs[0] if runs else {}
    seconds = first_run.get("train_seconds")
    training = {
        "seconds": seconds,
        "minutes": seconds / 60.0 if isinstance(seconds, (int, float)) else None,
        "seed": first_run.get("seed"),
        "note": "训练 + val 选择的总墙钟；本机实测",
    }
    payload = run_cost(
        Path(results_dir),
        routes,
        {"cnn": cnn_seconds, "ocr": ocr_seconds},
        training=training,
        output=None,
    )
    combined_joint = next((row["joint"] for row in routes if row["route"] == "CNN + OCR"), None)
    if isinstance(combined_joint, (int, float)):
        payload["human_review"] = human_review_scenario(float(combined_joint))
    else:
        payload["human_review"] = None
        payload["note"] = (
            str(payload.get("note", ""))
            + " human_review skipped: no CNN+OCR joint in routes.json; run compare first."
        )
    payload["vlm"] = vlm_cost_model()
    _write_json(Path(results_dir) / "cost.json", payload)
    return payload


def do_curve(
    data_dir: Path, results_dir: Path, epochs: int = CNN_CONFIG["curve_epochs"]
) -> list[dict[str, Any]]:
    gold_path = Path(results_dir) / "annotation.csv"
    train = load_split(data_dir, "train", gold_path)
    item_map = {row["item_id"]: row for row in load_items(data_dir)}
    item_ids = sorted({row["item_id"] for row in train["rows"]})
    rows = []
    for k in (18, 36, 54, 72):
        subset = balanced_subset(item_ids, item_map, k)
        result = train_one(
            data_dir,
            seed=2004,
            epochs=epochs,
            subset_items=subset,
            gold_path=gold_path,
            evaluate_test=False,
        )
        metrics = result["metrics"]
        hours = len(subset) * 2.5 * 2 * 25.0 / 3600.0
        rows.append(
            {
                "train_items": len(subset),
                "train_images": metrics["train_images"],
                "val_joint": metrics["best_val_joint"],
                "val_joint_ci": metrics["val_joint_ci"],
                "annotation_hours_train": hours,
                "epochs": epochs,
                "seed": 2004,
            }
        )
        print(
            f"CURVE items={len(subset)} images={metrics['train_images']} "
            f"val_joint={metrics['best_val_joint']:.4f}"
        )
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    with (results_dir / "curve.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return rows


def cmd_data(args: argparse.Namespace) -> None:
    summary = make_dataset(args.data_dir)
    args.results_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(args.data_dir / "summary.json", args.results_dir / "summary.json")
    print(f"items={summary['items']} images={summary['images']} text_items={summary['text_items']}")
    for split, counts in summary["splits"].items():
        print(
            f"{split}: items={counts['items']} images={counts['images']} text_items={counts['text_items']}"
        )


def cmd_annotate(args: argparse.Namespace) -> None:
    result = run_annotate(args.data_dir, args.results_dir, _parse_labelers(args.labelers))
    report = result["agreement"]
    print(
        f"disputes={report['disputes']} rate={report['dispute_rate']:.4f} "
        f"hours={result['cost']['total_hours']:.2f}"
    )
    for dim, info in report["dims"].items():
        print(f"{dim}: raw={info['raw_agreement']:.4f} kappa={info['kappa']:.4f} n={info['n']}")


def cmd_seller(args: argparse.Namespace) -> None:
    gold_path = Path(args.results_dir) / "annotation.csv"
    rows, preds = seller_predictions(args.data_dir, "test", gold_path)
    metrics = evaluate_predictions(rows, preds, DIMS)
    metrics["text"] = text_metrics(rows, preds)
    _write_json(Path(args.results_dir) / "seller.json", metrics)
    print(
        f"seller joint={metrics['joint']:.4f} per_dim={metrics['per_dim']} text={metrics['text']}"
    )


def cmd_train(args: argparse.Namespace) -> None:
    seeds = _parse_seeds(args.seeds)
    payload = run_train(
        args.data_dir,
        args.results_dir,
        args.artifacts_dir,
        seeds=seeds,
        epochs=args.epochs,
        gold_path=Path(args.results_dir) / "annotation.csv",
    )
    for run in payload["runs"]:
        print(f"seed={run['seed']} best_val={run['best_val_joint']:.4f}")


def cmd_eval(args: argparse.Namespace) -> None:
    metrics = do_eval(args.data_dir, args.artifacts_dir, args.results_dir)
    print(f"test_joint={metrics['joint']:.4f} ci={metrics['joint_ci']}")
    print(f"per_dim={metrics['per_dim']}")


def cmd_ocr(args: argparse.Namespace) -> None:
    metrics = evaluate_ocr(
        args.data_dir, args.results_dir, Path(args.results_dir) / "annotation.csv"
    )
    print(
        f"ocr n_test={metrics['n_test']} exact={metrics['test_exact']:.4f} "
        f"char_acc={metrics['test_char_acc']:.4f}"
    )


def cmd_compare(args: argparse.Namespace) -> None:
    table = do_compare(args.data_dir, args.results_dir, args.artifacts_dir)
    for row in table:
        print(f"{row['route']}: joint={row.get('joint')} text={row.get('text_exact')}")


def cmd_prefill(args: argparse.Namespace) -> None:
    payload = do_prefill(
        args.data_dir, args.results_dir, args.artifacts_dir, target_error=args.target_error
    )
    print(f"chosen={payload['chosen_threshold']} val={payload['val_at_chosen']}")


def cmd_curve(args: argparse.Namespace) -> None:
    do_curve(args.data_dir, args.results_dir, epochs=args.curve_epochs)


def cmd_cost(args: argparse.Namespace) -> None:
    payload = do_cost(args.data_dir, args.results_dir, args.artifacts_dir)
    print(
        f"annotation_hours={payload['annotation'].get('total_hours')} "
        f"cnn_s_per_1000={payload['inference']['cnn']['seconds_per_1000']:.3f}"
    )


def cmd_cards(args: argparse.Namespace) -> None:
    base = Path(__file__).resolve().parent
    write_data_card(args.data_dir, args.results_dir, base / "DATA_CARD.md")
    write_model_card(args.results_dir, base / "MODEL_CARD.md")
    print(f"wrote {base / 'DATA_CARD.md'} and {base / 'MODEL_CARD.md'}")


def cmd_all(args: argparse.Namespace) -> None:
    if args.smoke:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            results_dir = Path(args.results_dir) / "smoke"
            artifacts_dir = root / "artifacts"
            make_dataset(data_dir, item_limit=40)
            run_annotate(data_dir, results_dir)
            gold_path = results_dir / "annotation.csv"
            train = load_split(data_dir, "train", gold_path)
            item_map = {row["item_id"]: row for row in load_items(data_dir)}
            item_ids = sorted({row["item_id"] for row in train["rows"]})
            subset = balanced_subset(item_ids, item_map, min(8, len(item_ids)))
            run_train(
                data_dir,
                results_dir,
                artifacts_dir,
                seeds=[2004],
                epochs=1,
                subset_items=subset,
                gold_path=gold_path,
            )
            do_eval(data_dir, artifacts_dir, results_dir)
            evaluate_ocr(data_dir, results_dir, gold_path)
            do_compare(data_dir, results_dir, artifacts_dir)
            do_prefill(data_dir, results_dir, artifacts_dir)
            do_cost(data_dir, results_dir, artifacts_dir)
            print("SMOKE ok")
        return
    cmd_data(args)
    cmd_annotate(args)
    cmd_seller(args)
    cmd_train(args)
    cmd_eval(args)
    cmd_ocr(args)
    cmd_compare(args)
    cmd_prefill(args)
    cmd_cost(args)
    cmd_cards(args)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--data-dir", type=Path, default=DATA_DIR)
    common.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    common.add_argument("--artifacts-dir", type=Path, default=ARTIFACTS_DIR)
    parser = argparse.ArgumentParser(description="Chapter 20 P3 image understanding")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in (
        "data",
        "annotate",
        "seller",
        "eval",
        "ocr",
        "compare",
        "prefill",
        "cost",
        "cards",
    ):
        sub.add_parser(name, parents=[common])
    annotate = sub.choices["annotate"]
    annotate.add_argument("--labelers", default=None)
    prefill = sub.choices["prefill"]
    prefill.add_argument("--target-error", type=float, default=0.05)
    train = sub.add_parser("train", parents=[common])
    train.add_argument("--seeds", default=None)
    train.add_argument("--epochs", type=int, default=CNN_CONFIG["epochs"])
    curve = sub.add_parser("curve", parents=[common])
    curve.add_argument("--curve-epochs", type=int, default=CNN_CONFIG["curve_epochs"])
    all_parser = sub.add_parser("all", parents=[common])
    all_parser.add_argument("--smoke", action="store_true")
    all_parser.add_argument("--seeds", default=None)
    all_parser.add_argument("--epochs", type=int, default=CNN_CONFIG["epochs"])
    all_parser.add_argument("--labelers", default=None)
    all_parser.add_argument("--target-error", type=float, default=0.05)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    handlers = {
        "data": cmd_data,
        "annotate": cmd_annotate,
        "seller": cmd_seller,
        "train": cmd_train,
        "eval": cmd_eval,
        "ocr": cmd_ocr,
        "compare": cmd_compare,
        "prefill": cmd_prefill,
        "curve": cmd_curve,
        "cost": cmd_cost,
        "cards": cmd_cards,
        "all": cmd_all,
    }
    handlers[args.command](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
