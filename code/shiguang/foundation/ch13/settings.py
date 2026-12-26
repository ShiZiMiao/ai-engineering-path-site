"""第 13 章：从环境变量读取配置，默认值与案例口径一致。"""

import os


def max_price() -> float:
    """价格上限；环境变量 SHIGUANG_MAX_PRICE 可覆盖默认 200。"""
    raw = os.environ.get("SHIGUANG_MAX_PRICE", "200")
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"SHIGUANG_MAX_PRICE 不是数字：{raw!r}") from exc
    if value < 0:
        raise ValueError(f"SHIGUANG_MAX_PRICE 不能为负：{value}")
    return value
