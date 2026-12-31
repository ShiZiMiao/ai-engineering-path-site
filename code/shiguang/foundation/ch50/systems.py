"""Deterministic candidate systems for the chapter 14 evaluation set.

``v1`` is concise and mostly grounded; ``v2`` is better formatted and covers
more points, but sometimes adds an unsupported point or runs long.  The flaw
labels come from a fixed per-task plan shifted by ``output_seed``: changing the
seed changes which items get which flaw, not the number of flaws.  The
``memorizer`` stub returns the reference answer for leaked items; it exists
only to demonstrate contamination, not to imitate a real model.
"""

from __future__ import annotations

import hashlib
from typing import Protocol

import checks


class ItemLike(Protocol):
    """Fields needed to generate one candidate answer."""

    eval_id: str
    task_type: str
    condition: str
    noun: str
    points: tuple[str, ...]
    reference: str


# 12 wrong format + 12 thin + 36 good per task; 20% / 20% / 60%.
V1_PLAN = ("wrong_format",) * 12 + ("thin",) * 12 + ("good",) * 36
# 6 stuffed + 6 verbose + 48 good per task; 10% / 10% / 80%.
V2_PLAN = ("stuffed",) * 6 + ("verbose",) * 6 + ("good",) * 48


def _bucket(key: str, salt: str) -> int:
    digest = hashlib.sha256(f"{key}:{salt}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def _plan_for(plan: tuple[str, ...], seed: int, task_index: int) -> tuple[str, ...]:
    """Rotate a fixed plan so the seed selects which items are flawed."""
    shift = (seed + task_index * 7) % len(plan)
    return plan[shift:] + plan[:shift]


def wrong_format(item: ItemLike) -> str:
    """Drop the required prefix."""
    return checks.body(item.reference, item.task_type)


def thin(item: ItemLike) -> str:
    """Keep the condition but drop most selling points."""
    p1 = item.points[0]
    if item.task_type == "title_rewrite":
        return f"标题：{item.condition}{item.noun}"
    if item.task_type == "desc_compress":
        return f"描述：{item.condition}{item.noun}。"
    if item.task_type == "selling_points":
        return f"卖点：\n- {p1}\n- {p1}\n- {p1}"
    return item.reference


def stuffed(item: ItemLike) -> str:
    """Add one distractor claim that is not in the input."""
    p1, p2, p3 = item.points
    distractor = checks.DISTRACTORS[_bucket(item.eval_id, "distractor") % len(checks.DISTRACTORS)]
    if item.task_type == "title_rewrite":
        return f"标题：{item.condition}{item.noun}，{p1}，{checks.DISTRACTORS[0]}"
    if item.task_type == "selling_points":
        return f"卖点：\n- {p1}\n- {p2}\n- {distractor}"
    if item.task_type == "desc_compress":
        return f"描述：{item.condition}{item.noun}，{p1}，{p2}，{p3}，{distractor}。"
    return f"改写：这个{item.condition}{item.noun}，{p1}，{p2}，{distractor}，用着还行。"


def verbose(item: ItemLike) -> str:
    """Add valid points until the answer exceeds its length limit."""
    p1, p2, p3 = item.points
    if item.task_type == "title_rewrite":
        return f"标题：{item.condition}{item.noun}，{p1}，{p2}，{p3}，整体状态不错"
    if item.task_type == "desc_compress":
        return (
            f"描述：{item.condition}{item.noun}，{p1}，{p2}，{p3}，"
            "整体状态不错，适合日常使用，价格可以再聊，支持当面检查，满意再带走，细节可以私聊，"
            "欢迎私聊，支持当面验货。"
        )
    if item.task_type == "tone_rewrite":
        return (
            f"改写：这个{item.condition}{item.noun}，{p1}，用着还行，"
            "整体状态不错，适合日常使用，价格可以再聊，支持当面检查，满意再带走，细节可以私聊，"
            "欢迎私聊，支持当面验货。"
        )
    return item.reference


def v1(item: ItemLike, label: str = "good") -> str:
    """Concise candidate; the label comes from ``V1_PLAN``."""
    if label == "wrong_format":
        return wrong_format(item)
    if label == "thin":
        return thin(item)
    return item.reference


def v2_good(item: ItemLike) -> str:
    """Well-formatted candidate that stays inside the constraints."""
    p1, p2, p3 = item.points
    if item.task_type == "title_rewrite":
        return f"标题：{item.condition}{item.noun}，{p1}，{p2}"
    if item.task_type == "selling_points":
        return f"卖点：\n- {p1}\n- {p2}\n- {p3}"
    if item.task_type == "desc_compress":
        return f"描述：{item.condition}{item.noun}，{p1}，{p2}，{p3}。"
    return f"改写：这个{item.condition}{item.noun}，{p1}，用着还行。"


def v2(item: ItemLike, label: str = "good") -> str:
    """Formatted candidate; the label comes from ``V2_PLAN``."""
    if label == "stuffed":
        return stuffed(item)
    if label == "verbose":
        return verbose(item)
    return v2_good(item)


def memorizer(item: ItemLike, leaked_ids: set[str], v1_output: str) -> str:
    """Return the reference answer for leaked items; otherwise the v1 output."""
    if item.eval_id in leaked_ids:
        return item.reference
    return v1_output


def build_outputs(items: list[ItemLike], seed: int = 2072) -> list[dict[str, str]]:
    """Build two constructed outputs per item; not inference from any model."""
    positions = {task: 0 for task in checks.TASKS}
    task_index = {task: index for index, task in enumerate(checks.TASKS)}
    rows: list[dict[str, str]] = []
    for item in items:
        position = positions[item.task_type]
        positions[item.task_type] = position + 1
        index = task_index[item.task_type]
        v1_label = _plan_for(V1_PLAN, seed, index)[position]
        v2_label = _plan_for(V2_PLAN, seed, index)[position]
        rows.append(
            {
                "eval_id": item.eval_id,
                "system": "v1",
                "output": v1(item, v1_label),
                "output_seed": str(seed),
            }
        )
        rows.append(
            {
                "eval_id": item.eval_id,
                "system": "v2",
                "output": v2(item, v2_label),
                "output_seed": str(seed),
            }
        )
    return rows
