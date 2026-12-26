"""A1 最小闭环契约测试：数据、切分、检索、回答桩与 4 个 badcase。"""

from __future__ import annotations

from chunk import chunk_all
from collections import Counter

import data
from answer import answer_from_context, format_context
from badcases import build_reports
from embed import cosine, embed_text, load_config
from parse import parse_all
from pipeline import build_rag_index, load_pipeline_config
from retrieve import build_index, evaluate, recall_at_k, reciprocal_rank, search


def test_data_counts_and_splits() -> None:
    docs, queries = data.generate()
    assert len(docs) == 60
    assert len(queries) == 30
    assert docs[0]["doc_id"] == "KB0001"
    assert docs[-1]["doc_id"] == "KB0060"
    assert queries[0]["query_id"] == "RQ0001"
    assert queries[-1]["query_id"] == "RQ0030"
    assert [doc["doc_id"] for doc in docs] == [f"KB{i:04d}" for i in range(1, 61)]
    assert Counter(doc["doc_type"] for doc in docs) == {
        "product": 16,
        "policy": 4,
        "faq": 40,
    }
    summary = data.make_summary(docs, queries)
    assert summary["doc_split"] == {"train": 36, "dev": 12, "test": 12}
    assert summary["query_split"] == {"dev": 20, "test": 10}
    assert summary["index_scope"].startswith("all 60 KB docs")
    for doc in docs:
        assert doc["license"] == "教学示例"
        assert doc["version"] == "v1"
        assert doc["split"] in {"train", "dev", "test"}
        # source_ref 是读者可读的来源，不含内部章节编号。
        assert "§" not in doc["source_ref"]
        assert doc["source_ref"] == "退换货规则" or doc["source_ref"].startswith("商品 SP")
    for query in queries:
        assert query["split"] in {"dev", "test"}
        for doc_id in query["gold_doc_ids"]:
            doc = next(item for item in docs if item["doc_id"] == doc_id)
            assert query["answer_span"] in doc["body"]


def test_no_quality_rule_invented() -> None:
    docs, _ = data.generate()
    policy_docs = [doc for doc in docs if doc["doc_type"] == "policy"]
    text = "\n".join(doc["body"] for doc in policy_docs)
    assert "7 天无理由退货" in text
    assert "质量问题 15 天内可退换，需检测" in text
    assert "计时起点以物流签收时间为准" in text
    assert "无签收记录时按平台规则兜底" in text


def test_parse_is_body_only_and_chunks_cover_body() -> None:
    docs, _ = data.generate()
    parsed = parse_all(docs)
    assert len(parsed) == 60
    for item, doc in zip(parsed, docs, strict=True):
        # 标题是单独字段，不进入解析文本与切分（正文契约口径）。
        assert item.title == str(doc["title"])
        assert item.text == str(doc["body"]).strip()
        covered = 0
        for start, end in item.paragraphs:
            assert 0 <= start < end <= len(item.text)
            assert item.text[start:end].strip()
            covered += end - start
        assert covered > 0

    chunks = chunk_all(parsed)
    assert {chunk["doc_id"] for chunk in chunks} == {doc["doc_id"] for doc in docs}
    assert len({chunk["chunk_id"] for chunk in chunks}) == len(chunks)
    for doc in docs:
        doc_chunks = [chunk for chunk in chunks if chunk["doc_id"] == doc["doc_id"]]
        assert doc_chunks
        # 标题是单独字段，不进入任何 chunk；chunk 文本等于 body 对应偏移片段。
        for chunk in doc_chunks:
            assert chunk["text"] == str(doc["body"]).strip()[chunk["start"] : chunk["end"]].strip()


def test_embed_is_deterministic_and_unit_norm() -> None:
    config = load_config()
    assert config.dim == 256
    assert config.ngram_min == 1
    assert config.ngram_max == 3
    assert config.normalize is True
    left = embed_text("SP001 的成色怎么样？", config)
    right = embed_text("SP001 的成色怎么样？", config)
    assert left == right
    assert abs(cosine(left, left) - 1.0) < 1e-9
    other = embed_text("质量问题 15 天内可退换", config)
    similarity = cosine(left, other)
    assert -1e-9 <= similarity <= 1.0 + 1e-9
    assert embed_text("", config) == [0.0] * config.dim


def test_retrieval_is_deterministic_and_metrics_work() -> None:
    docs, queries = data.generate()
    parsed = parse_all(docs)
    chunks = chunk_all(parsed)
    index = build_index(chunks, load_config())
    hits = search(index, "SP001 的成色怎么样？", top_k=3)
    assert len(hits) == 3
    assert [hit.score for hit in hits] == sorted([hit.score for hit in hits], reverse=True)
    assert recall_at_k(hits, ["KB0021"], k=3) in (0.0, 1.0)
    assert 0.0 <= reciprocal_rank(hits, ["KB0021"]) <= 1.0

    dev = [query for query in queries if query["split"] == "dev"]
    report = evaluate(index, dev, top_k=3)
    assert report["queries"] == 20
    assert 0.0 <= report["recall_at_k"] <= 1.0
    assert 0.0 <= report["mrr"] <= 1.0
    assert len(report["rows"]) == 20


def test_answer_stub_is_single_sentence_with_one_citation() -> None:
    docs, _ = data.generate()
    index = build_rag_index(docs, load_pipeline_config())
    hits = search(index.index, "SP001 的成色怎么样？", top_k=3)
    context = format_context(hits)
    assert "KB" in context
    answer = answer_from_context(hits, "SP001 的成色怎么样？")
    assert answer.used_context is True
    assert len(answer.citations) == 1
    for citation in answer.citations:
        assert citation.startswith("[KB")
        assert "#c" in citation
    # 默认只取 1 句答句，不再拼入非 gold 文档的第二句。
    assert answer.text.count("答：") == 1
    empty = answer_from_context([], "SP001 的成色怎么样？")
    assert empty.used_context is False
    assert empty.citations == []
    assert "上下文为空" in empty.text


def test_badcases_include_answer_stage_and_top_hit_evidence() -> None:
    reports = build_reports()
    assert [report.case_id for report in reports] == ["BC1", "BC2", "BC3", "BC4"]
    assert [report.earliest_break for report in reports] == ["解析", "切分", "检索", "回答"]
    by_id = {report.case_id: report for report in reports}
    # BC1 证据锚定实际命中的 top-1 文档，而不是未命中的政策文档。
    assert "top-1=" in by_id["BC1"].evidence
    assert "KB0049" in by_id["BC1"].evidence or "KB0050" in by_id["BC1"].evidence
    # BC2 证据给出实际 top-3 块文本与偏移，并明示 KB0018 是否在 top-3。
    assert "top-3 块" in by_id["BC2"].evidence
    assert "KB0018 在 top-3=" in by_id["BC2"].evidence
    # BC3 证据给出 gold 与 top-3 对照。
    assert "top-3=" in by_id["BC3"].evidence
    # BC4 回答阶段坏例：检索命中 gold、缺陷回答直接取 top-1 首句。
    assert "检索命中 gold=True" in by_id["BC4"].symptom
    assert "缺陷回答=" in by_id["BC4"].symptom
    assert "top-1=" in by_id["BC4"].evidence
    for report in reports:
        assert report.symptom
        assert report.evidence
        assert report.fix_direction
        assert report.query
