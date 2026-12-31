"""离线最小嵌入：字符 n-gram 哈希向量 + L2 归一化。

这不是语义模型：它只看字面 n-gram，同义改写可能分数很高或很低。
配置（维度、n-gram 范围、归一化）写在 config.json 与 README；
真实句向量模型只放 L3 选做，并标“未验证”，不用于 L1/L2 验收。
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")
DEFAULT_DIM = 256
DEFAULT_NGRAM_MIN = 1
DEFAULT_NGRAM_MAX = 3

_TOKEN = re.compile(r"[0-9A-Za-z]+|[\u4e00-\u9fff]")


@dataclass(frozen=True)
class EmbedConfig:
    dim: int = DEFAULT_DIM
    ngram_min: int = DEFAULT_NGRAM_MIN
    ngram_max: int = DEFAULT_NGRAM_MAX
    normalize: bool = True


def load_config(path: Path = CONFIG_PATH) -> EmbedConfig:
    if not path.exists():
        return EmbedConfig()
    raw = json.loads(path.read_text(encoding="utf-8"))
    return EmbedConfig(
        dim=int(raw.get("embed_dim", DEFAULT_DIM)),
        ngram_min=int(raw.get("ngram_min", DEFAULT_NGRAM_MIN)),
        ngram_max=int(raw.get("ngram_max", DEFAULT_NGRAM_MAX)),
        normalize=bool(raw.get("normalize", True)),
    )


def tokenize(text: str) -> list[str]:
    """ASCII 字母数字按词切，中文按单字切；统一小写。"""
    return [token.lower() for token in _TOKEN.findall(text)]


def _ngrams(tokens: list[str], ngram_min: int, ngram_max: int) -> list[str]:
    grams: list[str] = []
    for n in range(ngram_min, ngram_max + 1):
        if n == 1:
            grams.extend(tokens)
        else:
            for index in range(0, len(tokens) - n + 1):
                grams.append("".join(tokens[index : index + n]))
    return grams


def _bucket(gram: str, dim: int) -> int:
    digest = hashlib.blake2b(gram.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big") % dim


def embed_text(text: str, config: EmbedConfig | None = None) -> list[float]:
    """把文本变成定长向量；同样的文本/配置得到同样的向量。"""
    config = config or EmbedConfig()
    vector = [0.0] * config.dim
    tokens = tokenize(text)
    if not tokens:
        return vector
    for gram in _ngrams(tokens, config.ngram_min, config.ngram_max):
        vector[_bucket(gram, config.dim)] += 1.0
    if config.normalize:
        norm = math.sqrt(sum(value * value for value in vector))
        if norm > 0:
            vector = [value / norm for value in vector]
    return vector


def cosine(left: list[float], right: list[float]) -> float:
    """两个已归一化向量的点积就是余弦；未归一化时做完整计算。"""
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return dot / (left_norm * right_norm)
