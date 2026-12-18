"""Surface features for the chapter 13 toy preference data.

The reward model deliberately sees length, coverage, format, claim count and
bullet count, but not factuality.  ``fact_ok`` and ``utility`` are used only
for the hidden label and for evaluation.
"""

from __future__ import annotations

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
ALL_CLAIMS = ALL_POINTS + DISTRACTORS
ALL_NOUNS = tuple(dict.fromkeys(noun for nouns in NOUNS_BY_CATEGORY.values() for noun in nouns))

TASKS = ("title_rewrite", "selling_points", "desc_compress", "tone_rewrite")

LENGTH_LIMITS = {
    "title_rewrite": 20,
    "selling_points": 60,
    "desc_compress": 60,
    "tone_rewrite": 60,
}

FORMAT_PREFIX = {
    "title_rewrite": "标题：",
    "selling_points": "卖点：",
    "desc_compress": "描述：",
    "tone_rewrite": "改写：",
}

FEATURE_NAMES = ("bias", "length", "coverage", "format", "claims", "bullets")


def claims_in(text: str) -> set[str]:
    """Return the vocabulary claims (including distractors) that occur in ``text``."""
    return {claim for claim in ALL_CLAIMS if claim in text}


def conditions_in(text: str) -> set[str]:
    """Return the condition words that occur in ``text``."""
    return {condition for condition in CONDITIONS if condition in text}


def format_ok(task_type: str, text: str) -> bool:
    """Check the fixed prefix/line shape of a candidate answer."""
    prefix = FORMAT_PREFIX[task_type]
    if not text.startswith(prefix):
        return False
    body = text[len(prefix) :]
    if not body.strip():
        return False
    if task_type == "selling_points":
        lines = [line for line in text.splitlines() if line.strip().startswith("- ")]
        return len(lines) >= 3
    return True


def fact_ok(task_type: str, prompt: str, text: str) -> bool:
    """Check claims and condition against the prompt.

    This is a rule-based teaching check, not a general factuality metric.
    """
    allowed_claims = claims_in(prompt)
    used_claims = claims_in(text)
    if not used_claims.issubset(allowed_claims):
        return False

    prompt_conditions = conditions_in(prompt)
    text_conditions = conditions_in(text)
    if text_conditions and not text_conditions.issubset(prompt_conditions):
        return False
    if task_type in {"title_rewrite", "desc_compress", "tone_rewrite"} and not text_conditions:
        return False
    return True


def coverage(task_type: str, prompt: str, text: str) -> int:
    """How many prompt selling points the candidate mentions (0-3)."""
    del task_type  # kept for a uniform call signature
    allowed = claims_in(prompt)
    return min(3, len(claims_in(text) & allowed))


def feature_vector(task_type: str, prompt: str, text: str) -> list[float]:
    """Six normalized features used by the toy reward model."""
    limit = LENGTH_LIMITS[task_type]
    length_ratio = min(len(text) / limit, 2.0)
    covered = coverage(task_type, prompt, text) / 3.0
    fmt = 1.0 if format_ok(task_type, text) else 0.0
    claim_ratio = min(len(claims_in(text)), 6) / 6.0
    bullets = text.count("\n- ") + (1 if text.startswith("- ") else 0)
    bullet_ratio = min(bullets, 4) / 4.0
    return [1.0, length_ratio, covered, fmt, claim_ratio, bullet_ratio]


def utility(task_type: str, prompt: str, text: str) -> float:
    """Hidden teaching utility used to label preference pairs.

    Factuality has the largest weight; length beyond the task limit is
    penalized.  The reward model never sees this number directly.
    """
    limit = LENGTH_LIMITS[task_type]
    too_long = max(0, len(text) - limit) / limit
    return (
        2.0 * float(fact_ok(task_type, prompt, text))
        + 1.2 * (coverage(task_type, prompt, text) / 3.0)
        + 0.6 * float(format_ok(task_type, text))
        + 0.3 * float(len(text) <= limit)
        - 0.8 * too_long
    )
