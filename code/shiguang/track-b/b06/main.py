"""b06 命令行入口：understanding / index / rank / ltr / check。

合成夹具，不是数据集；不用于业务读数、不进入案例圣经。
退出码：0 成功；1 check 发现失败；2 参数/输入错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from bm25 import BM25Index  # noqa: E402
from data import GEN_SEED, generate  # noqa: E402
from inverted_index import candidate_doc_indices, postings_for  # noqa: E402
from ltr import build_features, evaluate_ltr, ranked_docs  # noqa: E402
from metrics import ranking_summary  # noqa: E402
from query import tokenize, understand  # noqa: E402

DEFAULT_OUT = BASE / "out"
DATA_NOTE = "合成夹具，不是数据集；只作本机复跑，不用于业务读数、不进入案例圣经"
SAMPLE_QUERIES = ("MQ001", "MQ002", "MQ004", "MQ005", "MQ015")


def _write_json(payload: dict[str, Any], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _emit(payload: dict[str, Any], out: str | None) -> None:
    """始终向终端打印 JSON；指定了 out 时同时写入文件。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if out:
        _write_json(payload, out)


def _bm25_rankings(
    data: Any, bm25: BM25Index, queries: list[dict[str, Any]], use_understanding: bool
) -> dict[str, list[str]]:
    doc_ids = [str(doc["doc_id"]) for doc in data.docs]
    rankings: dict[str, list[str]] = {}
    for query in queries:
        tokens = understand(query["raw"])["expanded_tokens"] if use_understanding else tokenize(query["raw"])
        scores = bm25.scores(tokens)
        rankings[query["query_id"]] = ranked_docs(scores, doc_ids)
    return rankings


def cmd_understanding(args: argparse.Namespace) -> int:
    data = generate()
    by_id = {str(query["query_id"]): query for query in data.queries}
    examples = []
    for query_id in SAMPLE_QUERIES:
        query = by_id[query_id]
        info = understand(query["raw"])
        examples.append(
            {
                "query_id": query_id,
                "raw": info["raw"],
                "normalized": info["normalized"],
                "corrected": info["corrected"],
                "tokens": info["tokens"],
                "expanded_tokens": info["expanded_tokens"],
                "corrections": info["corrections"],
                "expansions": info["expansions"],
            }
        )
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "规则版查询理解：归一化 → 拼写纠错 → 分词/切词 → 同义词/别名扩展",
        "n_queries": len(data.queries),
        "examples": examples,
    }
    _emit(payload, args.out)
    return 0


def cmd_index(args: argparse.Namespace) -> int:
    data = generate()
    bm25 = BM25Index(data.docs)
    sample_query = next(query for query in data.queries if query["query_id"] == "MQ001")
    tokens = understand(sample_query["raw"])["expanded_tokens"]
    postings = postings_for(bm25.index, tokens[0]) if tokens else []
    candidates = candidate_doc_indices(bm25.index, tokens)
    top = bm25.search_tokens(tokens, k=args.k)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "倒排索引（词项→postings）与 BM25 召回",
        "n_docs": bm25.n_docs,
        "n_terms": len(bm25.postings),
        "avgdl": round(bm25.avgdl, 4),
        "k1": bm25.k1,
        "b": bm25.b,
        "sample_query": {"query_id": sample_query["query_id"], "raw": sample_query["raw"], "tokens": tokens},
        "sample_first_term": tokens[0] if tokens else "",
        "sample_postings_count": len(postings),
        "candidate_count": len(candidates),
        "top_k": [{"doc_id": bm25.doc_ids[doc_idx], "bm25": round(score, 6)} for doc_idx, score in top],
    }
    _emit(payload, args.out)
    return 0


def cmd_rank(args: argparse.Namespace) -> int:
    data = generate()
    bm25 = BM25Index(data.docs)
    eval_queries = [query for query in data.queries if query["split"] == "eval"]
    before = _bm25_rankings(data, bm25, eval_queries, use_understanding=False)
    after = _bm25_rankings(data, bm25, eval_queries, use_understanding=True)
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "BM25 仅排序：查询理解前（仅切词）vs 查询理解后（纠错+扩展）在 eval 查询上的 NDCG@K/MRR",
        "k": args.k,
        "before_understanding": ranking_summary(before, data.relevance, k=args.k),
        "after_understanding": ranking_summary(after, data.relevance, k=args.k),
    }
    _emit(payload, args.out)
    return 0


