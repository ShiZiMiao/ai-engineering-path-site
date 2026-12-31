"""C8 练习起点：4 个 TODO；tests/test_c08.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
夹具是测试夹具，不是数据集；练习只验证函数行为，不产生业务读数。
"""

from __future__ import annotations

from typing import Any


def lsh_collision_prob(similarity: float, bands: int, rows: int) -> float:
    """TODO 1：LSH 撞桶概率 1-(1-s^r)^b。

    输入：similarity ∈ [0,1]；bands、rows 为正整数。
    输出：float，至少一个 band 完全相同的概率。
    约定：similarity 越界或 bands/rows 非正抛 ValueError。
    """
    raise NotImplementedError("TODO 1: lsh_collision_prob")


def dedup_by_hash(docs: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, str]]]:
    """TODO 2：按规范化文本的 SHA-256 做精确去重。

    输入：docs 为 [{doc_id, text}, ...]。
    输出：(kept_ids, dropped)，kept_ids 为保留的 doc_id 列表（按输入顺序，保留首条）；
        dropped 为 [{doc_id, duplicate_of}, ...]。
    约定：空列表返回 ([], [])；缺 doc_id 或 text 抛 ValueError。
    """
    raise NotImplementedError("TODO 2: dedup_by_hash")


def counts_conserved(counts: dict[str, int]) -> bool:
    """TODO 3：校验计数守恒。

    输入：counts 含 raw、license_dropped、clean_dropped、exact_dropped、
        near_dropped、final、train、val、test 九个键。
    输出：raw − 四项掉量 == final 且 train + val + test == final 返回 True；
        缺任一键或等式不成立返回 False。
    约定：空字典返回 False。
    """
    raise NotImplementedError("TODO 3: counts_conserved")


def skip_is_not_pass(status: str) -> bool:
    """TODO 4：判断状态是否可视为“通过”。

    规则：只有 status == "ok" 视为通过；"ok_with_skip"、"skip"、"fail" 均不通过。
    输出：bool。约定：空字符串返回 False。
    """
    raise NotImplementedError("TODO 4: skip_is_not_pass")
