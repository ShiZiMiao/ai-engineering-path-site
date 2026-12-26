"""A2 工程化 RAG：命令行入口。

用法：
  python main.py data
  python main.py parse
  python main.py chunk --strategy structure
  python main.py index
  python main.py ask "SP004 的成色怎么样？"
  python main.py eval --split dev
  python main.py compare --split dev
  python main.py bench
  python main.py cases   # 回答/引用指标与治理的构造示例（规则占位，不进 test 结果表）
"""

from __future__ import annotations

import argparse
import json
import logging
from chunk import STRATEGIES
from pathlib import Path

from bench import run_bench
from data import load_docs, load_queries, write_dataset
from demo import run_cases
from parse import build_fixtures, check_conditions, clean_text
from pipeline import (
    ask,
    build_index,
    evaluate,
    load_pipeline_config,
    store_status,
)
from store import adapter_status

RESULT_DIR = Path(__file__).with_name("results")
TEST_RESULT_PATH = RESULT_DIR / "test_eval.json"


def _setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def cmd_data(args: argparse.Namespace) -> int:
    summary = write_dataset()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def cmd_parse(args: argparse.Namespace) -> int:
    docs = load_docs()
    fixtures = build_fixtures(docs)
    print(f"fixtures={len(fixtures)}（测试夹具，由 KB 正文派生，不是新增 KB 数据）")
    for fixture in fixtures:
        cleaned, log = clean_text(fixture.raw_text)
        missing = check_conditions(cleaned, fixture.must_keep)
        print(f"[{fixture.fixture_id}] kind={fixture.kind} doc={fixture.doc_id}")
        print(f"  removed_lines={list(log.removed_lines)}")
        print(f"  deduped_lines={list(log.deduped_lines)}")
        print(f"  merged_rows={list(log.merged_rows)}")
        print(f"  column_resolved={log.column_resolved}")
        print(f"  conditions_kept={not missing} missing={missing}")
    return 0


def _resolve_strategy(args: argparse.Namespace) -> str | None:
    """命令行 --strategy 优先；未传时返回 None，由 build_index 读取 config.json 的 chunk_strategy。"""
    value = getattr(args, "strategy", None)
    return str(value) if value else None


def cmd_chunk(args: argparse.Namespace) -> int:
    docs = load_docs()
    config = load_pipeline_config()
    built = build_index(docs, config, strategy=_resolve_strategy(args))
    lengths = [len(chunk["text"]) for chunk in built.chunks]
    docs_with_chunks = len({chunk["doc_id"] for chunk in built.chunks})
    print(
        f"strategy={built.strategy} docs={docs_with_chunks} "
        f"chunks={len(built.chunks)} avg_len={sum(lengths) / len(lengths):.1f} "
        f"min_len={min(lengths)} max_len={max(lengths)}"
    )
    status = store_status(built.store)
    print(
        f"sqlite_version={status['sqlite_version']} fts5_available={status['fts5_available']} using_fts5={status['using_fts5']}"
    )
    built.store.close()
    return 0


def cmd_index(args: argparse.Namespace) -> int:
    docs = load_docs()
    config = load_pipeline_config()
    built = build_index(docs, config, strategy=_resolve_strategy(args))
    status = store_status(built.store)
    print(json.dumps(status, ensure_ascii=False, indent=2))
    print(f"strategy={built.strategy} db={built.store.db_path}")
    built.store.close()
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    docs = load_docs()
    queries = load_queries()
    config = load_pipeline_config()
    built = build_index(docs, config, strategy=_resolve_strategy(args))
    result = ask(built, args.query)
    print(f"query: {args.query}")
    print("bm25_rank:")
    for rank, (chunk_id, score) in enumerate(result.search.bm25_rank[: config.top_k], start=1):
        print(f"  {rank}. {chunk_id} bm25={score:.4f}")
    print("vector_rank:")
    for rank, (chunk_id, score) in enumerate(result.search.vector_rank[: config.top_k], start=1):
        print(f"  {rank}. {chunk_id} cosine={score:.4f}")
    print(f"top-{config.top_k}（重排后）:")
    gold_lists = [q["gold_doc_ids"] for q in queries if q["query"] == args.query]
    gold = gold_lists[0] if gold_lists else []
    for rank, hit in enumerate(result.context_hits, start=1):
        gold_mark = "n/a" if not gold else str(hit.doc_id in gold)
        source = result.search.source.get(hit.chunk_id, (None, None))
        print(
            f"  {rank}. {hit.chunk_id} score={hit.score:.4f} gold={gold_mark} "
            f"rrf=({source[0]},{source[1]}) <bm25,vec>"
        )
    print("context:")
    for line in result.context.splitlines():
        print(f"  {line}")
    print(f"answer: {result.answer.text}")
    print(f"citations: {result.answer.citations}")
    print(f"refused={result.answer.refused} conflict={result.answer.conflict}")
    print(f"timings_ms={result.timings_ms}")
    print("adapters:", "; ".join(adapter_status()))
    built.store.close()
    return 0


