"""P3 interface: load the chapter-19 checkpoint and label a folder of images."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from clip import load_artifacts, predict_attributes, zero_shot_scores


def run(artifacts: Path, images: Path, out: Path) -> int:
    config_path = artifacts / "config.json"
    labels_path = artifacts / "labels.json"
    if not (config_path.exists() and labels_path.exists()):
        raise SystemExit(f"missing config.json/labels.json in {artifacts}")
    artifact_config = json.loads(config_path.read_text(encoding="utf-8"))
    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    model, vocab, config, seed = load_artifacts(artifacts)
    for key in ("categories", "colors", "conditions"):
        if key in labels:
            config[key] = labels[key]
    config["templates"] = artifact_config.get(
        "templates", labels.get("templates", config["templates"])
    )
    paths = sorted(p for p in images.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"})
    if not paths:
        raise SystemExit(f"no images found in {images}")
    rows = [{"path": str(path), "caption": ""} for path in paths]
    scores, candidates = zero_shot_scores(model, rows, vocab, config, 0)
    pred = predict_attributes(scores, candidates, config)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["image", "category", "color", "condition", "top_score"])
        for i, path in enumerate(paths):
            writer.writerow(
                [
                    path.name,
                    pred["category"][i],
                    pred["color"][i],
                    pred["condition"][i],
                    f"{scores[i].max():.4f}",
                ]
            )
    print(
        f"model seed={seed}; encoder={artifact_config.get('encoder')}; {len(paths)} images -> {out}"
    )
    print(f"labels: {config['categories']} / {config['colors']} / {config['conditions']}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--artifacts", type=Path, default=Path(__file__).resolve().parent / "artifacts"
    )
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=Path("predictions.csv"))
    args = parser.parse_args()
    return run(args.artifacts, args.images, args.out)


if __name__ == "__main__":
    raise SystemExit(main())
