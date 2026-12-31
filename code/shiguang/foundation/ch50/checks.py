"""Rule-based checks for the chapter 14 evaluation set.

The four checks mirror the four columns used in chapter 12: format, fact,
length and coverage.  They only inspect checkable fields (condition words,
selling-point vocabulary and numbers); they are not a general factuality
metric.
"""

from __future__ import annotations

import re
from typing import Protocol

CATEGORIES = ("数码", "图书", "生活用品", "家具")
CONDITIONS = ("全新", "九成新", "八成新")

POINTS_BY_CATEGORY: dict[str, tuple[str, ...]] = {
    "数码": ("青轴", "箱说全", "手感好", "续航长", "降噪", "轻便", "无划痕", "配件齐"),
    "图书": ("排版清晰", "无笔记", "封面完好", "无划线", "配件齐"),
    "生活用品": ("易清洗", "不粘锅", "轻便", "大容量", "无划痕"),
    "家具": ("稳固", "可折叠", "省空间", "实木", "无划痕"),
}

DISTRACTORS = (
    "蓝牙",
    "支持快充",
    "全国联保",
    "附赠收纳袋",
    "智能联动",
    "防水",
    "可定制",
    "进口材质",
)

NOUNS_BY_CATEGORY: dict[str, tuple[str, ...]] = {
    "数码": ("机械键盘", "耳机", "显示器", "鼠标"),
    "图书": ("教材", "小说", "画册"),
    "生活用品": ("炒锅", "保温杯", "收纳盒"),
    "家具": ("书架", "衣架", "边桌"),
}

ALL_POINTS = tuple(
    dict.fromkeys(point for points in POINTS_BY_CATEGORY.values() for point in points)
)
ALL_POINTS_SET = frozenset(ALL_POINTS)
ALL_CLAIMS = ALL_POINTS + DISTRACTORS
ALL_NOUNS = tuple(dict.fromkeys(noun for nouns in NOUNS_BY_CATEGORY.values() for noun in nouns))

TASKS = ("title_rewrite", "selling_points", "desc_compress", "tone_rewrite")

FORMAT_PREFIX = {
    "title_rewrite": "标题：",
    "selling_points": "卖点：",
    "desc_compress": "描述：",
    "tone_rewrite": "改写：",
}

LENGTH_LIMITS = {
    "title_rewrite": 20,
    "selling_points": 60,
    "desc_compress": 60,
    "tone_rewrite": 60,
}

NUMBER_RE = re.compile(r"\d+")


class ItemLike(Protocol):
    """Minimal item shape used by the checks."""

    task_type: str
    input_text: str


def body(text: str, task_type: str) -> str:
    """Return the answer body without its fixed prefix."""
    prefix = FORMAT_PREFIX[task_type]
    return text[len(prefix) :] if text.startswith(prefix) else text


def split_items(text: str) -> list[str]:
    """Split a ``卖点：`` answer into bullet items."""
    return [line[2:].strip() for line in text.splitlines() if line.strip().startswith("- ")]


def claims_in(text: str) -> set[str]:
    """Return vocabulary claims (selling points and distractors) found in ``text``."""
    return {claim for claim in ALL_CLAIMS if claim in text}


def conditions_in(text: str) -> set[str]:
    """Return condition words found in ``text``."""
    return {condition for condition in CONDITIONS if condition in text}


def format_ok(task_type: str, text: str) -> bool:
    """格式合规：固定前缀 + 非空正文。"""
    prefix = FORMAT_PREFIX[task_type]
    return text.startswith(prefix) and bool(body(text, task_type).strip())


def fact_ok(task_type: str, input_text: str, text: str, instruction_text: str = "") -> bool:
    """事实一致：只查可核对字段，不声称通用事实正确。"""
    allowed_claims = claims_in(input_text)
    used_claims = claims_in(text)
    if not used_claims.issubset(allowed_claims):
        return False

    input_conditions = conditions_in(input_text)
    text_conditions = conditions_in(text)
    if text_conditions and not text_conditions.issubset(input_conditions):
        return False
    if task_type in {"title_rewrite", "desc_compress", "tone_rewrite"} and not text_conditions:
        return False

    allowed_numbers = set(NUMBER_RE.findall(input_text)) | set(NUMBER_RE.findall(instruction_text))
    for number in NUMBER_RE.findall(text):
        if number not in allowed_numbers:
            return False

    if any(noun in text and noun not in input_text for noun in ALL_NOUNS):
        return False

    for category in CATEGORIES:
        if category in text and category not in input_text:
            return False

    if task_type == "selling_points":
        for item in split_items(text):
            if item and item not in input_text:
                return False
    return True


def length_ok(task_type: str, text: str) -> bool:
    """长度：标题 ≤20 字；描述/改写 ≤60 字；卖点 ≥3 条。"""
    answer = body(text, task_type)
    if task_type == "title_rewrite":
        return len(answer) <= LENGTH_LIMITS[task_type]
    if task_type in {"desc_compress", "tone_rewrite"}:
        return len(answer) <= LENGTH_LIMITS[task_type]
    if task_type == "selling_points":
        return len(split_items(answer)) >= 3
    return False


def coverage_ok(task_type: str, text: str) -> bool:
    """要点覆盖：标题/描述 ≥1 个卖点；卖点 ≥2 个卖点；改写不设。"""
    count = len(claims_in(text) & ALL_POINTS_SET)
    if task_type in {"title_rewrite", "desc_compress"}:
        return count >= 1
    if task_type == "selling_points":
        return count >= 2
    if task_type == "tone_rewrite":
        return True
    return False


def coverage_count(text: str) -> int:
    """How many distinct selling points appear in ``text`` (0-3)."""
    return min(3, len(claims_in(text) & ALL_POINTS_SET))


def check_all(item: ItemLike, text: str, instruction_text: str = "") -> dict[str, bool]:
    """Run the four checks for one item/output pair."""
    return {
        "format": format_ok(item.task_type, text),
        "fact": fact_ok(item.task_type, item.input_text, text, instruction_text),
        "length": length_ok(item.task_type, text),
        "coverage": coverage_ok(item.task_type, text),
    }


def pass_all(checks: dict[str, bool]) -> bool:
    """Strict all-pass diagnostic."""
    return all(checks[name] for name in ("format", "fact", "length", "coverage"))


def overall(checks: dict[str, bool], weights: dict[str, float]) -> float:
    """Fixed-weight composite score used by the chapter."""
    return sum(weights[name] * float(checks[name]) for name in weights)
