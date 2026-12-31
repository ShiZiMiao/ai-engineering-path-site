from pathlib import Path

from cards import check_cards


def test_cards_have_required_sections():
    problems = check_cards(Path(__file__).resolve().parents[1])
    assert problems == []
