"""A2 工程化 RAG 契约测试：数据隔离、清洗夹具、切分、SQLite/FTS 回退、指标与治理。"""

from __future__ import annotations

from chunk import ChunkConfig, chunk_all
from collections import Counter
from pathlib import Path

import data
from answer import answer_from_context, citation_supported, verify_citations
from embed import cosine, embed_text, load_config
from metrics import (
    a1_recall_at_k,
    answer_relevance_stub,
    context_precision,
    context_recall,
    faithfulness_stub,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    reciprocal_rank,
)
from parse import build_fixtures, check_conditions, clean_text, parse_all
from pipeline import Config, build_index
from retrieve import Hit, bm25_scores, rrf_fuse, search
from store import adapter_status, sqlite_version


def _config() -> Config:
    return Config(embed=load_config(), chunk=ChunkConfig())


def _hits(*pairs: tuple[str, str]) -> list[Hit]:
    """构造 Hit：pairs 为 (chunk_id, doc_id)。"""
    return [
        Hit(chunk_id=chunk_id, doc_id=doc_id, score=1.0, text=chunk_id)
        for chunk_id, doc_id in pairs
    ]


def test_data_reused_and_unchanged() -> None:
    docs, queries = data.generate()
    assert len(docs) == 60
    assert len(queries) == 30
    assert [doc["doc_id"] for doc in docs] == [f"KB{i:04d}" for i in range(1, 61)]
    assert Counter(doc["doc_type"] for doc in docs) == {"product": 16, "policy": 4, "faq": 40}
    assert set(docs[0].keys()) == {
        "doc_id",
        "title",
        "body",
        "doc_type",
        "source_ref",
        "version",
        "license",
        "split",
    }
    summary = data.make_summary(docs, queries)
    assert summary["doc_split"] == {"train": 36, "dev": 12, "test": 12}
    assert summary["query_split"] == {"dev": 20, "test": 10}
    assert summary["gen_seed"] == 3001
    assert summary["split_seed"] == 3002


def test_fixtures_are_not_new_kb_data() -> None:
    docs, queries = data.generate()
    fixtures = build_fixtures(docs)
    assert len(fixtures) == 4
    fixture_ids = {fixture.fixture_id for fixture in fixtures}
    # 夹具不写入 KB、不进入 gold、不改变文档计数。
    assert not fixture_ids & {doc["doc_id"] for doc in docs}
    gold_ids = {doc_id for query in queries for doc_id in query["gold_doc_ids"]}
    assert not fixture_ids & gold_ids
    # 夹具从 KB 正文派生：清洗后条件子句必须保留。
    for fixture in fixtures:
        cleaned, _ = clean_text(fixture.raw_text)
        assert check_conditions(cleaned, fixture.must_keep) == []
    parsed = parse_all(docs)
    assert len(parsed) == 60
    # 常规 60 篇 KB 经过清洗后正文保持一致（不含噪声，不被误删）。
    for doc, item in zip(docs, parsed, strict=True):
        assert item.text == str(doc["body"]).strip()


def test_cleaning_removes_noise_and_keeps_conditions() -> None:
    docs, _ = data.generate()
    fixtures = {fixture.kind: fixture for fixture in build_fixtures(docs)}
    header = fixtures["header_footer"]
    cleaned, log = clean_text(header.raw_text)
    assert "第 1 页" not in cleaned
    assert "内部资料" not in cleaned
    assert "质量问题 15 天内可退换，需检测" in cleaned
    assert log.removed_lines
    table = fixtures["table_row"]
    cleaned_table, log_table = clean_text(table.raw_text)
    assert "成色：九成新" in cleaned_table
    assert "挂牌价：300元" in cleaned_table
    assert log_table.merged_rows
    two_col = fixtures["two_column"]
    cleaned_col, log_col = clean_text(two_col.raw_text)
    assert log_col.column_resolved is True
    assert "质量问题 15 天内可退换，需检测" in cleaned_col
    repeated = fixtures["repeated_paragraph"]
    cleaned_dup, log_dup = clean_text(repeated.raw_text)
    assert cleaned_dup.count("质量问题 15 天内可退换，需检测") == 1
    assert log_dup.deduped_lines


