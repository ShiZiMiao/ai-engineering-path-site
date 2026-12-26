"""构造桩 judge（stub judge）：确定性打分替身，不是真实 LLM。

只用于验证一致性、配对统计与偏差（位置/长度）演示；不产出任何模型能力结论，不调用任何 API。
固定 rubric：格式（非空、不含 TODO、长度≥20 字符）2 分；要点行数（`- ` 或 `1. ` 开头）每条 1 分、上限 3 条；
长度适中（20–120 字符）1 分。满分 6 分。fixtures/ 下文本是**测试夹具，不是数据集**。
"""

from __future__ import annotations

import re
from typing import Any, Sequence

from agreement import cohen_kappa

STUB_RUBRIC = {
    "format": "非空、不含占位符 TODO、长度≥20 字符，得 2 分，否则 0 分",
    "points": "以 `- ` 或 `序号. ` 开头的行，每条 1 分，上限 3 分",
    "length": "长度在 20–120 字符之间得 1 分，否则 0 分",
    "max_score": 6.0,
}
_POINT_LINE_RE = re.compile(r"^\s*(?:-\s|\d+\.\s)")


def stub_score(text: str) -> float:
    """对单条文本按固定 rubric 确定性打分；不是模型能力评估。"""
    content = text or ""
    stripped = content.strip()
    format_points = 2.0 if stripped and "TODO" not in stripped and len(stripped) >= 20 else 0.0
    point_lines = sum(1 for line in stripped.splitlines() if _POINT_LINE_RE.match(line))
    points = float(min(point_lines, 3))
    length_points = 1.0 if 20 <= len(stripped) <= 120 else 0.0
    return format_points + points + length_points


def judge_pair(
    v1_text: str,
    v2_text: str,
    order: str = "ab",
    position_bias: bool = False,
    length_bias: bool = False,
) -> str:
    """成对判定返回 v1/v2/tie；order='ab' 时 v1 在前，'ba' 时 v2 在前。

    position_bias=True 时直接选先出现者；length_bias=True 时直接选更长者（都是构造桩的确定性偏差模式，
    用于演示顺序翻转与长度偏差，不代表真实 LLM judge 的统计行为）。
    """
    if order not in {"ab", "ba"}:
        raise ValueError("order 只能是 'ab' 或 'ba'")
    first, second = ("v1", "v2") if order == "ab" else ("v2", "v1")
    texts = {"v1": v1_text, "v2": v2_text}
    if position_bias:
        return first
    if length_bias:
        len_first = len((texts[first] or "").strip())
        len_second = len((texts[second] or "").strip())
        if len_first == len_second:
            return "tie"
        return first if len_first > len_second else second
    score_first = stub_score(texts[first])
    score_second = stub_score(texts[second])
    if score_first == score_second:
        return "tie"
    return first if score_first > score_second else second


def judge_agreement(rows: Sequence[dict[str, str]], contract: dict[str, Any]) -> dict[str, Any]:
    """在成对夹具上跑 stub judge（ab/ba 两次顺序）并与人工首选比较一致率与 kappa。"""
    choice_col = contract.get("human_choice_col")
    preference_cols = contract.get("preference_cols")
    if not isinstance(choice_col, str) or not isinstance(preference_cols, list) or len(preference_cols) != 2:
        raise ValueError("契约缺少 human_choice_col 或 preference_cols")
    col_v1, col_v2 = preference_cols[0], preference_cols[1]
    human: list[str] = []
    judge_ab: list[str] = []
    judge_ba: list[str] = []
    for row in rows:
        human.append((row.get(choice_col) or "").strip())
        v1_text = row.get(col_v1, "")
        v2_text = row.get(col_v2, "")
        judge_ab.append(judge_pair(v1_text, v2_text, order="ab"))
        judge_ba.append(judge_pair(v1_text, v2_text, order="ba"))
    flips = sum(1 for a, b in zip(judge_ab, judge_ba) if a != b)
    return {
        "n": len(rows),
        "stub_ab_vs_human": cohen_kappa(judge_ab, human),
        "stub_ba_vs_human": cohen_kappa(judge_ba, human),
        "order_flip_count": flips,
        "order_flip_rate": flips / len(rows) if rows else 0.0,
        "note": "stub judge 是确定性测试替身，不是真实 LLM，不产出模型能力结论",
    }


__all__ = ["STUB_RUBRIC", "judge_agreement", "judge_pair", "stub_score"]
