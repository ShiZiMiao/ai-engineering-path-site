"""A2 解析与清洗：把脏文档整理成可信文本。

可迁移的解析步骤：识别页眉页脚/页码、还原双栏阅读顺序、拍平表格行、去重复段、
保留条件子句与限定词、带出元数据。A1 只做“正文纯文本 + 行偏移”，本章把清洗规则
做成可测试的纯函数。

结构夹具：`build_fixtures()` 在运行期从现有 60 篇 KB 正文确定性派生（加页眉页脚、
重复段、表格行、双栏），只用于 `parse`/`chunk` 的测试与演示；
**不是新增 KB 数据**：不写入 kb.jsonl、不计数、不当 gold。
真实 PDF/扫描件/OCR 只做方法与工具地图，实操在 L3。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from data import KBDocument

# 页眉页脚/页码噪声：已知前缀与页码行。
NOISE_PREFIXES: tuple[str, ...] = (
    "拾光集市客服知识库",
    "内部资料",
    "仅供内部使用",
)
_PAGE_LINE = re.compile(r"^\s*(第\s*\d+\s*页(\s*/\s*共\s*\d+\s*页)?|Page\s+\d+(\s+of\s+\d+)?)\s*$")
_COLUMN_LINE = re.compile(r"^\[([LR])\]\s?(.*)$")
_TABLE_SEP = re.compile(r"^[\s\-:|]+$")
_WS = re.compile(r"[ \t\u3000]+")


@dataclass(frozen=True)
class ParsedDocument:
    doc_id: str
    doc_type: str
    title: str
    text: str
    paragraphs: tuple[tuple[int, int], ...]
    cleaning: "CleaningLog" = field(default_factory=lambda: CleaningLog())


@dataclass(frozen=True)
class CleaningLog:
    """清洗日志：做什么改动都留痕，便于“清洗前后 diff”与测试断言。"""

    removed_lines: tuple[str, ...] = ()
    merged_rows: tuple[str, ...] = ()
    column_resolved: bool = False
    deduped_lines: tuple[str, ...] = ()


def _normalize_line(line: str) -> str:
    line = _WS.sub(" ", line.strip())
    return line


def _is_noise(line: str) -> bool:
    if not line:
        return False
    if _PAGE_LINE.match(line):
        return True
    return any(line.startswith(prefix) for prefix in NOISE_PREFIXES)


def _resolve_columns(lines: list[str]) -> tuple[list[str], bool]:
    """把带 [L]/[R] 标记的版面行还原成“先左栏、再右栏”的阅读顺序。

    真实 PDF 解析器会给出栏坐标；这里用 [L]/[R] 标记模拟那一步的输出。
    纯文本若已经交错且没有版面信息，无法无损还原——这是解析阶段必须保住版面信息的原因。
    """
    tagged = [m for m in (_COLUMN_LINE.match(line) for line in lines) if m]
    if not tagged:
        return lines, False
    columns: dict[str, list[str]] = {"L": [], "R": []}
    other: list[str] = []
    for line in lines:
        match = _COLUMN_LINE.match(line)
        if match:
            columns[match.group(1)].append(match.group(2).strip())
        else:
            other.append(line)
    if not (columns["L"] and columns["R"]):
        return lines, False
    return columns["L"] + columns["R"] + other, True


def _flatten_table_rows(lines: list[str]) -> tuple[list[str], list[str]]:
    """把 `| a | b |` 形式的表格行拍平为“a：b”（或“；”连接），不把字段和值拆散。"""
    out: list[str] = []
    merged: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|") and len(stripped) > 2:
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            cells = [cell for cell in cells if cell and not _TABLE_SEP.match(cell)]
            if len(cells) == 2:
                flat = f"{cells[0]}：{cells[1]}"
            else:
                flat = "；".join(cells)
            if flat:
                out.append(flat)
                merged.append(flat)
            continue
        out.append(line)
    return out, merged


def clean_text(raw_text: str) -> tuple[str, CleaningLog]:
    """清洗规则：去页眉页脚/页码 → 还原双栏 → 拍平表格行 → 去重 → 归一空白。"""
    raw_lines = raw_text.splitlines()
    normalized = [_normalize_line(line) for line in raw_lines]

    removed = tuple(line for line in normalized if _is_noise(line))
    kept = [line for line in normalized if line and not _is_noise(line)]

    kept, column_resolved = _resolve_columns(kept)
    kept, merged_rows = _flatten_table_rows(kept)

    seen: set[str] = set()
    deduped: list[str] = []
    duplicates: list[str] = []
    for line in kept:
        if line in seen:
            duplicates.append(line)
            continue
        seen.add(line)
        deduped.append(line)

    text = "\n".join(deduped).strip()
    log = CleaningLog(
        removed_lines=removed,
        merged_rows=tuple(merged_rows),
        column_resolved=column_resolved,
        deduped_lines=tuple(duplicates),
    )
    return text, log


def _line_offsets(text: str) -> tuple[tuple[int, int], ...]:
    offsets: list[tuple[int, int]] = []
    cursor = 0
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        start = text.find(stripped, cursor)
        end = start + len(stripped)
        offsets.append((start, end))
        cursor = end
    return tuple(offsets)


def parse_document(doc: KBDocument) -> ParsedDocument:
    """把 KB 的正文清洗成纯文本；标题单独存 title 字段，不进入切分。"""
    title = str(doc["title"]).strip()
    text, log = clean_text(str(doc["body"]))
    return ParsedDocument(
        doc_id=str(doc["doc_id"]),
        doc_type=str(doc["doc_type"]),
        title=title,
        text=text,
        paragraphs=_line_offsets(text),
        cleaning=log,
    )


def parse_all(docs: list[KBDocument]) -> list[ParsedDocument]:
    return [parse_document(doc) for doc in docs]


@dataclass(frozen=True)
class Fixture:
    """由 KB 正文派生的脏文档测试夹具（不是新增 KB 数据）。"""

    fixture_id: str
    doc_id: str
    kind: str
    raw_text: str
    must_keep: tuple[str, ...]


def build_fixtures(docs: list[KBDocument]) -> list[Fixture]:
    """从现有 KB 正文确定性派生四类脏文档夹具，只用于 parse/chunk 测试与演示。

    夹具不写入 kb.jsonl、不计数、不当 gold，也不改变 60 篇/30 条的 KB 与 RQ。
    """
    by_id = {doc["doc_id"]: doc for doc in docs}
    quality = by_id["KB0018"]["body"].strip()
    product = by_id["KB0001"]["body"].strip().splitlines()
    policy_lines = [
        f"[L] {line}" if index == 0 else f"[R] {line}"
        for index, line in enumerate(quality.splitlines())
    ]

    return [
        Fixture(
            fixture_id="FX-HDR-01",
            doc_id="KB0018",
            kind="header_footer",
            raw_text=(
                f"拾光集市客服知识库 · 内部资料\n{quality}\n第 1 页 / 共 1 页\n第 2 页 / 共 2 页"
            ),
            must_keep=("质量问题 15 天内可退换，需检测", "来源：退换货规则"),
        ),
        Fixture(
            fixture_id="FX-DUP-01",
            doc_id="KB0018",
            kind="repeated_paragraph",
            raw_text="\n".join([quality, "来源：退换货规则。", quality]),
            must_keep=("质量问题 15 天内可退换，需检测",),
        ),
        Fixture(
            fixture_id="FX-TBL-01",
            doc_id="KB0001",
            kind="table_row",
            raw_text=(
                "| 字段 | 值 |\n"
                "| --- | --- |\n"
                + "\n".join(
                    f"| {line.split('：')[0]} | {line.split('：')[1]} |" for line in product
                )
            ),
            must_keep=("商品编号：SP001", "成色：九成新", "挂牌价：300元"),
        ),
        Fixture(
            fixture_id="FX-COL-01",
            doc_id="KB0018",
            kind="two_column",
            raw_text="\n".join(policy_lines),
            must_keep=("质量问题 15 天内可退换，需检测", "来源：退换货规则。"),
        ),
    ]


def check_conditions(cleaned: str, must_keep: tuple[str, ...]) -> list[str]:
    """返回清洗后缺失的必须保留片段；空列表表示条件子句没有丢。"""
    return [piece for piece in must_keep if piece not in cleaned]
