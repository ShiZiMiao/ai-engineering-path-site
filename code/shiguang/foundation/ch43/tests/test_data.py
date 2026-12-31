from __future__ import annotations

from data import (
    ENTITY_TYPES,
    INTENTS,
    CharVocab,
    make_summary_docs,
    make_tickets,
    split_tickets,
    tags_for_ticket,
)


def test_split_sizes() -> None:
    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    assert len(tickets) == 720
    assert (len(split.train), len(split.val), len(split.test)) == (432, 144, 144)
    for part, expected in ((split.train, 144), (split.val, 48), (split.test, 48)):
        counts = {intent: sum(t.intent == intent for t in part) for intent in INTENTS}
        assert set(counts.values()) == {expected}


def test_spans_match_text() -> None:
    for ticket in make_tickets(seed=707)[:30]:
        for start, end, entity in ticket.spans:
            assert entity in ENTITY_TYPES
            assert 0 <= start < end <= len(ticket.text)
            assert ticket.text[start:end]


def test_vocab_pad_unk() -> None:
    vocab = CharVocab.build(["键盘", "退款"])
    assert vocab.stoi["<pad>"] == 0
    assert vocab.stoi["<unk>"] == 1
    assert vocab.encode("龘") == [1]
    assert len(vocab) == 6  # <pad>、<unk>、键、盘、退、款


def test_pad_batch() -> None:
    from data import pad_batch

    ids, lengths, mask = pad_batch([[1, 2], [3]])
    assert ids.shape == (2, 2)
    assert lengths.tolist() == [2, 1]
    assert mask.tolist() == [[True, True], [True, False]]
    assert ids[1].tolist() == [3, 0]


def test_tags_for_ticket() -> None:
    ticket = make_tickets(seed=707)[0]
    tags = tags_for_ticket(ticket)
    assert len(tags) == len(ticket.text)
    assert sum(tag.startswith("B-") for tag in tags) == len(ticket.spans)
    for start, end, entity in ticket.spans:
        assert tags[start] == f"B-{entity}"
        for index in range(start + 1, end):
            assert tags[index] == f"I-{entity}"


def test_summary_docs() -> None:
    docs = make_summary_docs(n=240, seed=707)
    assert len(docs) == 240
    for doc in docs:
        assert doc.reference in doc.sentences
        assert doc.sentences[0] != doc.reference
        assert 4 <= len(doc.sentences) <= 5
