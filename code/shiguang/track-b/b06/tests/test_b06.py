"""b06 软件测试：合成搜索夹具、查询理解、倒排索引、BM25、LTR、指标、CLI 与边界。

夹具是运行时生成的合成夹具，不是数据集；不用于业务读数/不进入案例圣经。
模型测试只用极小规模验证链路、确定性与无泄漏，不对效果下结论。
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

import bm25  # noqa: E402
import data  # noqa: E402
import inverted_index  # noqa: E402
import ltr  # noqa: E402
import main as b06_main  # noqa: E402
import metrics  # noqa: E402
import query  # noqa: E402


def test_data_reproducible_and_prefixed():
    first = data.generate()
    second = data.generate()
    assert first.docs == second.docs
    assert first.queries == second.queries
    assert first.relevance == second.relevance
    assert first.click_log == second.click_log
    assert all(row["doc_id"].startswith("MD") for row in first.docs)
    assert all(row["query_id"].startswith("MQ") for row in first.queries)
    assert all(row["exposure_id"].startswith("ME") for row in first.click_log)


def test_data_has_no_registered_prefixes():
    demo = data.generate()
    ids = [row["doc_id"] for row in demo.docs] + [row["query_id"] for row in demo.queries]
    ids += [row["exposure_id"] for row in demo.click_log]
    for prefix in ("BU0", "BI0", "LE0", "KB0", "RQ0", "KB", "RQ", "EV", "PR", "IP"):
        assert not any(value.startswith(prefix) for value in ids)


def test_relevance_grades_and_split_disjoint():
    demo = data.generate()
    grades = set(demo.relevance.values())
    assert grades == {0, 1, 2}
    train_ids = {q["query_id"] for q in demo.queries if q["split"] == "train"}
    eval_ids = {q["query_id"] for q in demo.queries if q["split"] == "eval"}
    assert train_ids and eval_ids
    assert not (train_ids & eval_ids)
    assert len(train_ids) == 20


def test_click_log_generation_does_not_read_relevance(monkeypatch):
    baseline = data.generate()
    monkeypatch.setattr(data, "_relevance", lambda query, doc: 0)
    patched = data.generate()
    assert patched.click_log == baseline.click_log
    assert all(value == 0 for value in patched.relevance.values())


def test_bm25_idf_formula():
    first = bm25.BM25Index(data.generate().docs)
    tokens = query.understand("九成新 机械键盘 青轴")["expanded_tokens"]
    top_token = next(token for token in tokens if token in first.postings)
    df = len(first.postings[top_token])
    expected = math.log((first.n_docs - df + 0.5) / (df + 0.5) + 1.0)
    assert abs(first.idf(top_token) - expected) < 1e-12


def test_click_log_positions_and_clicks():
    demo = data.generate()
    for row in demo.click_log:
        assert 1 <= row["position"] <= data.N_EXPOSURES_PER_QUERY
        assert row["clicked"] in (0, 1)
        if row["clicked"] == 1:
            assert row["examined"] == 1
    assert any(row["clicked"] == 1 for row in demo.click_log)
    assert any(row["clicked"] == 0 for row in demo.click_log)


def test_query_understanding_normalize_correct_and_expand():
    info = query.understand("  九成新 机械键盘 青轴  ")
    assert info["normalized"] == "九成新 机械键盘 青轴"
    assert "九成" in info["tokens"] and "键盘" in info["tokens"]

    corrected = query.understand("机戒键盘 青轴")
    assert corrected["corrected"].startswith("机械键盘")
    assert corrected["corrections"] == [{"from": "机戒", "to": "机械"}]

    expanded = query.understand("iphone 充电器")
    assert "iphone" in expanded["tokens"]
    assert "苹果" in expanded["expanded_tokens"]
    assert len(expanded["expanded_tokens"]) >= len(expanded["tokens"])


def test_inverted_index_postings_and_candidates():
    demo = data.generate()
    index = inverted_index.build_inverted_index(demo.docs)
    assert index.n_docs == len(demo.docs)
    assert index.avgdl > 0
    for token in list(index.postings)[:20]:
        postings = inverted_index.postings_for(index, token)
        assert postings == sorted(postings)
        assert all(tf > 0 for _, tf in postings)
        assert set(idx for idx, _ in postings) == set(index.postings[token].keys())
    tokens = query.tokenize("机械键盘")
    candidates = inverted_index.candidate_doc_indices(index, tokens)
    assert candidates
    assert candidates <= set(range(len(demo.docs)))
    assert inverted_index.postings_for(index, "不存在的词") == []


def test_bm25_deterministic_and_scores_relevant_higher():
    demo = data.generate()
    first = bm25.BM25Index(demo.docs)
    second = bm25.BM25Index(demo.docs)
    tokens = query.understand("九成新 机械键盘 青轴")["expanded_tokens"]
    assert first.scores(tokens) == second.scores(tokens)
    top = first.search_tokens(tokens, k=5)
    assert top
    assert all(score > 0 for _, score in top)
    top_doc = demo.docs[top[0][0]]
    assert top_doc["topic"] == "机械键盘"


def test_features_have_no_label_leakage():
    demo = data.generate()
    bm25_index = bm25.BM25Index(demo.docs)
    q = demo.queries[0]
    features_a = ltr.build_features(demo, demo.docs, q, bm25_index)
    blank = data.SearchData(docs=demo.docs, queries=demo.queries, relevance={}, click_log=[])
    features_b = ltr.build_features(blank, demo.docs, q, bm25_index)
    assert features_a.shape == (len(demo.docs), len(ltr.FEATURE_NAMES))
    assert (features_a == features_b).all()


def test_ranking_summary_uses_common_package_and_orders():
    relevance = {("Q1", "D1"): 2, ("Q1", "D2"): 0}
    good = metrics.ranking_summary({"Q1": ["D1", "D2"]}, relevance, k=2)
    bad = metrics.ranking_summary({"Q1": ["D2", "D1"]}, relevance, k=2)
    assert good["ndcg_at_k"] == 1.0
    assert bad["ndcg_at_k"] < good["ndcg_at_k"]
    assert good["mrr"] == 1.0
    assert bad["mrr"] == 0.5


def test_ltr_methods_run_and_are_deterministic():
    demo = data.generate()
    first = ltr.evaluate_ltr(demo, k=10)
    second = ltr.evaluate_ltr(demo, k=10)
    assert [row.method for row in first] == ["bm25_only", "pointwise", "pairwise", "listwise", "lambdamart"]
    assert all(row.ndcg_at_k is not None and 0.0 <= row.ndcg_at_k <= 1.0 for row in first)
    assert [(row.method, row.ndcg_at_k, row.mrr) for row in first] == [
        (row.method, row.ndcg_at_k, row.mrr) for row in second
    ]


def test_bm25_rank_understanding_before_after():
    demo = data.generate()
    index = bm25.BM25Index(demo.docs)
    eval_queries = [q for q in demo.queries if q["split"] == "eval"]
    rankings = {}
    for q in eval_queries:
        rankings[q["query_id"]] = ltr.bm25_ranked(demo, demo.docs, q, index)
    summary = metrics.ranking_summary(rankings, demo.relevance, k=10)
    assert summary["queries"] == len(eval_queries)
    assert summary["ndcg_at_k"] is not None


def test_cli_check_passes(capsys):
    code = b06_main.main(["check"])
    captured = capsys.readouterr()
    assert code == 0
    assert '"status": "pass"' in captured.out
    assert "不是数据集" in captured.out


def test_fixture_declaration_and_no_network_imports():
    for name in ("data.py", "query.py", "inverted_index.py", "bm25.py", "ltr.py", "metrics.py"):
        text = (BASE / name).read_text(encoding="utf-8")
        assert "不是数据集" in text
    sources = "\n".join(
        (BASE / name).read_text(encoding="utf-8")
        for name in ("data.py", "query.py", "inverted_index.py", "bm25.py", "ltr.py", "metrics.py", "main.py")
    )
    for banned in ("requests", "urllib.request", "http.client", "socket", "elasticsearch", "opensearch", "faiss"):
        assert f"import {banned}" not in sources
        assert f"from {banned}" not in sources


def test_no_banned_terms_in_sources():
    sources = "\n".join(
        (BASE / name).read_text(encoding="utf-8")
        for name in ("data.py", "query.py", "inverted_index.py", "bm25.py", "ltr.py", "metrics.py", "main.py")
    )
    for term in ("显然", "易得", "众所周知", "模型回归评测"):
        assert term not in sources
