"""Proxy evaluation for the chapter 21 conditional diffusion experiment.

The classifier is trained on real synthetic train images and reports real val
accuracy as an upper bound. Generated images are scored on attribute matching,
joint matching, and diversity (unique combinations / entropy). This is not FID
or CLIPScore, and it is not a human preference study.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from classify import classify_images, load_classifier
from config import ARTIFACTS_DIR, EVAL, RESULTS_DIR, SEEDS
from diffusion import generate, make_schedule
from metrics import diversity
from prompt import condition_indices, prompts_for_split
from train import load_model

DIMS = ("category", "color", "background")


def _score(predictions: list[tuple[int, ...]], target: tuple[int, int, int]) -> dict[str, float]:
    n = len(predictions)
    scores = {
        f"{dim}_accuracy": sum(int(row[index] == target[index]) for row in predictions) / n
        for index, dim in enumerate(DIMS)
    }
    scores["joint_accuracy"] = sum(int(row == target) for row in predictions) / n
    scores.update(diversity(predictions))
    return scores


def eval_split(
    data_dir: Path,
    split: str,
    n: int = EVAL["samples_per_prompt"],
    steps: int = 200,
    cfg_scale: float = 1.0,
    seed: int = SEEDS["eval"],
    sampler: str = "ddpm",
    model_path: Path = ARTIFACTS_DIR / "model.pt",
    classifier_path: Path = ARTIFACTS_DIR / "classifier.pt",
    results_dir: Path = RESULTS_DIR,
) -> dict[str, Any]:
    """Evaluate conditional vs unconditional generation on one split.

    ``n`` images are generated per prompt per mode. Both modes share the same
    initial noise seed, so the comparison is paired. On ``test``, run this once.
    """
    results_dir = Path(results_dir)
    results_dir.mkdir(parents=True, exist_ok=True)
    model, checkpoint = load_model(model_path)
    classifier = load_classifier(classifier_path)
    schedule = make_schedule(**checkpoint["diffusion"])
    rows: list[dict[str, Any]] = []
    for item in prompts_for_split(split):
        target = condition_indices(item)
        conditional = generate(
            model,
            target,
            n=n,
            steps=steps,
            cfg_scale=cfg_scale,
            seed=seed,
            schedule=schedule,
            sampler=sampler,
        )
        unconditional = generate(
            model,
            None,
            n=n,
            steps=steps,
            cfg_scale=1.0,
            seed=seed,
            schedule=schedule,
            sampler=sampler,
        )
        for mode, images in (("conditional", conditional), ("unconditional", unconditional)):
            predictions = classify_images(classifier, images)
            scores = _score(predictions, target)
            rows.append(
                {
                    "split": split,
                    "prompt": item["prompt"],
                    "mode": mode,
                    "n": n,
                    "steps": steps,
                    "cfg_scale": cfg_scale,
                    "sampler": sampler,
                    **scores,
                }
            )
    numeric_keys = [
        "category_accuracy",
        "color_accuracy",
        "background_accuracy",
        "joint_accuracy",
        "unique_ratio",
        "entropy",
    ]
    aggregate = {
        mode: {
            key: sum(row[key] for row in rows if row["mode"] == mode)
            / sum(1 for row in rows if row["mode"] == mode)
            for key in numeric_keys
        }
        for mode in ("conditional", "unconditional")
    }
    classifier_path_json = results_dir / "classifier.json"
    classifier_report = (
        json.loads(classifier_path_json.read_text(encoding="utf-8"))
        if classifier_path_json.exists()
        else None
    )
    payload = {
        "split": split,
        "n": n,
        "steps": steps,
        "cfg_scale": cfg_scale,
        "sampler": sampler,
        "seed": seed,
        "aggregate": aggregate,
        "prompts": rows,
        "classifier_val": classifier_report,
        "note": "proxy metrics: attribute classifier + unique-combination/entropy; no FID/CLIPScore",
    }
    (results_dir / f"eval_{split}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    with (results_dir / f"eval_{split}.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    return payload
