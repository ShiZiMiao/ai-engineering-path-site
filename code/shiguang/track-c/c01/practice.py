"""C1 练习起点：3 个 TODO；tests/test_c1.py 在未实现时自动 skip，实现后自动按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
"""

from __future__ import annotations

from typing import Any


def license_decision(sources: dict[str, tuple[str, int]]) -> dict[str, Any]:
    """TODO 1：按来源给许可决定。

    输入：`sources` 为 {来源名: (行字段许可标签, 行数)}，如
        {"campus_notes": ("synthetic-a", 2), "unknown_source": ("unknown", 1)}。
    输出：字典，含四个键：
        "keep": 保留的来源名列表；
        "exclude": 整源排除的来源名列表（许可标签为 "unknown"）；
        "excluded_rows": 被排除来源的行数合计；
        "record": 每个来源一条决策记录列表，每条含 source、rows、license、
            decision（"keep" 或 "exclude"）、reason、residual_risk。
    约定：空字典返回
        {"keep": [], "exclude": [], "excluded_rows": 0, "record": []}。
    """
    raise NotImplementedError("TODO 1: license_decision")


def before_split_leak(splits: dict[str, list[dict[str, Any]]]) -> int:
    """TODO 2：统计跨 split 的精确重复条数（按 raw_text 文本）。

    输入：`splits` 为 {split 名: 行字典列表}，行里至少有 "raw_text"。
    输出：整数——某个 raw_text 若在多个 split 出现，除第一个出现的 split 外，
        其余每出现一次计 1。例：train 有 "甲"，val 有 "甲"，返回 1。
    约定：空字典返回 0。
    """
    raise NotImplementedError("TODO 2: before_split_leak")


def count_conservation(stats: dict[str, Any]) -> bool:
    """TODO 3：校验计数守恒。

    输入：`stats` 含 raw、license_dropped、clean_dropped、exact_dropped、
        near_dropped、final、train、val、test 九个键。
    输出：bool——raw − 四项掉量 == final 且 train + val + test == final 返回 True；
        缺任一键或任一等式不成立返回 False。
    约定：空字典返回 False。
    """
    raise NotImplementedError("TODO 3: count_conservation")
