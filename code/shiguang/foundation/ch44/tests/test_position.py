from __future__ import annotations

import torch

from data import CharVocab, make_ticket_loader, make_tickets, permute_valid_tokens, split_tickets
from model import TransformerClassifier


def _batch():
    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    loader = make_ticket_loader(split.val, vocab, batch_size=8)
    return next(iter(loader)), len(vocab)


def test_permutation_invariance_without_pe() -> None:
    (ids, lengths, _mask, _labels), vocab_size = _batch()
    torch.manual_seed(0)
    model = TransformerClassifier(
        vocab_size,
        d_model=32,
        n_heads=4,
        n_layers=1,
        d_ff=64,
        dropout=0.0,
    )
    model.eval()
    permuted = permute_valid_tokens(ids, lengths, torch.Generator().manual_seed(123))

    with torch.no_grad():
        no_pos = model(ids, lengths, use_pos=False)
        no_pos_perm = model(permuted, lengths, use_pos=False)
        with_pos = model(ids, lengths, use_pos=True)
        with_pos_perm = model(permuted, lengths, use_pos=True)

    diff_no = float((no_pos - no_pos_perm).abs().max().item())
    diff_with = float((with_pos - with_pos_perm).abs().max().item())

    assert diff_no < 1e-4
    assert diff_with > max(1e-6, diff_no * 10)
