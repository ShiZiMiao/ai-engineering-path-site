"""第 4 章练习：把 TODO 补完，再删掉 tests/test_practice.py 对应的 skip。

必做 TODO 对应正文必做 1–3、5；TODO 3 也用于必做 4 的修复前后分类。L3 TODO 对应挑战 1–3。
"""

from __future__ import annotations

from dataclasses import asdict

from train import TrainConfig


def initial_loss_gap_todo(loss: float, baseline: float) -> float:
    """TODO（必做 1）：返回初始 loss 与随机基线的差。"""
    raise NotImplementedError("补全 initial_loss_gap_todo")


def overfit_pass_todo(final_loss: float, acc: float, threshold: float = 0.05) -> bool:
    """TODO（必做 3）：判断单批过拟合是否达到 loss/acc 目标。"""
    raise NotImplementedError("补全 overfit_pass_todo")


def classify_symptom_todo(final_loss: float, val_acc: float, finite: bool) -> str:
    """TODO（必做 2/4）：把读数分为 nan/stuck/plateau/ok。"""
    raise NotImplementedError("补全 classify_symptom_todo")


def config_snapshot_todo(config: TrainConfig) -> dict[str, object]:
    """TODO（必做 5）：把配置转成可保存的字典。"""
    raise NotImplementedError("补全 config_snapshot_todo")


def smoke_assertions_todo(loss: float, param_delta: float, val_loss: float) -> bool:
    """TODO（必做 5）：smoke 要检查 loss/val 有限且参数确实变了。"""
    raise NotImplementedError("补全 smoke_assertions_todo")


def shrink_plan_todo(
    samples: int,
    hidden: int,
    epochs: int,
) -> tuple[int, int, int]:
    """TODO（L3 挑战 1）：给出减半后的数据/宽度/轮数。"""
    raise NotImplementedError("补全 shrink_plan_todo")


def determinism_max_diff_todo(runs: list[float]) -> float:
    """TODO（L3 挑战 2）：返回多次复跑读数的最大差值。"""
    raise NotImplementedError("补全 determinism_max_diff_todo")


def auto_triage_todo(row: dict[str, float]) -> tuple[str, ...]:
    """TODO（L3 挑战 3）：按规则给出 top-3 可能原因。"""
    raise NotImplementedError("补全 auto_triage_todo")


def asdict_example(config: TrainConfig) -> dict[str, object]:
    """示例：dataclasses.asdict 把配置变成普通字典。"""
    return asdict(config)
