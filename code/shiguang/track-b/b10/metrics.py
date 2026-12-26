"""b10 指标适配：公共评测包只读别名加载；本地只做 Wilson 区间薄封装。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
`code/shiguang/common/evaluation/intervals.py` 是 Wilson 区间唯一真源：本文件按文件路径
以别名 common_eval_intervals 只读加载 wilson_interval（不复制、不改写）。
注意：公共 intervals.py 以 `from metrics import ...` 引用同目录的公共 metrics.py；
本目录自身也有 metrics.py，加载时临时把公共 metrics 模块挂到 `metrics` 名下，加载后恢复。
口径校验、看板汇总、描述性拆解、长期累计与治理检查在各自模块实现，不在本文件重写公共包已有函数。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

COMMON_EVALUATION = Path(__file__).resolve().parents[2] / "common" / "evaluation"
COMMON_INTERVALS_PATH = COMMON_EVALUATION / "intervals.py"
COMMON_METRICS_PATH = COMMON_EVALUATION / "metrics.py"

Z_95 = 1.96


def _load_common_intervals() -> ModuleType:
    """按文件路径只读加载公共评测包 intervals.py，起别名避免与本文件冲突。"""
    if "common_eval_intervals" in sys.modules:
        return sys.modules["common_eval_intervals"]
    metrics_spec = importlib.util.spec_from_file_location("common_eval_metrics_core", COMMON_METRICS_PATH)
    if metrics_spec is None or metrics_spec.loader is None:
        raise ImportError(f"无法加载公共评测包：{COMMON_METRICS_PATH}")
    common_metrics = importlib.util.module_from_spec(metrics_spec)
    metrics_spec.loader.exec_module(common_metrics)
    intervals_spec = importlib.util.spec_from_file_location("common_eval_intervals", COMMON_INTERVALS_PATH)
    if intervals_spec is None or intervals_spec.loader is None:
        raise ImportError(f"无法加载公共评测包：{COMMON_INTERVALS_PATH}")
    module = importlib.util.module_from_spec(intervals_spec)
    previous = sys.modules.get("metrics")
    sys.modules["metrics"] = common_metrics
    try:
        intervals_spec.loader.exec_module(module)
    finally:
        if previous is not None:
            sys.modules["metrics"] = previous
        else:
            sys.modules.pop("metrics", None)
    sys.modules["common_eval_intervals"] = module
    return module


try:
    _common = _load_common_intervals()
    wilson_interval = _common.wilson_interval
    COMMON_INTERVALS_AVAILABLE = True
except Exception as exc:  # noqa: BLE001
    _load_error = str(exc)
    COMMON_INTERVALS_AVAILABLE = False

    def wilson_interval(successes: int, n: int, z: float) -> tuple[float, float]:  # type: ignore[no-redef]
        raise ImportError(f"公共评测包 intervals 不可用：{_load_error}")


def wilson_summary(successes: int, n: int, z: float = Z_95) -> dict[str, Any]:
    """单个比率的 Wilson 区间（只读调用公共包）；返回率与上下界。"""
    if n <= 0:
        raise ValueError("n must be > 0")
    low, high = wilson_interval(int(successes), int(n), float(z))
    return {
        "successes": int(successes),
        "n": int(n),
        "rate": successes / n,
        "wilson_low": float(low),
        "wilson_high": float(high),
    }


__all__ = [
    "COMMON_EVALUATION",
    "COMMON_INTERVALS_PATH",
    "COMMON_INTERVALS_AVAILABLE",
    "Z_95",
    "wilson_interval",
    "wilson_summary",
]
