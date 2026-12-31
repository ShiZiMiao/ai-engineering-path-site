"""Controlled prompt templates for chapter 21.

This is not a language model. The parser maps a small set of Chinese templates
to three attribute IDs; unknown or ambiguous prompts raise ``ValueError``.
"""

from __future__ import annotations

from typing import Any

from config import BACKGROUNDS, CATEGORIES, COLORS, HELD_OUT


def prompt_for_combo(combo: tuple[str, str, str]) -> str:
    category, color, background = combo
    return f"{color}的{category}，{background}背景"


def parse_prompt(text: str) -> dict[str, str]:
    """Parse one template such as ``红色的包，白色背景``.

    The parser accepts the exact vocabulary used by the synthetic data. It does
    not try to understand free-form language; a prompt with an unknown or
    ambiguous attribute is rejected instead of silently guessing.
    """
    found: dict[str, list[str]] = {"category": [], "color": [], "background": []}
    for value in CATEGORIES:
        if value in text:
            found["category"].append(value)
    for value in COLORS:
        if value in text:
            found["color"].append(value)
    for value in BACKGROUNDS:
        if value in text:
            found["background"].append(value)
    for dimension, values in found.items():
        if len(values) != 1:
            allowed = {
                "category": CATEGORIES,
                "color": COLORS,
                "background": BACKGROUNDS,
            }[dimension]
            raise ValueError(
                f"提示里的 {dimension} 必须恰好出现一个；收到 {values or '空'}；"
                f"可用值：{', '.join(allowed)}"
            )
    return {
        "category": found["category"][0],
        "color": found["color"][0],
        "background": found["background"][0],
    }


def condition_indices(parsed: dict[str, str]) -> tuple[int, int, int]:
    return (
        CATEGORIES.index(parsed["category"]),
        COLORS.index(parsed["color"]),
        BACKGROUNDS.index(parsed["background"]),
    )


def null_condition() -> tuple[int, int, int]:
    """Return the null condition used for classifier-free guidance."""
    return (len(CATEGORIES), len(COLORS), len(BACKGROUNDS))


def prompts_for_split(split: str) -> list[dict[str, Any]]:
    """Return the three prompts attached to the held-out combinations."""
    if split not in HELD_OUT:
        raise ValueError(f"unknown split: {split}")
    rows = []
    for combo in HELD_OUT[split]:
        parsed = {"category": combo[0], "color": combo[1], "background": combo[2]}
        rows.append({"prompt": prompt_for_combo(combo), **parsed, "combo": combo})
    return rows
