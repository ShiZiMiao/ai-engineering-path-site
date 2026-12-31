import torch
from torch import nn

from lora import LoRALinear, count_trainable_parameters, inject_lora, merge_lora


def test_lora_starts_as_identity():
    torch.manual_seed(0)
    base = nn.Linear(8, 6, bias=False)
    layer = LoRALinear(base, r=2, alpha=4)
    x = torch.randn(3, 8)
    assert torch.allclose(layer(x), base(x), atol=1e-6)


def test_trainable_parameter_count():
    base = nn.Linear(8, 6, bias=False)
    layer = LoRALinear(base, r=2, alpha=4)
    assert sum(p.numel() for p in layer.parameters() if p.requires_grad) == 2 * (8 + 6)
    assert all(not p.requires_grad for p in layer.base.parameters())


def test_merge_matches_unmerged_output():
    torch.manual_seed(1)
    base = nn.Linear(8, 6, bias=False)
    layer = LoRALinear(base, r=2, alpha=4)
    with torch.no_grad():
        layer.lora_B.normal_()
    x = torch.randn(3, 8)
    before = layer(x)
    layer.merge()
    after = layer(x)
    assert torch.allclose(before, after, atol=1e-6)


class TinyModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.q_proj = nn.Linear(4, 4)
        self.v_proj = nn.Linear(4, 4)
        self.other = nn.Linear(4, 4)

    def forward(self, x):
        return self.v_proj(self.q_proj(x)) + self.other(x)


def test_inject_lora_replaces_targets_and_freezes_base():
    torch.manual_seed(2)
    model = TinyModel()
    total_before = count_trainable_parameters(model)[0]
    assert total_before == sum(p.numel() for p in model.parameters())
    inject_lora(model, target_modules=("q_proj", "v_proj"), r=2, alpha=4)
    assert isinstance(model.q_proj, LoRALinear)
    assert isinstance(model.v_proj, LoRALinear)
    assert isinstance(model.other, nn.Linear)
    assert all(not p.requires_grad for p in model.q_proj.base.parameters())
    trainable, total = count_trainable_parameters(model)
    assert 0 < trainable < total
    merge_lora(model)
    assert model.q_proj.merged and model.v_proj.merged
