"""Shared constants for chapter 20 (P3 image understanding).

The runtime values are loaded from ``configs/p3.json`` so that changing the
config changes the run. Rendering colours stay in code because they are a
drawing detail, not an experiment setting.
"""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
CONFIG_PATH = BASE_DIR / "configs" / "p3.json"

P3_CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

IMAGE_SIZE = int(P3_CONFIG["image_size"])
N_ITEMS = int(P3_CONFIG["items"])
CATEGORIES = list(P3_CONFIG["categories"])
COLORS = list(P3_CONFIG["colors"])
CONDITIONS = list(P3_CONFIG["conditions"])
TEXTS = list(P3_CONFIG["texts"])
N_PER_CATEGORY = N_ITEMS // len(CATEGORIES)

COLOR_RGB = {
    "红色": (205, 70, 70),
    "蓝色": (70, 105, 200),
    "灰色": (125, 125, 130),
}

SPLITS = tuple(P3_CONFIG["splits"])
SPLIT_ITEMS = dict(P3_CONFIG["splits"])
SPLIT_IMAGES = dict(P3_CONFIG["split_images"])

SEEDS = P3_CONFIG["seeds"]
COST = P3_CONFIG["cost_assumptions"]
VLM_ASSUMPTIONS = P3_CONFIG["vlm_assumptions"]
SELLER_RATES = P3_CONFIG["seller_rates"]
CNN_CONFIG = P3_CONFIG["cnn"]
