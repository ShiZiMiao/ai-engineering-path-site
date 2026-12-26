"""C2 练习起点：4 个 TODO；tests/test_c02.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
"""

from __future__ import annotations

from typing import Any


def pick_checks(kind: str) -> dict[str, str]:
    """TODO 1：给一个检查类别返回“它验证什么 / 失败时回到哪里”。

    输入：`kind` 取 "software_test"、"data_test"、"model_eval"、"regression_eval" 之一。
    输出：含 "verifies" 与 "where_to_fix" 两个键的字典。
    约定：未知 kind 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: pick_checks")


def eta_supports_decision(
    diff_point: float,
    ci_low: float,
    ci_high: float,
    guardrail_degraded: bool,
) -> str:
    """TODO 2：按“护栏优先 + 区间跨 0”给出 ship/hold/rollback。

    规则：guardrail_degraded 为 True → "rollback"；
        否则 ci_low > 0 且 diff_point > 0 → "ship"；
        否则 → "hold"（包括区间跨 0 或整体向下的情况，统一待定/回滚由调用方细分）。
    约定：区间下界大于上界时抛 ValueError。
    """
    raise NotImplementedError("TODO 2: eta_supports_decision")


def polluted_items(
    eval_texts: dict[str, str],
    train_texts: list[str],
    threshold: float = 0.7,
) -> list[str]:
    """TODO 3：找出与训练文本字符 5-gram 包含率 ≥ threshold（或精确子串命中）的评测题 ID。

    输入：`eval_texts` 为 {评测题 ID: 文本}；`train_texts` 为训练文本列表；
        `threshold` 在 (0, 1] 内，越界抛 ValueError。
    输出：被命中的评测题 ID 列表，按字典序排列；无命中返回 []。
    """
    raise NotImplementedError("TODO 3: polluted_items")


def repro_missing(manifest: dict[str, Any]) -> list[str]:
    """TODO 4：返回构造复现清单缺失的顶层字段名（code_version/data_version/model_card/
    hyperparams/seed/environment/command/result_record）以及 skip_checks 中缺 reason 的条目名。

    约定：空字典返回全部 8 个缺失字段名；其他键不检查。
    """
    raise NotImplementedError("TODO 4: repro_missing")
