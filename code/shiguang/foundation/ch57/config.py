"""Shared constants for chapter 21 (diffusion intuition).

The runtime values are loaded from ``configs/diffusion.json`` so that changing
the config changes the run. Rendering colours stay in code because they are a
drawing detail, not an experiment setting.
"""

from __future__ import annotations

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RESULTS_DIR = BASE_DIR / "results"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
CONFIG_PATH = BASE_DIR / "configs" / "diffusion.json"

DIFFUSION_CONFIG = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))

IMAGE_SIZE = int(DIFFUSION_CONFIG["image_size"])
CATEGORIES = list(DIFFUSION_CONFIG["categories"])
COLORS = list(DIFFUSION_CONFIG["colors"])
BACKGROUNDS = list(DIFFUSION_CONFIG["backgrounds"])
PER_COMBO = int(DIFFUSION_CONFIG["per_combo"])
SPLITS = tuple(DIFFUSION_CONFIG["splits"])
SPLIT_COMBOS = dict(DIFFUSION_CONFIG["splits"])
HELD_OUT = {
    key: [tuple(item) for item in value] for key, value in DIFFUSION_CONFIG["held_out"].items()
}

SEEDS = DIFFUSION_CONFIG["seeds"]
DIFFUSION = DIFFUSION_CONFIG["diffusion"]
MODEL = DIFFUSION_CONFIG["model"]
TRAIN = DIFFUSION_CONFIG["train"]
EVAL = DIFFUSION_CONFIG["eval"]

COLOR_RGB = {
    "红色": (205, 70, 70),
    "蓝色": (70, 105, 200),
    "灰色": (125, 125, 130),
}
BACKGROUND_RGB = {
    "白色": (244, 244, 242),
    "桌面": (212, 201, 184),
}
