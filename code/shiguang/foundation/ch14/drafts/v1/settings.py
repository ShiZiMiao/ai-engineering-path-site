"""构造示例：不是某个 AI 产品的真实输出。默认价格上限被改成 300。"""

import os


def max_price() -> float:
    """价格上限；环境变量 SHIGUANG_MAX_PRICE 可覆盖默认 300。"""
    raw = os.environ.get("SHIGUANG_MAX_PRICE", "300")
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"SHIGUANG_MAX_PRICE 不是数字：{raw!r}") from exc
    if value < 0:
        raise ValueError(f"SHIGUANG_MAX_PRICE 不能为负：{value}")
    return value


def category() -> str:
    """品类筛选；SHIGUANG_CATEGORY 未设置、空或纯空白时不过滤。"""
    return os.environ.get("SHIGUANG_CATEGORY", "").strip()
