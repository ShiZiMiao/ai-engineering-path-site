"""四个构造 badcase：解析错、切分错、检索错、回答错。

缺陷是显式构造的教学用例，不篡改 data.py 的源数据。
每个 badcase 从“答错”往前逐段对账，确定最早断点：
解析 → 切分 → 检索 → 上下文/回答。
"""

from __future__ import annotations

import json
import re
from chunk import Chunk, ChunkConfig, chunk_all
from dataclasses import asdict, dataclass
from pathlib import Path

from answer import answer_from_context
from data import KBDocument, generate, load_docs
from parse import ParsedDocument, parse_all, parse_document
from pipeline import Config, ask, build_rag_index, load_pipeline_config
from retrieve import search

BAD_DIR = Path(__file__).with_name("badcases")
REPORT_PATH = BAD_DIR / "report.json"
_SENTENCE_SPLIT = re.compile(r"(?<=[。！？；\n])")

# Badcase 2 的查询：针对质量问题规则与 FAQ。
BC2_QUERY = "有质量问题 15 天内能退换吗？"
BC2_CHUNK_MAX_CHARS = 10

# Badcase 3 的构造查询：与任何文档字面重合都很低，用来展示检索错。
BC3_QUERY = "冷静期有多长？"
BC3_GOLD_DOC_ID = "KB0017"

# Badcase 4 的查询：dev 查询 RQ0012，检索正常命中 gold，缺陷在回答阶段。
BC4_QUERY = "商品有质量问题，15 天内能退换吗？"
BC4_GOLD_DOC_IDS = ("KB0018", "KB0049")


@dataclass(frozen=True)
class BadcaseReport:
    case_id: str
    title: str
    earliest_break: str
    symptom: str
    evidence: str
    fix_direction: str
    query: str


def _defective_body(body: str) -> str:
    """缺陷解析：把所有“质量问题”规则里的条件和“需检测”丢掉。"""
    return body.replace("质量问题 ", "").replace("，需检测", "")


def _defective_parse(docs: list[KBDocument]) -> list[ParsedDocument]:
    result: list[ParsedDocument] = []
    for doc in docs:
        raw = dict(doc)
        raw["title"] = _defective_body(str(doc["title"]))
        raw["body"] = _defective_body(str(doc["body"]))
        result.append(parse_document(raw))
    return result


def _defective_chunks(parsed: list[ParsedDocument]) -> list[Chunk]:
    """缺陷切分：固定小窗口把规则拆成缺条件或缺口径的块。"""
    return chunk_all(parsed, ChunkConfig(max_chars=BC2_CHUNK_MAX_CHARS))


def badcase_parse(docs: list[KBDocument], config: Config) -> BadcaseReport:
    parsed_broken = _defective_parse(docs)
    index = build_rag_index(docs, config, parsed=parsed_broken)
    query = BC4_QUERY
    result = ask(index, query)
    top = result.hits[0]
    original = next(doc for doc in docs if doc["doc_id"] == top.doc_id)
    broken = next(item for item in parsed_broken if item.doc_id == top.doc_id)
    return BadcaseReport(
        case_id="BC1",
        title="解析错：条件与“需检测”在解析阶段就丢了",
        earliest_break="解析",
        symptom=f"{result.answer.text}（命中的答句已缺条件与“需检测”）",
        evidence=(
            f"top-1={top.chunk_id}；原 {top.doc_id} body={original['body']!r}；"
            f"缺陷解析后={broken.text!r}"
        ),
        fix_direction="解析阶段保留条件子句与限定词，并给解析结果做字段比对/测试。",
        query=query,
    )