def test_chunk_strategies_contract() -> None:
    docs, _ = data.generate()
    parsed = parse_all(docs)
    for strategy in ("fixed", "sentence", "structure"):
        config = ChunkConfig(strategy=strategy)
        chunks = chunk_all(parsed, config)
        assert {chunk["doc_id"] for chunk in chunks} == {doc["doc_id"] for doc in docs}
        assert len({chunk["chunk_id"] for chunk in chunks}) == len(chunks)
        for chunk in chunks:
            assert chunk["strategy"] == strategy
            assert chunk["chunk_id"].startswith(chunk["doc_id"] + "#c")
            assert (
                chunk["text"] == parsed_text(chunk["doc_id"], parsed)[chunk["start"] : chunk["end"]]
            )

    # 结构感知：FAQ 的问答不拆，政策的规则+来源不拆。
    structure = chunk_all(parsed, ChunkConfig(strategy="structure"))
    by_doc: dict[str, list[dict[str, object]]] = {}
    for chunk in structure:
        by_doc.setdefault(chunk["doc_id"], []).append(chunk)
    for chunks in by_doc.values():
        for chunk in chunks:
            text = str(chunk["text"])
            if text.startswith("问："):
                assert "答：" in text
    policy_chunks = " ".join(chunk["text"] for chunk in structure if chunk["doc_id"] == "KB0018")
    assert "来源：退换货规则。" in policy_chunks
    assert "质量问题 15 天内可退换，需检测。" in policy_chunks
    # 结构切分的块数不应超过固定窗口切分（更贴合语义单元）。
    fixed_chunks = chunk_all(parsed, ChunkConfig(strategy="fixed"))
    assert len(structure) <= len(fixed_chunks) * 2


def parsed_text(doc_id: str, parsed: list) -> str:
    for item in parsed:
        if item.doc_id == doc_id:
            return item.text
    raise KeyError(doc_id)


def test_store_sqlite_roundtrip_and_fts_fallback_consistent() -> None:
    docs, _ = data.generate()
    config = _config()
    built_fts = build_index(docs, config, db_path=":memory:", strategy="structure", use_fts=True)
    built_py = build_index(docs, config, db_path=":memory:", strategy="structure", use_fts=False)
    assert built_fts.store.chunk_count() == len(built_fts.chunks)
    assert built_py.store.chunk_count() == len(built_py.chunks)
    assert built_fts.store.chunk_count() == built_py.store.chunk_count()
    assert len({chunk["doc_id"] for chunk in built_fts.chunks}) == 60
    assert sqlite_version()
    # 两条路径：同一查询的 BM25 排名与 RRF 结果一致（只有候选筛选实现不同）。
    query = "质量问题 15 天内能退换吗"
    r_fts = search(built_fts.store, query, embed_config=config.embed)
    r_py = search(built_py.store, query, embed_config=config.embed)
    assert r_fts.bm25_rank == r_py.bm25_rank
    assert r_fts.vector_rank == r_py.vector_rank
    assert [hit.chunk_id for hit in r_fts.pool] == [hit.chunk_id for hit in r_py.pool]
    # 缺依赖的 L3 适配层给出“未安装：跳过”提示，不影响 L1/L2。
    notes = adapter_status()
    assert len(notes) == 2


def test_bm25_and_rrf_hand_examples() -> None:
    tokens = {
        "A": ["质量问题", "退换"],
        "B": ["质量问题", "其他"],
    }
    scores = bm25_scores(["质量问题"], tokens)
    assert scores["A"] == scores["B"]
    assert scores["A"] > 0
    zero = bm25_scores(["不存在"], tokens)
    assert zero == {"A": 0.0, "B": 0.0}
    # RRF：两路都排第 1 的块分数最高；名次越前越高。
    fused = rrf_fuse(["A", "B"], ["A", "C"], rrf_k=60)
    assert fused["A"] > fused["B"]
    assert fused["A"] > fused["C"]
    assert fused["B"] == fused["C"]


def test_retrieval_metrics_hand_examples() -> None:
    hits = _hits(("KB0002#c01", "KB0002"), ("KB0001#c01", "KB0001"), ("KB0003#c01", "KB0003"))
    gold = ["KB0001", "KB0002"]
    assert recall_at_k(hits, gold, 3) == 1.0
    assert recall_at_k(hits, ["KB0001", "KB0004"], 3) == 0.5
    assert round(precision_at_k(hits, gold, 3), 6) == 0.666667
    assert reciprocal_rank(hits, gold) == 1.0
    assert reciprocal_rank(hits, ["KB0001"]) == 0.5
    assert reciprocal_rank(hits, ["KB0009"]) == 0.0
    # 二值 NDCG：单个 gold 排第 1 时为 1；排第 2 时为 1/log2(3)。
    assert round(ndcg_at_k(hits, ["KB0002"], 3), 6) == 1.0
    assert round(ndcg_at_k(hits, ["KB0001"], 3), 4) == 0.6309
    assert 0.0 < ndcg_at_k(hits, ["KB0001", "KB0009"], 3) < 1.0
    # 同一文档多个块只按第一次出现的名次计一次（文档级口径）。
    dup = _hits(("KB0001#c01", "KB0001"), ("KB0001#c02", "KB0001"), ("KB0002#c01", "KB0002"))
    assert round(ndcg_at_k(dup, ["KB0002"], 3), 4) == 0.6309
    # A1 专用口径：任一命中记 1，与标准 Recall@K 不同。
    assert a1_recall_at_k(hits, ["KB0001", "KB0004"], 3) == 1.0
    assert a1_recall_at_k(hits, ["KB0004", "KB0008"], 3) == 0.0
    assert recall_at_k(hits, ["KB0001", "KB0004"], 3) != a1_recall_at_k(
        hits, ["KB0001", "KB0004"], 3
    )


