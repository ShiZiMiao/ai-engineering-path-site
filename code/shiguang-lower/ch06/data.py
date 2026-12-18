"""第 6 章数据：运行时生成的合成三分类商品图。

三类的形状分别是键盘、耳机、锅具；颜色、背景、位置、尺度、亮度随机，
标签只由形状决定。这样做的目的不是模拟真实商品图，而是让卷积/池化/
数据增强的机制在 CPU 上可读、可复现。

数据不写入 docs/case-shiguang.md，不建数据卡；真实商品图与 P3 数据集
在第 20 章。
"""

from __future__ import annotations

import numpy as np
import torch
from augment import apply_augment
from torch import Tensor
from torch.utils.data import DataLoader, Dataset

CLASS_NAMES = ("keyboard", "headphones", "cookware")
CLASS_LABELS = {name: index for index, name in enumerate(CLASS_NAMES)}

BACKGROUNDS = np.array(
    [
        [0.93, 0.93, 0.90],
        [0.90, 0.94, 0.98],
        [0.96, 0.92, 0.88],
        [0.92, 0.96, 0.92],
    ],
    dtype=np.float32,
)

BODY_PALETTE = np.array(
    [
        [0.22, 0.24, 0.28],
        [0.58, 0.60, 0.62],
        [0.30, 0.20, 0.22],
        [0.18, 0.20, 0.24],
        [0.62, 0.64, 0.66],
    ],
    dtype=np.float32,
)

KEY_COLORS = np.array(
    [[0.88, 0.88, 0.84], [0.82, 0.86, 0.92], [0.94, 0.90, 0.82]],
    dtype=np.float32,
)

OCCLUSION_PROB = 0.45
CLUTTER_PROB = 0.65
ROTATE_PROB = 0.45


def _fill_rect(
    canvas: np.ndarray,
    x0: int,
    y0: int,
    x1: int,
    y1: int,
    color: np.ndarray,
) -> None:
    """把矩形裁到画布内再填色；坐标是左闭右开。"""
    height, width = canvas.shape[:2]
    x0 = max(0, min(width, int(x0)))
    x1 = max(0, min(width, int(x1)))
    y0 = max(0, min(height, int(y0)))
    y1 = max(0, min(height, int(y1)))
    if x0 < x1 and y0 < y1:
        canvas[y0:y1, x0:x1] = color


def _fill_ellipse(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    color: np.ndarray,
) -> None:
    """用网格掩码画椭圆；只用于 32×32 的示意图形。"""
    height, width = canvas.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width]
    mask = ((xx - cx) / max(rx, 1e-6)) ** 2 + ((yy - cy) / max(ry, 1e-6)) ** 2 <= 1.0
    canvas[mask] = color


def _draw_keyboard(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    scale: float,
    body: np.ndarray,
    key: np.ndarray,
) -> None:
    """机身 + 3×6 浅色按键；按键网格是键盘的可识别特征。"""
    body_w = 22.0 * scale
    body_h = 12.0 * scale
    x0 = int(cx - body_w / 2)
    y0 = int(cy - body_h / 2)
    x1 = int(cx + body_w / 2)
    y1 = int(cy + body_h / 2)
    _fill_rect(canvas, x0, y0, x1, y1, body)

    key_w = 2.0 * scale
    key_h = 2.0 * scale
    gap_x = 0.8 * scale
    gap_y = 0.8 * scale
    grid_w = 6 * key_w + 5 * gap_x
    grid_h = 3 * key_h + 2 * gap_y
    start_x = cx - grid_w / 2
    start_y = cy - grid_h / 2
    for row in range(3):
        for col in range(6):
            kx0 = int(start_x + col * (key_w + gap_x))
            ky0 = int(start_y + row * (key_h + gap_y))
            _fill_rect(canvas, kx0, ky0, kx0 + key_w, ky0 + key_h, key)


def _draw_headphones(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    scale: float,
    body: np.ndarray,
    cushion: np.ndarray,
) -> None:
    """头梁用半个圆环，耳罩用两个椭圆；左右对称。"""
    height, width = canvas.shape[:2]
    yy, xx = np.mgrid[0:height, 0:width]
    radius = 9.0 * scale
    thickness = 1.8 * scale
    distance = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    ring = (np.abs(distance - radius) <= thickness) & (yy <= cy + 0.5 * scale)
    canvas[ring] = body

    for offset in (-7.0 * scale, 7.0 * scale):
        _fill_ellipse(canvas, cx + offset, cy + 3.0 * scale, 3.0 * scale, 5.0 * scale, body)
        _fill_ellipse(canvas, cx + offset, cy + 3.0 * scale, 1.6 * scale, 3.0 * scale, cushion)


