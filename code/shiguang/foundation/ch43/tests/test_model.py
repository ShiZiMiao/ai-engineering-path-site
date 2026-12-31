from __future__ import annotations

import torch
from torch import nn

from model import (
    LSTMClassifier,
    ManualRNNClassifier,
    RNNTagger,
    count_parameters,
    manual_rnn_cell,
    masked_mean,
)


def test_manual_cell_matches_rnncell() -> None:
    torch.manual_seed(0)
    cell = nn.RNNCell(4, 5)
    x = torch.randn(3, 4)
    h = torch.randn(3, 5)
    expected = cell(x, h)
    actual = manual_rnn_cell(x, h, cell.weight_ih.T, cell.weight_hh.T, cell.bias_ih + cell.bias_hh)
    assert torch.allclose(expected, actual, atol=1e-6)


def test_classifier_shapes() -> None:
    ids = torch.tensor([[1, 2, 3, 0], [4, 5, 6, 7]])
    lengths = torch.tensor([3, 4])
    model = ManualRNNClassifier(vocab_size=10, embed_dim=8, hidden=6)
    logits = model(ids, lengths)
    assert logits.shape == (2, 3)


def test_tagger_shapes() -> None:
    ids = torch.tensor([[1, 2, 3, 0], [4, 5, 6, 7]])
    lengths = torch.tensor([3, 4])
    model = RNNTagger(vocab_size=10, num_tags=7, embed_dim=8, hidden=6)
    logits = model(ids, lengths)
    assert logits.shape == (2, 4, 7)


def test_masked_mean() -> None:
    h_all = torch.tensor([[[1.0, 1.0], [3.0, 3.0], [100.0, 100.0]]])
    mask = torch.tensor([[True, True, False]])
    pooled = masked_mean(h_all, mask)
    assert torch.allclose(pooled, torch.tensor([[2.0, 2.0]]))


def test_lstm_has_more_parameters() -> None:
    rnn = ManualRNNClassifier(vocab_size=50, embed_dim=16, hidden=12)
    lstm = LSTMClassifier(vocab_size=50, embed_dim=16, hidden=12)
    assert count_parameters(rnn) < count_parameters(lstm)


def test_embedding_padding_row_is_zero() -> None:
    model = ManualRNNClassifier(vocab_size=10, embed_dim=4, hidden=3)
    assert torch.allclose(model.encoder.embed.weight[0], torch.zeros(4))