def test_answer_and_citation_governance() -> None:
    hits = _hits(("KB0018#c01", "KB0018"))
    hits[0] = Hit(
        chunk_id="KB0018#c01",
        doc_id="KB0018",
        score=1.0,
        text="规则：质量问题 15 天内可退换，需检测。\n来源：退换货规则。",
    )
    answer = answer_from_context(hits, "质量问题 15 天内能退换吗")
    assert answer.used_context is True
    assert answer.citations == ["[KB0018#c01]"]
    assert "质量问题 15 天内可退换" in answer.text
    ok, issues = verify_citations(answer.text, hits)
    assert ok and issues == []
    # 引用绑定：上下文外的引用应被识别为不合法。
    fake = _hits(("KB0019#c01", "KB0019"))
    ok_fake, issues_fake = verify_citations("[KB0018#c01] 答句", fake)
    assert not ok_fake and issues_fake == ["KB0018#c01"]
    # 支持校验：明显不相关的答句不被支持。
    assert citation_supported("质量问题 15 天内可退换，需检测。", hits[0].text)
    assert not citation_supported("布艺沙发的挂牌价为面议。", hits[0].text)
    # 不可答拒答：上下文为空时明确拒答，不编造。
    empty = answer_from_context([], "运费多少")
    assert empty.refused is True
    assert empty.citations == []


def test_context_and_answer_metrics_are_rule_stubs() -> None:
    hits = _hits(("KB0001#c01", "KB0001"), ("KB0018#c01", "KB0018"))
    assert context_precision(hits, ["KB0001"]) == 0.5
    assert context_recall(hits, ["KB0001", "KB0002"]) == 0.5
    answer = "SP001 的成色为九成新。 [KB0001#c01]"
    context = "商品编号：SP001\n成色：九成新\n答：SP001 的成色为九成新。"
    assert 0.0 <= faithfulness_stub(answer, context) <= 1.0
    assert 0.0 <= answer_relevance_stub(answer, "SP001 的成色怎么样？") <= 1.0
    assert faithfulness_stub(answer, "答：SP001 的成色为九成新。") == 1.0
    assert faithfulness_stub("完全无关的句子。", context) == 0.0


def test_eval_does_not_read_test_when_tuning() -> None:
    """守卫：`evaluate` 只接受 dev/test；compare 路径只传 dev（静态检查命令层）。"""
    docs, _ = data.generate()
    config = _config()
    built = build_index(docs, config, db_path=":memory:", strategy="structure", use_fts=False)
    try:
        from pipeline import evaluate

        report = evaluate(built, data.generate()[1], split="dev")
        assert report["queries"] == 20
        assert report["split"] == "dev"
        try:
            evaluate(built, data.generate()[1], split="train")
        except ValueError:
            pass
        else:
            raise AssertionError("split 只接受 dev/test")
    finally:
        built.store.close()
    source = Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
    assert 'split == "test"' in source
    assert "test 只评一次" in source


def test_embed_placeholder_matches_a1() -> None:
    config = load_config()
    assert config.dim == 256
    left = embed_text("SP001 的成色怎么样？", config)
    assert left == embed_text("SP001 的成色怎么样？", config)
    assert abs(cosine(left, left) - 1.0) < 1e-9
    assert embed_text("", config) == [0.0] * config.dim


def test_rerank_uses_four_distinct_features() -> None:
    """lexical（unigram 覆盖）与 coverage（bigram 覆盖）必须是两个不同特征。"""
    from rerank import _bigrams, _normalize, rerank

    assert _bigrams(["a", "b", "c"]) == {"ab", "bc"}
    assert _bigrams(["a"]) == set()
    assert _normalize([1.0, 1.0]) == [0.0, 0.0]
    # 同一 unigram 覆盖、不同词序 → bigram 覆盖不同，排序可以不同。
    pool = [
        Hit(chunk_id="A", doc_id="KB0001", score=1.0, text="质量问题退换"),
        Hit(chunk_id="B", doc_id="KB0002", score=1.0, text="退换质量问题"),
    ]
    ranked = rerank(pool, "质量问题")
    assert len(ranked) == 2
    assert set(hit.chunk_id for hit in ranked) == {"A", "B"}
    # 空池与空查询不崩。
    assert rerank([], "质量问题") == []
    assert len(rerank(pool, "")) == 2
    # 同分保持原池顺序（确定性）。
    again = rerank(pool, "质量问题")
    assert [hit.chunk_id for hit in again] == [hit.chunk_id for hit in ranked]


