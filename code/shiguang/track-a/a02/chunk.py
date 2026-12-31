"""A2 切分策略：固定窗口 + overlap、句子/段落边界、结构感知。

块契约：`chunk_id = doc_id#cXX`、`doc_id`、`doc_type`、`strategy`、文本、清洗后正文偏移
`start/end`。结构感知把 FAQ 的“问+答”、规则的条件与动作、商品字段留在同一块；
`min_chunk_chars` 用来拦住“过小、缺条件”的碎片；`max_chars` 对结构单元是软上限
（结构单元超长时保持整块，不硬切）。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TypedDict

from parse import ParsedDocument

STRATEGIES = ("fixed", "sentence", "structure")

_SENTENCE_END = re.compile(r"(?<=[。！？；\n])")


class Chunk(TypedDict):
    chunk_id: str
    doc_id: str
    doc_type: str
    strategy: str
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class ChunkConfig:
    max_chars: int = 120
    overlap_chars: int = 20
    min_chars: int = 12
    strategy: str = "structure"


def _trim(text: str, start: int, end: int) -> tuple[int, int] | None:
    piece = text[start:end]
    stripped = piece.strip()
    if not stripped:
        return None
    lead = len(piece) - len(piece.lstrip())
    return start + lead, start + lead + len(stripped)


def _hard_split(text: str, start: int, end: int, max_chars: int) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    cursor = start
    while cursor < end:
        trimmed = _trim(text, cursor, min(cursor + max_chars, end))
        if trimmed:
            spans.append(trimmed)
        cursor += max_chars
    return spans


def _fixed_spans(text: str, max_chars: int, overlap: int) -> list[tuple[int, int]]:
    """固定窗口 + 重叠：窗口滑过全文，可能从句子中间切开。"""
    spans: list[tuple[int, int]] = []
    step = max(1, max_chars - max(0, overlap))
    cursor = 0
    while cursor < len(text):
        trimmed = _trim(text, cursor, min(cursor + max_chars, len(text)))
        if trimmed:
            spans.append(trimmed)
        if cursor + max_chars >= len(text):
            break
        cursor += step
    return spans


def _sentence_spans(text: str, max_chars: int) -> list[tuple[int, int]]:
    """按句末标点/换行切成不超过 max_chars 的句子片段。"""
    spans: list[tuple[int, int]] = []
    cursor = 0
    for match in _SENTENCE_END.finditer(text):
        trimmed = _trim(text, cursor, match.end())
        if trimmed:
            if trimmed[1] - trimmed[0] > max_chars:
                spans.extend(_hard_split(text, trimmed[0], trimmed[1], max_chars))
            else:
                spans.append(trimmed)
        cursor = match.end()
    tail = _trim(text, cursor, len(text))
    if tail:
        if tail[1] - tail[0] > max_chars:
            spans.extend(_hard_split(text, tail[0], tail[1], max_chars))
        else:
            spans.append(tail)
    return spans


def _pack(
    spans: list[tuple[int, int]],
    max_chars: int,
    min_chars: int,
) -> list[tuple[int, int]]:
    """把句子片段聚合成不超过 max_chars 的块；不够 min_chars 时并入相邻块。"""
    packed: list[tuple[int, int]] = []
    index = 0
    while index < len(spans):
        block_start, block_end = spans[index]
        index += 1
        while index < len(spans) and spans[index][1] - block_start <= max_chars:
            block_end = spans[index][1]
            index += 1
        if block_end - block_start < min_chars and packed:
            packed[-1] = (packed[-1][0], block_end)
            continue
        packed.append((block_start, block_end))
    return packed


def _structure_units(text: str) -> list[tuple[int, int]]:
    """结构单元：FAQ 的“问+答”一对、规则的“规则+来源”一对、其余按行。"""
    lines: list[tuple[int, int]] = []
    cursor = 0
    for line in text.splitlines():
        stripped = line.strip()
        if stripped:
            start = text.find(stripped, cursor)
            lines.append((start, start + len(stripped)))
            cursor = start + len(stripped)

    units: list[tuple[int, int]] = []
    index = 0
    while index < len(lines):
        line_start, line_end = lines[index]
        line_text = text[line_start:line_end]
        if line_text.startswith("问：") and index + 1 < len(lines):
            next_start, next_end = lines[index + 1]
            if text[next_start:next_end].startswith("答："):
                units.append((line_start, next_end))
                index += 2
                continue
        if line_text.startswith("规则：") and index + 1 < len(lines):
            next_start, next_end = lines[index + 1]
            if text[next_start:next_end].startswith("来源："):
                units.append((line_start, next_end))
                index += 2
                continue
        units.append((line_start, line_end))
        index += 1
    return units


def _structure_spans(text: str, max_chars: int, min_chars: int) -> list[tuple[int, int]]:
    """结构感知切分：不拆问/答与规则/来源；相邻单元在 max_chars 内合并。

    结构单元超过 max_chars 时仍作为一个整块（max_chars 对结构单元是软上限），
    不会把“问：…/答：…”或“规则：…/来源：…”硬切开。
    """
    units: list[tuple[int, int]] = list(_structure_units(text))

    packed: list[tuple[int, int]] = []
    index = 0
    while index < len(units):
        block_start, block_end = units[index]
        index += 1
        while index < len(units) and units[index][1] - block_start <= max_chars:
            block_end = units[index][1]
            index += 1
        if block_end - block_start < min_chars and packed:
            packed[-1] = (packed[-1][0], block_end)
            continue
        packed.append((block_start, block_end))
    return packed


def chunk_document(parsed: ParsedDocument, config: ChunkConfig | None = None) -> list[Chunk]:
    config = config or ChunkConfig()
    text = parsed.text
    if config.strategy == "fixed":
        spans = _fixed_spans(text, config.max_chars, config.overlap_chars)
    elif config.strategy == "sentence":
        spans = _pack(_sentence_spans(text, config.max_chars), config.max_chars, config.min_chars)
    elif config.strategy == "structure":
        spans = _structure_spans(text, config.max_chars, config.min_chars)
    else:
        raise ValueError(f"未知切分策略：{config.strategy}（可选 {', '.join(STRATEGIES)}）")

    chunks: list[Chunk] = []
    for start, end in spans:
        piece = text[start:end].strip()
        if not piece:
            continue
        chunks.append(
            {
                "chunk_id": f"{parsed.doc_id}#c{len(chunks) + 1:02d}",
                "doc_id": parsed.doc_id,
                "doc_type": parsed.doc_type,
                "strategy": config.strategy,
                "text": piece,
                "start": start,
                "end": end,
            }
        )
    return chunks


def chunk_all(parsed_docs: list[ParsedDocument], config: ChunkConfig | None = None) -> list[Chunk]:
    chunks: list[Chunk] = []
    for parsed in parsed_docs:
        chunks.extend(chunk_document(parsed, config))
    return chunks
