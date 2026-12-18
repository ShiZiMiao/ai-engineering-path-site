"""第 27 章三分制自评：算分器，不是决策器。

三个维度（兴趣/优势/耐受度）各输入一次“方向:分数”，方向只收 A/B/C，
分数只收 1–5（像的程度）。脚本输出三方向合计、并列提示与 ≤2 分的风险维度，
不输出“你应该选 X”。
"""

from __future__ import annotations

import argparse
from typing import Mapping, Sequence

DIRECTIONS = ("A", "B", "C")
DIMENSIONS = ("interest", "strength", "tolerance")
LABELS = {"interest": "兴趣", "strength": "优势", "tolerance": "耐受度"}
DEMO = {
    "interest": ("A", 5),
    "strength": ("B", 4),
    "tolerance": ("C", 2),
}
DISCLAIMER = "提示：分数只用于排序，不是能力分；请写理由，并试读 A1/B1/C（C 先 C0→C1）。"


def parse_vote(text: str) -> tuple[str, int]:
    """把 ``A:5`` 解析成 ``("A", 5)``；错误信息给可操作提示。"""
    raw = text.strip()
    if ":" not in raw:
        raise ValueError(f"格式应为 方向:分数（如 A:5），收到：{text!r}")
    direction, score_text = raw.split(":", 1)
    direction = direction.strip().upper()
    if direction not in DIRECTIONS:
        raise ValueError(f"方向只收 A/B/C，收到：{direction!r}")
    try:
        score = int(score_text.strip())
    except ValueError as exc:
        raise ValueError(f"分数必须是整数 1–5，收到：{score_text!r}") from exc
    if not 1 <= score <= 5:
        raise ValueError(f"分数必须在 1–5，收到：{score}")
    return direction, score


def tally(votes: Mapping[str, tuple[str, int]]) -> dict[str, int]:
    """按方向累加三项分数。"""
    totals = {direction: 0 for direction in DIRECTIONS}
    for direction, score in votes.values():
        totals[direction] += score
    return totals


def risk_dimensions(votes: Mapping[str, tuple[str, int]]) -> list[tuple[str, int, str]]:
    """返回像的程度 ≤2 的维度：(维度, 分数, 所选方向)。"""
    return [
        (dimension, score, direction)
        for dimension, (direction, score) in votes.items()
        if score <= 2
    ]


def _rank(totals: Mapping[str, int]) -> str:
    ordered = sorted(DIRECTIONS, key=lambda direction: (-totals[direction], direction))
    top = totals[ordered[0]]
    tied = [direction for direction in ordered if totals[direction] == top]
    if len(tied) == 1:
        backup = ordered[1]
        return f"第一选择：{tied[0]}（{top}）；备选：{backup}（{totals[backup]}）"
    if len(tied) == 2:
        return f"并列：{tied[0]} 与 {tied[1]} 同分（{top}）；两本各试读第 1 章，不强行分第一/备选。"
    return f"三方向同分（{top}）：三本各试读第 1 章；时间不够再自己选两本，并写明理由。"


def render(votes: Mapping[str, tuple[str, int]], *, demo: bool = False) -> str:
    title = "三分制自评（构造示例，不是建议）" if demo else "三分制自评（不是建议）"
    lines = [title, "", "维度：方向（像的程度）"]
    for dimension in DIMENSIONS:
        direction, score = votes[dimension]
        lines.append(f"{LABELS[dimension]}：{direction}（{score}）")

    totals = tally(votes)
    lines += [
        "",
        f"方向合计：A {totals['A']} / B {totals['B']} / C {totals['C']}",
        _rank(totals),
    ]

    risks = risk_dimensions(votes)
    if risks:
        detail = "；".join(
            f"{LABELS[dimension]}（{score} 分，所选方向 {direction}）"
            for dimension, score, direction in risks
        )
        lines.append(f"风险维度：{detail}")
    else:
        lines.append("风险维度：无（三个维度都 ≥3 分）")
    lines.append(DISCLAIMER)
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="第 27 章三分制自评算分器；不是决策器。",
    )
    parser.add_argument("--interest", metavar="DIR:SCORE", help="兴趣：A/B/C:1-5")
    parser.add_argument("--strength", metavar="DIR:SCORE", help="优势：A/B/C:1-5")
    parser.add_argument("--tolerance", metavar="DIR:SCORE", help="耐受度：A/B/C:1-5")
    parser.add_argument("--demo", action="store_true", help="用固定构造示例")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.demo:
        votes = dict(DEMO)
        demo = True
    else:
        missing = [name for name in DIMENSIONS if getattr(args, name) is None]
        if missing:
            parser.error("需要 --interest/--strength/--tolerance，或 --demo")
        try:
            votes = {name: parse_vote(getattr(args, name)) for name in DIMENSIONS}
        except ValueError as exc:
            parser.error(str(exc))
        demo = False
    print(render(votes, demo=demo))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
