"""第 15 章：从环境变量读取配置；导出默认关闭。"""

import os
from pathlib import Path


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


def category() -> str:
    """品类筛选；SHIGUANG_CATEGORY 未设置、空或纯空白时不过滤。"""
    return os.environ.get("SHIGUANG_CATEGORY", "").strip()


def export_enabled() -> bool:
    """SHIGUANG_EXPORT 为 1/true/yes/on 时开启导出；默认关闭。"""
    raw = os.environ.get("SHIGUANG_EXPORT", "").strip().lower()
    return raw in {"1", "true", "yes", "on"}


def export_path() -> Path:
    """导出文件路径；SHIGUANG_EXPORT_PATH 可覆盖，默认当前目录 export.csv。"""
    raw = os.environ.get("SHIGUANG_EXPORT_PATH", "").strip()
    return Path(raw or "export.csv")
