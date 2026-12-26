"""第 6 章练习 TODO：形状账本、参数对照、手写卷积、增强配置、标签修复、任务地图。

`tests/test_practice.py` 默认跳过这些测试；做完一个 TODO，删掉对应
skip，再跑 `pytest`。L3 的 TODO 7–8 不计入统一验收。
"""

from __future__ import annotations


def shape_ledger() -> dict[str, tuple[int, ...]]:
    """TODO 1：返回 SmallCNN 各关键层的输出形状（batch=1）。

    键：conv1、pool1、conv2、pool2、conv3、gap、head。
    """
    raise NotImplementedError("TODO 1：用 shape_report 填形状账本")


def parameter_counts() -> tuple[int, int]:
    """TODO 2：返回 (FlattenMLP 参数量, SmallCNN 参数量)。"""
    raise NotImplementedError("TODO 2：用 count_parameters 对照两种模型")


def manual_conv_pair():
    """TODO 3：返回 (手写卷积结果, F.conv2d 结果)，输入为 5×5 + 3×3 核。"""
    raise NotImplementedError("TODO 3：构造 5×5 输入与 3×3 核，返回两组结果")


def augmentation_plan() -> list[tuple[str, str]]:
    """TODO 4：返回 none/basic/strong 的配置清单 [(名称, 变换说明), ...]。"""
    raise NotImplementedError("TODO 4：按 augment.py 写三档配置清单")


def fix_labels(labels):
    """TODO 5：把 (N,1) 的 float 标签修成 (N,) 的 long 标签。"""
    raise NotImplementedError("TODO 5：修复标签形状与 dtype")


def task_map() -> dict[str, str]:
    """TODO 6：返回分类/检测/分割/生成对应的“输出+指标”一句话。"""
    raise NotImplementedError("TODO 6：按正文表 6.4 填写")


def manual_conv_im2col_pair():
    """TODO 7（L3）：返回 (im2col 卷积结果, F.conv2d 结果)。"""
    raise NotImplementedError("TODO 7（L3，可选）：补 im2col 版本")


def manual_pool_backward() -> bool:
    """TODO 8（L3）：max pooling 前向/反向与 PyTorch 对照。"""
    raise NotImplementedError("TODO 8（L3，可选）")
