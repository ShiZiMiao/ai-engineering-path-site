from __future__ import annotations

import math

import pytest
import torch

from lm import (
    TinyLM,
    TinyLMConfig,
    causal_mask,
    count_parameters,
    lm_loss,
    perplexity,
    sample_batch,
    train_lm,
)


def _model() -> TinyLM:
    return TinyLM(
        TinyLMConfig(
            vocab_size=32,
            d_model=16,
            n_heads=4,
            n_layers=1,
            d_ff=32,
            max_len=16,
            dropout=0.0,
        )
    )


def test_causal_mask_blocks_future() -> None:
    mask = causal_mask(4)
    assert mask.shape == (4, 4)
    assert not bool(mask[0, 0])
    assert bool(mask[0, 1])
    assert not bool(mask[3, 0])


def test_model_ignores_future_tokens() -> None:
    model = _model().eval()
    ids = torch.randint(0, 32, (1, 8), generator=torch.Generator().manual_seed(3))
    changed = ids.clone()
    changed[:, 4:] = torch.randint(0, 32, (1, 4), generator=torch.Generator().manual_seed(4))
    with torch.no_grad():
        left = model(ids)[:, :4]
        right = model(changed)[:, :4]
    assert torch.allclose(left, right, atol=1e-6)


def test_forward_shape_and_parameter_count() -> None:
    model = _model()
    logits = model(torch.randint(0, 32, (2, 8)))
    assert tuple(logits.shape) == (2, 8, 32)
    assert count_parameters(model) > 0


def test_loss_and_perplexity() -> None:
    logits = torch.tensor([[[0.0, 100.0]]])
    targets = torch.tensor([[1]])
    loss = lm_loss(logits, targets)
    assert float(loss) < 1e-4
    assert abs(perplexity(0.0) - 1.0) < 1e-9
    assert abs(perplexity(math.log(2.0)) - 2.0) < 1e-9


def test_sample_batch_is_shifted_by_one() -> None:
    inputs, targets = sample_batch(
        list(range(100)), batch_size=4, seq_len=8, generator=torch.Generator().manual_seed(1)
    )
    assert tuple(inputs.shape) == (4, 8)
    assert tuple(targets.shape) == (4, 8)
    assert torch.equal(inputs[:, 1:], targets[:, :-1])


def test_sample_batch_exact_one_window_and_too_short() -> None:
    inputs, targets = sample_batch(
        list(range(9)), batch_size=3, seq_len=8, generator=torch.Generator().manual_seed(2)
    )
    assert inputs[0].tolist() == list(range(8))
    assert targets[0].tolist() == list(range(1, 9))
    with pytest.raises(ValueError):
        sample_batch([0] * 8, batch_size=1, seq_len=8, generator=torch.Generator().manual_seed(3))


def test_train_lm_smoke() -> None:
    model = _model()
    train_ids = list(range(2, 30)) * 20
    val_ids = list(range(2, 30)) * 5
    history = train_lm(
        model,
        train_ids,
        val_ids,
        steps=2,
        batch_size=4,
        seq_len=8,
        eval_every=1,
        log=None,
    )
    assert len(history) == 2
    assert math.isfinite(history[-1]["val_loss"])
