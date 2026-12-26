"""b04 指标：公共评测包的只读别名加载 + 本地 LogLoss 补充。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
code/shiguang/common/evaluation/metrics.py 是唯一真源：roc_auc_score 等按路径
只读别名加载（common_eval_metrics），不复制、不改写公共包；
公共包未提供 LogLoss，本目录按交叉熵口径本地补充，README 注明来源。
"""

from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path
from types import ModuleType
from typing import Sequence

COMMON_EVALUATION = Path(__file__).resolve().parents[2] / "common" / "evaluation"
COMMON_METRICS_PATH = COMMON_EVALUATION / "metrics.py"


def _load_common_metrics() -> ModuleType:
    """按文件路径只读加载公共评测包 metrics.py，起别名避免与本文件冲突。"""
    if "common_eval_metrics" in sys.modules:
        return sys.modules["common_eval_metrics"]
    spec = importlib.util.spec_from_file_location("common_eval_metrics", COMMON_METRICS_PATH)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载公共评测包：{COMMON_METRICS_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["common_eval_metrics"] = module
    spec.loader.exec_module(module)
    return module


_common = _load_common_metrics()
roc_auc_score = _common.roc_auc_score

__all__ = ["COMMON_EVALUATION", "log_loss", "roc_auc_score"]


def log_loss(y_true: Sequence[int], probs: Sequence[float]) -> float:
    """二分类 LogLoss（交叉熵）：公共包未提供，本目录补充；概率裁剪到 [1e-12, 1-1e-12] 防 log(0)。"""
    if len(y_true) != len(probs) or not y_true:
        raise ValueError("y_true 与 probs 必须等长且非空")
    eps = 1e-12
    total = 0.0
    for label, prob in zip(y_true, probs):
        clipped = min(max(float(prob), eps), 1.0 - eps)
        total += -(int(label) * math.log(clipped) + (1 - int(label)) * math.log(1.0 - clipped))
    return total / len(y_true)