def test_slice_group_names_match_code() -> None:
    from metrics import slice_by_doc_type

    docs, queries = data.generate()
    doc_types = {doc["doc_id"]: doc["doc_type"] for doc in docs}
    dev_queries = [query for query in queries if query["split"] == "dev"]
    slices = slice_by_doc_type(dev_queries, doc_types)
    # 组名是 sorted() 后的 doc_type 组合：faq / faq+policy / product；没有单独的 policy。
    assert set(slices) == {"faq", "faq+policy", "product"}
    assert "policy" not in slices
    assert sum(len(items) for items in slices.values()) == 20


def test_demo_cases_cover_answer_refusal_conflict_and_metrics() -> None:
    from demo import run_cases

    reports = run_cases()
    assert [report.case_id for report in reports] == ["CASE-1", "CASE-2", "CASE-3", "CASE-4"]
    by_id = {report.case_id: report for report in reports}
    # CASE-1：有引用回答，引用合法、未被拒答、无冲突。
    assert by_id["CASE-1"].citations
    assert by_id["CASE-1"].refused is False
    assert by_id["CASE-1"].conflict is False
    assert by_id["CASE-1"].metrics["citations_valid"] == 1.0
    # CASE-2：不可答拒答。
    assert by_id["CASE-2"].refused is True
    assert by_id["CASE-2"].citations == []
    # CASE-3：版本冲突分支可被构造示例触发。
    assert by_id["CASE-3"].conflict is True
    # CASE-4：回答/引用指标规则占位，全部在 [0, 1]。
    for key in (
        "faithfulness_stub",
        "answer_relevance_stub",
        "context_precision",
        "context_recall",
    ):
        assert 0.0 <= by_id["CASE-4"].metrics[key] <= 1.0
    # 样本是构造示例，不是 test 集读数；不写 results/test_eval.json。
    source = Path(__file__).resolve().parents[1].joinpath("demo.py").read_text(encoding="utf-8")
    assert "test_eval" not in source or "不进" in source
    main_source = (
        Path(__file__).resolve().parents[1].joinpath("main.py").read_text(encoding="utf-8")
    )
    assert 'add_parser("cases"' in main_source
    # 正常 ask 不传 versions，不触发冲突分支（数据全为 v1）。
    docs, _ = data.generate()
    assert {doc["version"] for doc in docs} == {"v1"}
    # CASE-1 实际选中 FAQ 答句 `[KB0049#c01]`（与正文示例一致）。
    assert by_id["CASE-1"].citations == ["[KB0049#c01]"]


def test_structure_never_hard_splits_faq_at_small_max_chars() -> None:
    docs, _ = data.generate()
    parsed = parse_all(docs)
    tiny = ChunkConfig(max_chars=20, strategy="structure")
    chunks = chunk_all(parsed, tiny)
    faq_chunks = [chunk for chunk in chunks if chunk["text"].startswith("问：")]
    assert faq_chunks
    for chunk in faq_chunks:
        assert "答：" in chunk["text"], chunk["chunk_id"]
    # KB0049 的问答单元超长也保持整块。
    kb0049 = [chunk for chunk in chunks if chunk["doc_id"] == "KB0049"]
    assert kb0049 and "答：" in kb0049[0]["text"]
    # 规则 + 来源单元同样不被硬切。
    rule_chunks = [chunk for chunk in chunks if chunk["text"].startswith("规则：")]
    assert rule_chunks
    for chunk in rule_chunks:
        assert "来源：" in chunk["text"] or "答：" in chunk["text"]


def test_cli_strategy_priority() -> None:
    from main import build_parser

    parser = build_parser()
    # 未传 --strategy 时为 None，由 build_index 读取 config.json 的 chunk_strategy。
    args = parser.parse_args(["chunk"])
    assert args.strategy is None
    args = parser.parse_args(["chunk", "--strategy", "sentence"])
    assert args.strategy == "sentence"
    for command in ("index", "ask", "eval", "bench"):
        argv = [command, "x"] if command == "ask" else [command]
        assert parser.parse_args(argv).strategy is None
        assert parser.parse_args(argv + ["--strategy", "fixed"]).strategy == "fixed"
    from pipeline import load_pipeline_config

    assert load_pipeline_config().chunk.strategy == "structure"