def badcase_chunk(docs: list[KBDocument], config: Config) -> BadcaseReport:
    parsed = parse_all(docs)
    chunks_broken = _defective_chunks(parsed)
    index = build_rag_index(docs, config, parsed=parsed, chunks=chunks_broken)
    result = ask(index, BC2_QUERY)
    chunk_by_id = {chunk["chunk_id"]: chunk for chunk in chunks_broken}
    top_details = "; ".join(
        f"{hit.chunk_id}={chunk_by_id[hit.chunk_id]['text']!r}"
        f"({chunk_by_id[hit.chunk_id]['start']}-{chunk_by_id[hit.chunk_id]['end']})"
        for hit in result.hits
    )
    kb0018_in_top = any(hit.doc_id == "KB0018" for hit in result.hits)
    return BadcaseReport(
        case_id="BC2",
        title="切分错：规则被切成缺条件/缺动作的块",
        earliest_break="切分",
        symptom=f"回答：{result.answer.text}（命中块被切碎，不含完整规则）",
        evidence=(
            f"缺陷切分 max_chars={BC2_CHUNK_MAX_CHARS}；top-3 块：{top_details}；"
            f"KB0018 在 top-3={kb0018_in_top}"
        ),
        fix_direction="按句子/语义边界切分并保留完整规则；给块加最小长度与完整性检查。",
        query=BC2_QUERY,
    )


def badcase_retrieval(docs: list[KBDocument], config: Config) -> BadcaseReport:
    index = build_rag_index(docs, config)
    hits = search(index.index, BC3_QUERY, top_k=config.top_k)
    answer = answer_from_context(hits, BC3_QUERY)
    top_docs = [hit.doc_id for hit in hits]
    gold_hit = BC3_GOLD_DOC_ID in top_docs
    return BadcaseReport(
        case_id="BC3",
        title="检索错：口语 query 与文档字面不重合",
        earliest_break="检索",
        symptom=f"top-3 含 gold={gold_hit}；回答：{answer.text}",
        evidence=(
            f"query={BC3_QUERY!r}；gold={BC3_GOLD_DOC_ID}；"
            f"top-3={[(hit.chunk_id, round(hit.score, 4)) for hit in hits]}"
        ),
        fix_direction="改 query 扩展/同义词或换语义嵌入；商用评测时把检索命中和回答质量分开看。",
        query=BC3_QUERY,
    )


def _first_sentence(text: str) -> str:
    pieces = [piece.strip() for piece in _SENTENCE_SPLIT.split(text) if piece.strip()]
    return pieces[0] if pieces else text.strip()


def badcase_answer(docs: list[KBDocument], config: Config) -> BadcaseReport:
    """检索命中 gold，但缺陷回答直接取 top-1 首句（FAQ 里是问句）。"""
    index = build_rag_index(docs, config)
    result = ask(index, BC4_QUERY)
    top = result.hits[0]
    defective = f"{_first_sentence(top.text)} [{top.chunk_id}]"
    gold_hit = any(hit.doc_id in BC4_GOLD_DOC_IDS for hit in result.hits)
    return BadcaseReport(
        case_id="BC4",
        title="回答错：检索命中 gold，但回答取到问句/错句",
        earliest_break="回答",
        symptom=(f"检索命中 gold={gold_hit}；正常回答={result.answer.text}；缺陷回答={defective}"),
        evidence=(
            f"query={BC4_QUERY!r}；gold={list(BC4_GOLD_DOC_IDS)}；"
            f"top-1={top.chunk_id}；top-1 文本={top.text!r}"
        ),
        fix_direction="回答阶段只取答句，并校验答案是否被所引片段支持；不要把问句当回答。",
        query=BC4_QUERY,
    )


def _load_docs_or_generate() -> list[KBDocument]:
    try:
        return load_docs()
    except FileNotFoundError:
        docs, _ = generate()
        return docs


def build_reports() -> list[BadcaseReport]:
    docs = _load_docs_or_generate()
    config = load_pipeline_config()
    return [
        badcase_parse(docs, config),
        badcase_chunk(docs, config),
        badcase_retrieval(docs, config),
        badcase_answer(docs, config),
    ]


def run_badcases() -> list[BadcaseReport]:
    reports = build_reports()
    BAD_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps([asdict(report) for report in reports], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return reports
