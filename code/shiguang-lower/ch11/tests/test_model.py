import torch

from model import GPT, GPTConfig, causal_mask, count_parameters, lm_loss, parameter_breakdown


def test_causal_mask_is_lower_triangular():
    mask = causal_mask(4)
    assert mask.shape == (4, 4)
    assert mask[0, 0] and mask[3, 0] and mask[3, 3]
    assert not mask[0, 1] and not mask[1, 3]


def test_forward_shapes_and_loss():
    config = GPTConfig(
        vocab_size=128, d_model=64, n_heads=4, n_layers=2, d_ff=256, max_len=32, dropout=0.0
    )
    model = GPT(config)
    ids = torch.randint(1, 128, (2, 16))
    targets = torch.randint(1, 128, (2, 16))
    logits = model(ids)
    assert logits.shape == (2, 16, 128)
    loss = lm_loss(logits, targets, ignore_index=0)
    assert torch.isfinite(loss)


def test_full_config_parameter_budget():
    config = GPTConfig(vocab_size=4096)
    total = parameter_breakdown(config)["total"]
    assert total == 10_427_648
    model = GPT(config)
    assert count_parameters(model) == total
