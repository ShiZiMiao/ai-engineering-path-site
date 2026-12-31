from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import torch

from clip import clip_loss
from config import load_config
from data import build_ocr_rows, render_ocr_image, save_ocr_rows
from ocr import build_templates, evaluate_ocr_rows, read_text, run_ocr


def test_symmetric_loss() -> None:
    torch.manual_seed(0)
    image = torch.nn.functional.normalize(torch.randn(6, 8), dim=-1)
    text = torch.nn.functional.normalize(torch.randn(6, 8), dim=-1)
    scale = torch.tensor(0.0)
    loss_a, _ = clip_loss(image, text, scale)
    loss_b, _ = clip_loss(text, image, scale)
    assert torch.allclose(loss_a, loss_b, atol=1e-6)


def test_clean_ocr_round_trip() -> None:
    rng = np.random.default_rng(0)
    for text in ("K87", "B12", "199"):
        image = render_ocr_image(text, rotation=0, blur=0, contrast=1.0, rng=rng)
        assert read_text(image) == text


def test_rotated_ocr_is_harder() -> None:
    rng = np.random.default_rng(1)
    image = render_ocr_image("K87", rotation=15, blur=2, contrast=0.3, rng=rng)
    assert read_text(image) != "K87"


def test_templates_from_train_images_round_trip() -> None:
    rng = np.random.default_rng(2)
    rows = []
    for text in ("K87", "B12", "199"):
        for _ in range(3):
            rows.append(
                {
                    "text": text,
                    "rotation_deg": 0,
                    "blur": 0,
                    "contrast": 1.0,
                    "image": render_ocr_image(text, 0, 0, 1.0, rng),
                }
            )
        rows.append(
            {
                "text": text,
                "rotation_deg": 15,
                "blur": 2,
                "contrast": 0.3,
                "image": render_ocr_image(text, 15, 2, 0.3, rng),
            }
        )
    templates = build_templates(rows)
    for row in rows:
        if row["rotation_deg"] == 0:
            assert read_text(row["image"], templates=templates) == row["text"]


def test_templates_from_real_train_split() -> None:
    config = load_config()
    rows = build_ocr_rows(config)
    train = [row for row in rows if row["split"] == "train"]
    clean = [
        row
        for row in train
        if row["rotation_deg"] == 0 and row["blur"] == 0 and row["contrast"] >= 0.99
    ]
    assert len(clean) >= 9
    templates = build_templates(train)
    for row in clean:
        assert read_text(row["image"], templates=templates) == row["text"]


def test_full_ocr_pipeline_on_real_split() -> None:
    config = load_config()
    rows = build_ocr_rows(config)
    train = [row for row in rows if row["split"] == "train"]
    val = [row for row in rows if row["split"] == "val"]
    test = [row for row in rows if row["split"] == "test"]
    report = evaluate_ocr_rows(train, val, test)
    assert report["test_images"] == 18
    assert report["test_exact_match"] == pytest.approx(2 / 9, abs=1e-4)
    assert report["by_rotation"] == pytest.approx({"0": 0.5, "5": 0.0, "10": 1 / 6, "15": 0.0})
    assert report["by_blur"] == pytest.approx({"0": 2 / 7, "1": 2 / 3, "2": 0.0})
    assert report["by_contrast"] == pytest.approx({"0.3": 0.25, "0.6": 1 / 6, "1.0": 0.25})
    assert report["n_by_rotation"] == {"0": 6, "10": 6, "15": 3, "5": 3}
    assert report["n_by_blur"] == {"0": 7, "1": 3, "2": 8}
    assert report["n_by_contrast"] == {"0.3": 4, "0.6": 6, "1.0": 8}


def test_run_ocr_writes_predictions(tmp_path: Path) -> None:
    config = load_config()
    rows = build_ocr_rows(config)
    save_ocr_rows(rows, tmp_path)
    report = run_ocr(config, tmp_path, tmp_path / "results")
    assert report["test_exact_match"] == pytest.approx(2 / 9, abs=1e-4)
    assert report["by_rotation"] == pytest.approx({"0": 0.5, "5": 0.0, "10": 1 / 6, "15": 0.0})
    assert report["by_blur"] == pytest.approx({"0": 2 / 7, "1": 2 / 3, "2": 0.0})
    assert report["by_contrast"] == pytest.approx({"0.3": 0.25, "0.6": 1 / 6, "1.0": 0.25})
    lines = (tmp_path / "results" / "ocr_predictions.csv").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 19