def _draw_cookware(
    canvas: np.ndarray,
    cx: float,
    cy: float,
    scale: float,
    body: np.ndarray,
    lid: np.ndarray,
) -> None:
    """锅身 + 锅盖 + 右侧手柄；锅盖椭圆让它和键盘/耳机区分开。"""
    pot_w = 16.0 * scale
    pot_h = 12.0 * scale
    x0 = int(cx - pot_w / 2)
    y0 = int(cy - pot_h / 2 + 2.0 * scale)
    x1 = int(cx + pot_w / 2)
    y1 = int(cy + pot_h / 2 + 2.0 * scale)
    _fill_rect(canvas, x0, y0, x1, y1, body)
    _fill_ellipse(canvas, cx, y0, pot_w / 2, 2.0 * scale, lid)
    _fill_ellipse(canvas, cx, y0 - 1.0 * scale, 2.0 * scale, 1.2 * scale, lid)
    _fill_rect(
        canvas,
        x1,
        int(cy - 1.0 * scale),
        x1 + int(5.0 * scale),
        int(cy + 2.0 * scale),
        body * 0.75,
    )


def _add_clutter(canvas: np.ndarray, rng: np.random.Generator, background: np.ndarray) -> None:
    """在物体之前画 1–2 条背景短线，防止模型只靠干净背景走捷径。"""
    if rng.random() >= CLUTTER_PROB:
        return
    height, width = canvas.shape[:2]
    for _ in range(int(rng.integers(1, 3))):
        x0 = int(rng.integers(0, width))
        y0 = int(rng.integers(0, height))
        length = int(rng.integers(3, 11))
        thickness = int(rng.integers(1, 3))
        color = np.clip(background + rng.normal(0.0, 0.08, 3), 0.0, 1.0)
        if rng.random() < 0.5:
            _fill_rect(canvas, x0, y0, x0 + length, y0 + thickness, color)
        else:
            _fill_rect(canvas, x0, y0, x0 + thickness, y0 + length, color)


def _add_occlusion(canvas: np.ndarray, rng: np.random.Generator, background: np.ndarray) -> None:
    """随机盖住一小块，模拟遮挡；标签仍由剩余形状决定。"""
    if rng.random() >= OCCLUSION_PROB:
        return
    height, width = canvas.shape[:2]
    occ_w = int(rng.integers(6, 12))
    occ_h = int(rng.integers(6, 12))
    x0 = int(rng.integers(0, width - occ_w))
    y0 = int(rng.integers(0, height - occ_h))
    color = np.clip(background + rng.normal(0.0, 0.02, 3), 0.0, 1.0)
    _fill_rect(canvas, x0, y0, x0 + occ_w, y0 + occ_h, color)


def make_image(label: int, rng: np.random.Generator, size: int = 32) -> np.ndarray:
    """生成一张 (H,W,3) float32 图像，值域 [0,1]。

    颜色从全局调色板随机，与类别无关；另有随机背景短线、遮挡和
    90° 旋转，降低“靠颜色/干净背景走捷径”的机会。
    """
    if label not in range(len(CLASS_NAMES)):
        raise ValueError(f"未知类别: {label}")
    if size < 24:
        raise ValueError("size 至少 24，否则形状特征会丢")

    background = BACKGROUNDS[rng.integers(0, len(BACKGROUNDS))].copy()
    canvas = np.ones((size, size, 3), dtype=np.float32) * background
    canvas += rng.normal(0.0, 0.03, size=canvas.shape).astype(np.float32)
    _add_clutter(canvas, rng, background)

    body = BODY_PALETTE[rng.integers(0, len(BODY_PALETTE))].copy()
    body = np.clip(body + rng.normal(0.0, 0.04, 3), 0.0, 1.0).astype(np.float32)
    key_or_lid = np.clip(
        KEY_COLORS[rng.integers(0, len(KEY_COLORS))] + rng.normal(0.0, 0.04, 3),
        0.0,
        1.0,
    ).astype(np.float32)

    cx = float(rng.uniform(size * 0.28, size * 0.72))
    cy = float(rng.uniform(size * 0.28, size * 0.72))
    scale = float(rng.uniform(0.72, 1.08))

    if label == 0:
        _draw_keyboard(canvas, cx, cy, scale, body, key_or_lid)
    elif label == 1:
        _draw_headphones(canvas, cx, cy, scale, body, key_or_lid)
    else:
        _draw_cookware(canvas, cx, cy, scale, body, key_or_lid)

    _add_occlusion(canvas, rng, background)
    if rng.random() < ROTATE_PROB:
        canvas = np.ascontiguousarray(np.rot90(canvas, k=int(rng.integers(1, 4))))

    brightness = float(rng.uniform(0.88, 1.12))
    canvas = np.clip(canvas * brightness, 0.0, 1.0)
    return canvas.astype(np.float32)


