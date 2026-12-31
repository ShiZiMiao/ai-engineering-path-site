"""模型形状/参数量测试：MLP 与 SmallCNN 的对照。"""

from __future__ import annotations

import torch
from model import FlattenMLP, SmallCNN, build_model, count_parameters, shape_report


def test_flatten_mlp_output_and_params() -> None:
    model = FlattenMLP()
    output = model(torch.zeros(2, 3, 32, 32))
    assert output.shape == (2, 3)
    assert count_parameters(model) == 196_867


def test_small_cnn_output_and_params() -> None:
    model = SmallCNN()
    output = model(torch.zeros(2, 3, 32, 32))
    assert output.shape == (2, 3)
    assert count_parameters(model) == 6_243


def test_shape_report_key_layers() -> None:
    model = SmallCNN()
    rows = shape_report(model, torch.zeros(2, 3, 32, 32))
    shapes = {name: shape for name, shape, _ in rows}
    assert shapes["features.0"] == (2, 8, 32, 32)
    assert shapes["features.3"] == (2, 8, 16, 16)
    assert shapes["features.4"] == (2, 16, 16, 16)
    assert shapes["features.7"] == (2, 16, 8, 8)
    assert shapes["features.8"] == (2, 32, 8, 8)
    assert shapes["features.11"] == (2, 32, 1, 1)
    assert shapes["head"] == (2, 3)


def test_build_model_unknown() -> None:
    try:
        build_model("bad")
    except ValueError:
        return
    raise AssertionError("未知模型应抛出 ValueError")
