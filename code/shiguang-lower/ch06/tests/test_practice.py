"""练习 TODO 的测试；默认跳过。做完一个 TODO，删掉对应 skip。"""

from __future__ import annotations

import practice
import pytest
import torch


@pytest.mark.skip(reason="TODO 1：形状账本")
def test_shape_ledger() -> None:
    assert practice.shape_ledger() == {
        "conv1": (1, 8, 32, 32),
        "pool1": (1, 8, 16, 16),
        "conv2": (1, 16, 16, 16),
        "pool2": (1, 16, 8, 8),
        "conv3": (1, 32, 8, 8),
        "gap": (1, 32, 1, 1),
        "head": (1, 3),
    }


@pytest.mark.skip(reason="TODO 2：参数对照")
def test_parameter_counts() -> None:
    assert practice.parameter_counts() == (196_867, 6_243)


@pytest.mark.skip(reason="TODO 3：手写卷积对照")
def test_manual_conv_pair() -> None:
    actual, expected = practice.manual_conv_pair()
    assert torch.allclose(actual, expected, atol=1e-6)


@pytest.mark.skip(reason="TODO 4：增强配置清单")
def test_augmentation_plan() -> None:
    plan = practice.augmentation_plan()
    assert [name for name, _ in plan] == ["none", "basic", "strong"]
    assert all(isinstance(note, str) and note for _, note in plan)


@pytest.mark.skip(reason="TODO 5：标签形状修复")
def test_fix_labels() -> None:
    labels = torch.tensor([[0.0], [2.0], [1.0]])
    fixed = practice.fix_labels(labels)
    assert fixed.dtype == torch.long
    assert tuple(fixed.shape) == (3,)
    assert fixed.tolist() == [0, 2, 1]


@pytest.mark.skip(reason="TODO 6：任务地图")
def test_task_map() -> None:
    mapping = practice.task_map()
    assert set(mapping) == {"classification", "detection", "segmentation", "generation"}
    assert "accuracy" in mapping["classification"].lower()
    assert "map" in mapping["detection"].lower()
    assert "iou" in mapping["segmentation"].lower()
    assert "fid" in mapping["generation"].lower()


@pytest.mark.skip(reason="TODO 7（L3，可选）：im2col 版本")
def test_manual_conv_im2col_pair() -> None:
    actual, expected = practice.manual_conv_im2col_pair()
    assert torch.allclose(actual, expected, atol=1e-6)


@pytest.mark.skip(reason="TODO 8（L3，可选）：max pooling 反向")
def test_manual_pool_backward() -> None:
    assert practice.manual_pool_backward() is True
