"""Configuration helpers for chapter 19."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    """Load the JSON config; defaults live in configs/multimodal.json."""
    config_path = Path(path) if path else ROOT / "configs" / "multimodal.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["root"] = str(ROOT)
    return config


def candidate_captions(config: dict[str, Any], template_index: int = 0) -> list[dict[str, str]]:
    """Return all 24 attribute combinations as candidate captions."""
    template = config["templates"][template_index]
    out: list[dict[str, str]] = []
    for category in config["categories"]:
        for color in config["colors"]:
            for condition in config["conditions"]:
                out.append(
                    {
                        "category": category,
                        "color": color,
                        "condition": condition,
                        "text": template.format(
                            category=category, color=color, condition=condition
                        ),
                    }
                )
    return out
