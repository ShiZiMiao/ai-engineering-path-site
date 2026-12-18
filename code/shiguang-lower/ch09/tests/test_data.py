from __future__ import annotations

from data import COUNT_SENTENCES, make_corpus, make_tickets, make_titles


def test_title_count_and_fixed_opening() -> None:
    titles = make_titles()
    assert len(titles) == 400
    assert titles[0] == "K87 87 键机械键盘 九成新 青轴 箱说全 RGB 背光"
    assert all(title.strip() for title in titles)


def test_titles_are_deterministic() -> None:
    assert make_titles() == make_titles()


def test_model_pool_has_no_removed_ids() -> None:
    joined = " ".join(make_titles())
    assert "K87" in joined
    assert "M350" not in joined
    assert "SP-01" not in joined


def test_ticket_count_and_prefix() -> None:
    tickets = make_tickets()
    assert len(tickets) == 240
    assert all(ticket.startswith("订单 SP") for ticket in tickets)
    assert make_tickets() == tickets


def test_corpus_size_and_sentences() -> None:
    assert len(make_corpus()) == 640
    assert len(COUNT_SENTENCES) == 4
    assert COUNT_SENTENCES[0].startswith("K87")
