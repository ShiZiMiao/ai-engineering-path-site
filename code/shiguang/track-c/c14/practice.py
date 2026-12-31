"""C14 练习起点：5 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；夹具是测试夹具，不是数据集；
练习只验证函数行为，不产生业务读数，也不是真实上线结论、招聘结论或法律意见。
"""

from __future__ import annotations


def locator_ok(evidence: str) -> bool:
    """TODO 1：判断 evidence 是否每个部分都是 `工件#字段位置`（多个用逗号或分号分隔）。

    输入：evidence 字符串；空串、任一部分缺 `#`、`#` 两侧为空、含空段（如末尾多一个分隔符）都返回 False。
    输出：bool。
    """
    raise NotImplementedError("TODO 1: locator_ok")


def ready_item_passes(status: str, evidence: str, reason: str) -> bool:
    """TODO 2：清单项是否通过。done 需要可读 evidence（locator_ok 为真）；pending 不通过；na 不通过（记 skip）。

    输入：status ∈ {"done","pending","na"}；evidence 与 reason 为字符串。
    输出：bool。约定：未知 status 抛 ValueError。
    """
    raise NotImplementedError("TODO 2: ready_item_passes")


def due_within_window(retro_date: str, due: str, max_days: int) -> bool:
    """TODO 3：行动项期限是否在示例窗口内。同一天或未来不超过 max_days 天为 True；过去日期为 False。

    输入：retro_date 与 due 为 ISO 日期字符串（YYYY-MM-DD），max_days 为正整数。
    输出：bool。约定：日期格式非法或 max_days <= 0 抛 ValueError。
    """
    raise NotImplementedError("TODO 3: due_within_window")


def combine_status(statuses: list[str]) -> str:
    """TODO 4：四阶段汇总状态。任一 fail → fail；否则任一 ok_with_skip → ok_with_skip；否则 ok。

    输入：非空列表，元素 ∈ {"ok","ok_with_skip","fail"}。
    输出：str。约定：空列表或未知状态抛 ValueError。
    """
    raise NotImplementedError("TODO 4: combine_status")


def overclaim_hits(text: str, terms: list[str]) -> list[str]:
    """TODO 5：返回 text 中命中的过度声称词，按 terms 顺序列出（去重，未命中返回空列表）。

    输入：text 字符串；terms 字符串列表（空列表返回空）。
    输出：list[str]。约定：非字符串参数抛 ValueError。
    """
    raise NotImplementedError("TODO 5: overclaim_hits")
