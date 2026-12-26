"""第 9 章 §4：只用随机初始化的 `nn.Embedding` 演示查表、形状与余弦。

本模块不 import `transformers`、不联网；预训练向量与上下文表示在
`hf_demo.py` 的 §5 路径里。
"""

from __future__ import annotations

import torch
from torch import nn


def make_embedding(vocab_size: int = 12, dim: int = 8, seed: int = 909) -> nn.Embedding:
    """固定 seed 的随机初始化 embedding；0 号行留给 <pad>。"""
    torch.manual_seed(seed)
    embedding = nn.Embedding(vocab_size, dim, padding_idx=0)
    with torch.no_grad():
        embedding.weight[0].zero_()
    return embedding


def cosine_similarity(left: torch.Tensor, right: torch.Tensor) -> float:
    """两个向量的余弦相似度；分母加极小值避免除零。"""
    denominator = float(left.norm() * right.norm()) + 1e-8
    return float(torch.dot(left, right) / denominator)


def demo() -> None:
    """打印形状、参数量与两组随机向量的余弦。"""
    embedding = make_embedding()
    ids = torch.tensor([[2, 3, 4], [5, 6, 7]], dtype=torch.long)
    vectors = embedding(ids)
    print(f"embedding.weight shape={tuple(embedding.weight.shape)}")
    print(f"params={sum(p.numel() for p in embedding.parameters())}")
    print(f"ids shape={tuple(ids.shape)} vectors shape={tuple(vectors.shape)}")
    print(f"pad row norm={float(embedding.weight[0].norm()):.4f}")
    print(f"cos(2,3)={cosine_similarity(embedding.weight[2], embedding.weight[3]):.4f}")
    print(f"cos(4,5)={cosine_similarity(embedding.weight[4], embedding.weight[5]):.4f}")
    print("note: 随机初始化没有语义；余弦接近 0 不代表“无关”，只代表这组随机向量。")