def cmd_cases(args: argparse.Namespace) -> int:
    """回答/引用指标与治理的构造示例（规则占位，不进 test 结果表）。"""
    for report in run_cases():
        print(f"[{report.case_id}] {report.title}")
        print(f"  query: {report.query}")
        print(f"  answer: {report.answer}")
        print(f"  citations: {report.citations}")
        print(f"  refused={report.refused} conflict={report.conflict}")
        if report.metrics:
            print(f"  metrics: {json.dumps(report.metrics, ensure_ascii=False)}")
        if report.note:
            print(f"  note: {report.note}")
    print("（构造示例/规则占位，不是 LLM-as-judge；不进 results/test_eval.json，不合成单一总分）")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    docs = load_docs()
    queries = load_queries()
    config = load_pipeline_config()
    built = build_index(docs, config, strategy=_resolve_strategy(args))
    report = evaluate(built, queries, split=args.split)
    summary = report["summary"]
    k = report["top_k"]
    print(
        f"split={args.split} queries={report['queries']} strategy={report['strategy']} top_k={k} "
        f"recall@{k}={summary['recall_at_k']} precision@{k}={summary['precision_at_k']} "
        f"mrr={summary['mrr']} ndcg@{k}={summary['ndcg_at_k']} "
        f"a1_recall@{k}={summary['a1_recall_at_k']}"
    )
    for key, slice_summary in report["slices"].items():
        print(
            f"  slice={key} queries={slice_summary['queries']} recall@{k}={slice_summary['recall_at_k']} "
            f"mrr={slice_summary['mrr']} ndcg@{k}={slice_summary['ndcg_at_k']}"
        )
    for row in report["rows"]:
        print(
            f"  {row['query_id']} recall@{k}={row['recall_at_k']} mrr={row['mrr']} "
            f"ndcg@{k}={row['ndcg_at_k']} a1={row['a1_recall_at_k']} "
            f"top={row['top_doc_ids']} gold={row['gold_doc_ids']} q={row['query']}"
        )
    if args.split == "test":
        RESULT_DIR.mkdir(parents=True, exist_ok=True)
        TEST_RESULT_PATH.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"test 结果已写入 {TEST_RESULT_PATH}（test 只评一次，不回调用参数）")
    built.store.close()
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    """dev 上对照切分策略与重排开关；不碰 test。"""
    docs = load_docs()
    queries = load_queries()
    config = load_pipeline_config()
    print("compare（只动 dev；test 不参与）")
    for strategy in STRATEGIES:
        built = build_index(docs, config, strategy=strategy)
        for rerank_enabled in (False, True):
            report = evaluate(built, queries, split="dev", rerank_enabled=rerank_enabled)
            s = report["summary"]
            lengths = [len(chunk["text"]) for chunk in built.chunks]
            k = report["top_k"]
            print(
                f"strategy={strategy} rerank={rerank_enabled} chunks={len(built.chunks)} "
                f"avg_len={sum(lengths) / len(lengths):.1f} recall@{k}={s['recall_at_k']} "
                f"precision@{k}={s['precision_at_k']} mrr={s['mrr']} ndcg@{k}={s['ndcg_at_k']} "
                f"a1_recall@{k}={s['a1_recall_at_k']}"
            )
        built.store.close()
    return 0


def cmd_bench(args: argparse.Namespace) -> int:
    docs = load_docs()
    queries = load_queries()
    config = load_pipeline_config()
    built = build_index(docs, config, strategy=_resolve_strategy(args))
    dev_queries = [query["query"] for query in queries if query["split"] == "dev"]
    report = run_bench(built, dev_queries, repeats=args.repeats)
    print(
        json.dumps(
            {
                "repeats": report.repeats,
                "latency_ms": report.latency_ms,
                "throughput_qps": report.throughput_qps,
                "cost_formula": report.cost_formula,
                "cost_example": report.cost_example,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print("（本机读数：依赖机器与数据规模；不跨机器比较，不预填）")
    built.store.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A2 RAG 工程化")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("data", help="生成 60 篇知识库文档、30 条查询与 summary.json")

    sub.add_parser("parse", help="跑结构夹具清洗与条件保留检查")

    chunk_parser = sub.add_parser(
        "chunk", help="按策略切分并写入 SQLite（默认读 config.json 的 chunk_strategy）"
    )
    chunk_parser.add_argument("--strategy", choices=STRATEGIES, default=None)

    index_parser = sub.add_parser("index", help="建 SQLite 索引并打印存储状态")
    index_parser.add_argument("--strategy", choices=STRATEGIES, default=None)

    ask_parser = sub.add_parser("ask", help="对一条查询跑工程化闭环")
    ask_parser.add_argument("query", help="自然语言查询")
    ask_parser.add_argument("--strategy", choices=STRATEGIES, default=None)

    eval_parser = sub.add_parser("eval", help="跑检索评测（dev 或 test）")
    eval_parser.add_argument("--split", choices=("dev", "test"), default="dev")
    eval_parser.add_argument("--strategy", choices=STRATEGIES, default=None)

    compare_parser = sub.add_parser("compare", help="dev 上对照切分策略与重排开关")
    compare_parser.add_argument("--split", choices=("dev",), default="dev")

    bench_parser = sub.add_parser("bench", help="本机延迟、吞吐与成本公式算例")
    bench_parser.add_argument("--repeats", type=int, default=3)
    bench_parser.add_argument("--strategy", choices=STRATEGIES, default=None)

    sub.add_parser("cases", help="回答/引用指标与治理的构造示例（规则占位）")

    return parser


def main(argv: list[str] | None = None) -> int:
    _setup_logging()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "data":
        return cmd_data(args)
    if args.command == "parse":
        return cmd_parse(args)
    if args.command == "chunk":
        return cmd_chunk(args)
    if args.command == "index":
        return cmd_index(args)
    if args.command == "ask":
        return cmd_ask(args)
    if args.command == "eval":
        return cmd_eval(args)
    if args.command == "compare":
        return cmd_compare(args)
    if args.command == "bench":
        return cmd_bench(args)
    if args.command == "cases":
        return cmd_cases(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