def cmd_ltr(args: argparse.Namespace) -> int:
    data = generate()
    results = [asdict(row) for row in evaluate_ltr(data, k=args.k)]
    payload = {
        "note": DATA_NOTE,
        "seed": GEN_SEED,
        "experiment": "BM25 仅排序 vs Pointwise/Pairwise/Listwise/LambdaMART（train 查询点击日志训练，eval 查询评估）",
        "k": args.k,
        "eval_queries": sum(1 for query in data.queries if query["split"] == "eval"),
        "train_queries": sum(1 for query in data.queries if query["split"] == "train"),
        "results": results,
    }
    _emit(payload, args.out)
    return 0


def _examined_rate(rows: list[dict[str, Any]], early: bool) -> float:
    """前 3 位 / 后 3 位的 examined 比例，用于核对位置衰减。"""
    group = [row for row in rows if (row["position"] <= 3 if early else row["position"] >= 8)]
    return sum(int(row["examined"]) for row in group) / len(group) if group else 0.0


def cmd_check(args: argparse.Namespace) -> int:
    data = generate()
    again = generate()
    bm25 = BM25Index(data.docs)
    query = data.queries[0]
    info = understand(query["raw"])
    features = build_features(data, data.docs, query, bm25)
    train_ids = {q["query_id"] for q in data.queries if q["split"] == "train"}
    eval_ids = {q["query_id"] for q in data.queries if q["split"] == "eval"}
    ltr_results = evaluate_ltr(data, k=args.k)
    checks = {
        "reproducible": data.docs == again.docs and data.queries == again.queries and data.click_log == again.click_log,
        "has_docs_queries_clicks": bool(data.docs) and bool(data.queries) and bool(data.click_log),
        "id_prefix_ok": all(str(row["doc_id"]).startswith("MD") for row in data.docs)
        and all(str(row["query_id"]).startswith("MQ") for row in data.queries)
        and all(str(row["exposure_id"]).startswith("ME") for row in data.click_log),
        "query_split_disjoint": not (train_ids & eval_ids) and bool(train_ids) and bool(eval_ids),
        "understanding_runs": bool(info["tokens"]) and isinstance(info["expanded_tokens"], list),
        "inverted_index_consistent": all(
            set(bm25.postings[token].keys()) == {idx for idx, tf in postings_for(bm25.index, token) if tf > 0}
            for token in list(bm25.postings)[:10]
        ),
        "bm25_deterministic": bm25.scores(info["expanded_tokens"])
        == BM25Index(data.docs).scores(info["expanded_tokens"]),
        "bm25_has_positive_hits": any(score > 0 for score in bm25.scores(info["expanded_tokens"])),
        "features_shape_ok": features.shape == (len(data.docs), 7),
        "click_log_examines_decay": all(row["position"] >= 1 for row in data.click_log)
        and any(row["clicked"] == 1 for row in data.click_log)
        and _examined_rate(data.click_log, early=True) > _examined_rate(data.click_log, early=False),
        "ltr_methods_present": [row.method for row in ltr_results]
        == ["bm25_only", "pointwise", "pairwise", "listwise", "lambdamart"],
        "ltr_metrics_present": all(row.ndcg_at_k is not None for row in ltr_results),
    }
    payload = {"note": DATA_NOTE, "status": "pass" if all(checks.values()) else "fail", "checks": checks}
    _emit(payload, args.out)
    return 0 if payload["status"] == "pass" else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="B6 搜索算法最小演示（合成夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    u_p = sub.add_parser("understanding", help="规则版查询理解示例")
    u_p.add_argument("--out", default=str(DEFAULT_OUT / "understanding.json"))
    u_p.set_defaults(func=cmd_understanding, k=10)

    i_p = sub.add_parser("index", help="倒排索引与 BM25 召回示例")
    i_p.add_argument("--k", type=int, default=10)
    i_p.add_argument("--out", default=str(DEFAULT_OUT / "index.json"))
    i_p.set_defaults(func=cmd_index)

    r_p = sub.add_parser("rank", help="BM25 仅排序（查询理解前/后）的 NDCG@K/MRR")
    r_p.add_argument("--k", type=int, default=10)
    r_p.add_argument("--out", default=str(DEFAULT_OUT / "rank.json"))
    r_p.set_defaults(func=cmd_rank)

    l_p = sub.add_parser("ltr", help="Pointwise/Pairwise/Listwise/LambdaMART 与 BM25 对照")
    l_p.add_argument("--k", type=int, default=10)
    l_p.add_argument("--out", default=str(DEFAULT_OUT / "ltr.json"))
    l_p.set_defaults(func=cmd_ltr)

    c_p = sub.add_parser("check", help="自检：可复现、ID 前缀、索引与 BM25、LTR 链路")
    c_p.add_argument("--k", type=int, default=10)
    c_p.add_argument("--out", default=None)
    c_p.set_defaults(func=cmd_check)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ValueError, KeyError, FileNotFoundError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
