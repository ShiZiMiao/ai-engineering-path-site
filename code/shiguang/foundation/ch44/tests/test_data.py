from __future__ import annotations

import statistics

import torch

from data import CharVocab, make_tickets, pad_batch, permute_valid_tokens, split_tickets


def test_split_sizes_and_vocab() -> None:
    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    lengths = [len(ticket.text) for ticket in tickets]

    assert len(tickets) == 720
    assert (len(split.train), len(split.val), len(split.test)) == (432, 144, 144)
    assert len(vocab) == 109
    assert min(lengths) == 28
    assert statistics.median(lengths) == 35.0
    assert max(lengths) == 43


def test_pad_batch() -> None:
    ids, lengths, mask = pad_batch([[3, 4], [5, 6, 7, 8]], pad_id=0)
    assert tuple(ids.shape) == (2, 4)
    assert lengths.tolist() == [2, 4]
    assert mask.tolist() == [[True, True, False, False], [True, True, True, True]]
    assert ids.tolist() == [[3, 4, 0, 0], [5, 6, 7, 8]]


def test_permute_valid_tokens_keeps_padding() -> None:
    ids = torch.tensor([[1, 2, 3, 0], [4, 5, 0, 0]])
    lengths = torch.tensor([3, 2])
    generator = torch.Generator().manual_seed(1)
    out = permute_valid_tokens(ids, lengths, generator)

    assert sorted(out[0, :3].tolist()) == [1, 2, 3]
    assert sorted(out[1, :2].tolist()) == [4, 5]
    assert out[0, 3].item() == 0
    assert out[1, 2].item() == 0
    assert out[1, 3].item() == 0
