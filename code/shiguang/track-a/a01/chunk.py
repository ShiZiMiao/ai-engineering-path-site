"""最小切分：按段落/句子边界和字符上限切块。

每块带 doc_id、chunk_id、字符偏移；全部 60 篇 KB 入索引，KB.split 只作元数据，
不作切分/索引过滤。A2 再讲切分策略比较。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TypedDict

from parse import ParsedDocument

MAX_CHARS = 120

_SENTENCE_END = re.compile(r"(?<=[。！？；\n])")


class Chunk(TypedDict):
    chunk_id: str
    doc_id: str
    doc_type: str
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class ChunkConfig:
    max_chars: int = MAX_CHARS


def _sentence_spans(text: str, start: int, end: int) -> list[tuple[int, int]]:
    """把一段 [start, end) 按句末标点/换行切成句子级 span。"""
    segment = text[start:end]
    spans: list[tuple[int, int]] = []
    cursor = 0
    for match in _SENTENCE_END.finditer(segment):
        piece_end = match.end()
        piece = segment[cursor:piece_end].strip()
        if piece:
            lead = len(segment[cursor:piece_end]) - len(segment[cursor:piece_end].lstrip())
            spans.append((start + cursor + lead, start + cursor + lead + len(piece)))
        cursor = piece_end
    tail = segment[cursor:].strip()
    if tail:
        lead = len(segment[cursor:]) - len(segment[cursor:].lstrip())
        spans.append((start + cursor + lead, start + cursor + lead + len(tail)))
    return spans


def _split_long_sentence(text: str, start: int, end: int, max_chars: int) -> list[tuple[int, int]]:
    """超长单句按字符硬切，保留偏移。"""
    spans: list[tuple[int, int]] = []
    cursor = start
    while cursor < end:
        piece_end = min(cursor + max_chars, end)
        piece = text[cursor:piece_end].strip()
        if piece:
            lead = len(text[cursor:piece_end]) - len(text[cursor:piece_end].lstrip())
            spans.append((cursor + lead, cursor + lead + len(piece)))
        cursor = piece_end
    return spans


def chunk_document(parsed: ParsedDocument, config: ChunkConfig | None = None) -> list[Chunk]:
    """按段落→句子边界聚合，单块不超过 max_chars。"""
    config = config or ChunkConfig()
    max_chars = config.max_chars
    spans: list[tuple[int, int]] = []
    for para_start, para_end in parsed.paragraphs:
        for sentence_start, sentence_end in _sentence_spans(parsed.text, para_start, para_end):
            if sentence_end - sentence_start > max_chars:
                spans.extend(
                    _split_long_sentence(parsed.text, sentence_start, sentence_end, max_chars)
                )
            else:
                spans.append((sentence_start, sentence_end))

    chunks: list[Chunk] = []
    current_start: int | None = None
    current_end: int | None = None

    def flush() -> None:
        nonlocal current_start, current_end
        if current_start is None or current_end is None:
            return
        chunk_text = parsed.text[current_start:current_end].strip()
        if chunk_text:
            chunks.append(
                {
                    "chunk_id": f"{parsed.doc_id}#c{len(chunks) + 1:02d}",
                    "doc_id": parsed.doc_id,
                    "doc_type": parsed.doc_type,
                    "text": chunk_text,
                    "start": current_start,
                    "end": current_end,
                }
            )
        current_start = None
        current_end = None

    for span_start, span_end in spans:
        if current_start is None:
            current_start, current_end = span_start, span_end
        elif span_end - current_start <= max_chars:
            current_end = span_end
        else:
            flush()
            current_start, current_end = span_start, span_end
    flush()
    return chunks


def chunk_all(parsed_docs: list[ParsedDocument], config: ChunkConfig | None = None) -> list[Chunk]:
    chunks: list[Chunk] = []
    for parsed in parsed_docs:
        chunks.extend(chunk_document(parsed, config))
    return chunks
