"""第 27 章 selfcheck 契约测试：合计、并列、风险维度、免责声明。"""

from __future__ import annotations

import pytest

from selfcheck import parse_vote, render, risk_dimensions, tally


def test_selfcheck_contract() -> None:
    assert parse_vote(" C:5 ") == ("C", 5)
    with pytest.raises(ValueError):
        parse_vote("D:5")
    with pytest.raises(ValueError):
        parse_vote("A:6")
    with pytest.raises(ValueError):
        parse_vote("A-5")

    votes = {
        "interest": ("A", 5),
        "strength": ("B", 4),
        "tolerance": ("C", 2),
    }
    assert tally(votes) == {"A": 5, "B": 4, "C": 2}
    assert risk_dimensions(votes) == [("tolerance", 2, "C")]

    text = render(votes, demo=True)
    assert "构造示例" in text
    assert "方向合计：A 5 / B 4 / C 2" in text
    assert "风险维度" in text

    tie = render(
        {
            "interest": ("A", 5),
            "strength": ("B", 5),
            "tolerance": ("C", 1),
        }
    )
    assert "并列" in tie
    assert "两本各试读第 1 章" in tie

    three = render(
        {
            "interest": ("A", 5),
            "strength": ("B", 5),
            "tolerance": ("C", 5),
        }
    )
    assert "三方向同分" in three
    assert "三本各试读第 1 章" in three