def make_dataset(
    n_per_class: int = 300,
    size: int = 32,
    seed: int = 606,
) -> tuple[Tensor, Tensor]:
    """按类别生成图像，再打乱；返回 (N,3,H,W) 与 (N,) long。"""
    if n_per_class < 1:
        raise ValueError("n_per_class 必须 >= 1")
    rng = np.random.default_rng(seed)
    images: list[np.ndarray] = []
    labels: list[int] = []
    for label in range(len(CLASS_NAMES)):
        for _ in range(n_per_class):
            images.append(make_image(label, rng, size=size))
            labels.append(label)

    x = torch.from_numpy(np.stack(images)).permute(0, 3, 1, 2).float()
    y = torch.tensor(labels, dtype=torch.long)
    order = torch.randperm(len(x), generator=torch.Generator().manual_seed(seed))
    return x[order], y[order]


def make_splits(
    *,
    n_per_class: int = 300,
    train_per_class: int = 120,
    val_per_class: int = 90,
    test_per_class: int = 90,
    size: int = 32,
    data_seed: int = 606,
    split_seed: int = 17,
) -> tuple[tuple[Tensor, Tensor], tuple[Tensor, Tensor], tuple[Tensor, Tensor]]:
    """按类别分层切分；每类 train/val/test 数量之和必须等于 n_per_class。"""
    if train_per_class + val_per_class + test_per_class != n_per_class:
        raise ValueError("train/val/test 每类数量之和必须等于 n_per_class")
    if min(train_per_class, val_per_class, test_per_class) < 1:
        raise ValueError("每个切分每类至少 1 张")

    x, y = make_dataset(n_per_class=n_per_class, size=size, seed=data_seed)
    labels = y.numpy()
    rng = np.random.default_rng(split_seed)
    train_idx: list[int] = []
    val_idx: list[int] = []
    test_idx: list[int] = []
    for label in range(len(CLASS_NAMES)):
        indices = np.flatnonzero(labels == label)
        rng.shuffle(indices)
        train_idx.extend(indices[:train_per_class].tolist())
        val_start = train_per_class
        val_end = val_start + val_per_class
        val_idx.extend(indices[val_start:val_end].tolist())
        test_idx.extend(indices[val_end:].tolist())

    def _take(indices: list[int]) -> tuple[Tensor, Tensor]:
        order = torch.tensor(indices, dtype=torch.long)
        return x[order], y[order]

    return _take(train_idx), _take(val_idx), _take(test_idx)


class ImageDataset(Dataset):
    """把 (3,H,W) 图像与类别索引配对；augment 只对训练集开启。"""

    def __init__(
        self,
        x: Tensor,
        y: Tensor,
        *,
        augment: str = "none",
        seed: int = 0,
    ) -> None:
        if x.shape[0] != y.shape[0]:
            raise ValueError("x 与 y 的样本数不一致")
        if augment not in ("none", "basic", "strong"):
            raise ValueError(f"未知 augment: {augment}")
        self.x = x
        self.y = y
        self.augment = augment
        self.generator = torch.Generator().manual_seed(seed)

    def __len__(self) -> int:
        return int(self.x.shape[0])

    def __getitem__(self, index: int) -> tuple[Tensor, Tensor]:
        image = self.x[index]
        if self.augment != "none":
            image = apply_augment(image, self.augment, self.generator)
        return image, self.y[index]


def make_loaders(
    *,
    batch_size: int = 32,
    augment: str = "none",
    seed: int = 606,
    data_seed: int = 606,
    split_seed: int = 17,
    n_per_class: int = 300,
    train_per_class: int = 120,
    val_per_class: int = 90,
    test_per_class: int = 90,
    size: int = 32,
    num_workers: int = 0,
) -> tuple[DataLoader, DataLoader, DataLoader]:
    """返回 train/val/test 三个 DataLoader；train 打乱，val/test 不打乱。"""
    if batch_size < 1:
        raise ValueError("batch_size 必须 >= 1")
    (x_train, y_train), (x_val, y_val), (x_test, y_test) = make_splits(
        n_per_class=n_per_class,
        train_per_class=train_per_class,
        val_per_class=val_per_class,
        test_per_class=test_per_class,
        size=size,
        data_seed=data_seed,
        split_seed=split_seed,
    )
    train_ds = ImageDataset(x_train, y_train, augment=augment, seed=seed + 1)
    val_ds = ImageDataset(x_val, y_val, augment="none")
    test_ds = ImageDataset(x_test, y_test, augment="none")
    shuffle_generator = torch.Generator().manual_seed(seed)
    train_loader = DataLoader(
        train_ds,
        batch_size=batch_size,
        shuffle=True,
        drop_last=False,
        num_workers=num_workers,
        generator=shuffle_generator,
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=batch_size,
        shuffle=False,
        drop_last=False,
        num_workers=num_workers,
    )
    test_loader = DataLoader(
        test_ds,
        batch_size=batch_size,
        shuffle=False,
        drop_last=False,
        num_workers=num_workers,
    )
    return train_loader, val_loader, test_loader


def dataset_summary() -> str:
    """给 README/命令输出用的一行数据摘要。"""
    return (
        f"classes={len(CLASS_NAMES)} names={','.join(CLASS_NAMES)} "
        "image=32x32x3 split=360/270/270 synthetic=true"
    )
