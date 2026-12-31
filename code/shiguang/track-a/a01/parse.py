"""最小解析步：把 KB 文档整理成可切分文本，并保留原文偏移。

A1 只做最小解析：取正文纯文本并按行记录起止偏移；标题单独保存在 `title` 字段，
本章不进入切分与索引（A2 再决定是否拼标题）。
PDF 文本层/扫描件/表格/双栏/页眉页脚/OCR/去重/元数据留到 A2。
"""

from __future__ import annotations

from dataclasses import dataclass

from data import KBDocument


@dataclass(frozen=True)
class ParsedDocument:
    doc_id: str
    doc_type: str
    title: str
    text: str
    paragraphs: tuple[tuple[int, int], ...]


def parse_document(doc: KBDocument) -> ParsedDocument:
    """把一条 KB 的正文变成纯文本，并记录每行起止偏移；标题只存 title 字段。"""
    title = str(doc["title"]).strip()
    body = str(doc["body"]).strip()
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        start = body.find(line, cursor)
        end = start + len(line)
        offsets.append((start, end))
        cursor = end
    return ParsedDocument(
        doc_id=str(doc["doc_id"]),
        doc_type=str(doc["doc_type"]),
        title=title,
        text=body,
        paragraphs=tuple(offsets),
    )


def parse_all(docs: list[KBDocument]) -> list[ParsedDocument]:
    return [parse_document(doc) for doc in docs]
