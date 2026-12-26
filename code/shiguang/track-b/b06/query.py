"""b06 查询理解（规则版最小实现）。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
规则版只做归一化、分词/切词、拼写纠错与同义词/别名扩展；
模型版查询理解只在正文点名，不实现、不调用外部服务。
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

ALNUM_RE = re.compile(r"[a-z0-9]+")
CJK_BLOCK_RE = re.compile(r"[\u4e00-\u9fff]+")

# 规则版拼写纠错：只覆盖合成夹具里出现的几个错别字，不做通用纠错。
TYPO_REPLACEMENTS: dict[str, str] = {
    "机戒": "机械",
    "苹国": "苹果",
    "冲电器": "充电器",
}
# 规则版同义词/别名扩展：token -> 追加的扩展短语（按同一 tokenizer 再切词）。
SYNONYM_EXPANSIONS: dict[str, list[str]] = {
    "iphone": ["苹果"],
    "ipad": ["苹果"],
    "青轴": ["机械键盘"],
    "打字": ["键盘"],
}


def normalize(text: str) -> str:
    """归一化：Unicode NFKC、去首尾空白、转小写、压缩连续空白。"""
    cleaned = unicodedata.normalize("NFKC", text or "")
    return re.sub(r"\s+", " ", cleaned.strip().lower())


def tokenize(text: str) -> list[str]:
    """分词/切词：英文数字按字母数字串切；中文连续块切成字符二元组（单字保留单字）。"""
    normalized = normalize(text)
    tokens = ALNUM_RE.findall(normalized)
    for block in CJK_BLOCK_RE.findall(normalized):
        if len(block) == 1:
            tokens.append(block)
        else:
            tokens.extend(block[index : index + 2] for index in range(len(block) - 1))
    return tokens


def understand(text: str) -> dict[str, Any]:
    """规则版查询理解：归一化 → 拼写纠错 → 分词 → 同义词/别名扩展。

    返回 raw / normalized / corrected / tokens / expanded_tokens 以及纠错、扩展记录。
    扩展只追加新 token，不删除原 token；所有规则都来自本文件声明的小词典。
    """
    normalized = normalize(text)
    corrected = normalized
    corrections: list[dict[str, str]] = []
    for wrong, right in TYPO_REPLACEMENTS.items():
        if wrong in corrected:
            corrected = corrected.replace(wrong, right)
            corrections.append({"from": wrong, "to": right})

    tokens = tokenize(corrected)
    expanded_tokens = list(tokens)
    expansions: list[dict[str, str]] = []
    for token in tokens:
        for extra in SYNONYM_EXPANSIONS.get(token, []):
            extra_tokens = tokenize(extra)
            added = False
            for extra_token in extra_tokens:
                if extra_token not in expanded_tokens:
                    expanded_tokens.append(extra_token)
                    added = True
            if added:
                expansions.append({"token": token, "expanded": extra})

    return {
        "raw": str(text),
        "normalized": normalized,
        "corrected": corrected,
        "tokens": tokens,
        "expanded_tokens": expanded_tokens,
        "corrections": corrections,
        "expansions": expansions,
    }
