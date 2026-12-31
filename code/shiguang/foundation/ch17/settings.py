"""第 17 章：实验参数；环境变量可覆盖默认值。"""

import os


def _positive_float(name: str, default: float) -> float:
    raw = os.environ.get(name, str(default))
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} 不是数字：{raw!r}") from exc
    if value <= 0:
        raise ValueError(f"{name} 必须大于 0：{value}")
    return value


def _positive_int(name: str, default: int) -> int:
    raw = os.environ.get(name, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} 不是整数：{raw!r}") from exc
    if value < 1:
        raise ValueError(f"{name} 必须 >= 1：{value}")
    return value


def delay() -> float:
    """每次模拟查询等待的秒数；默认 0.2。"""
    return _positive_float("SHIGUANG_DELAY", 0.2)


def workers() -> int:
    """I/O 查询的线程数；默认 8。"""
    return _positive_int("SHIGUANG_WORKERS", 8)


def cpu_workers() -> int:
    """CPU 对比的线程/进程数；默认 4。"""
    return _positive_int("SHIGUANG_CPU_WORKERS", 4)


def cpu_rounds() -> int:
    """CPU 任务的循环规模；默认 1500000。"""
    return _positive_int("SHIGUANG_CPU_ROUNDS", 1_500_000)


def fail_ids() -> frozenset[str]:
    """要注入失败的 item_id，逗号分隔；默认空集。"""
    raw = os.environ.get("SHIGUANG_FAIL_IDS", "")
    return frozenset(part.strip() for part in raw.split(",") if part.strip())
