"""A1 RAG 最小闭环：命令行入口。

用法：
  python main.py data
  python main.py ask "SP004 的成色怎么样？"
  python main.py eval --split dev
  python main.py eval --split test
  python main.py badcases
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from badcases import run_badcases
from data import load_docs, load_queries, write_dataset
from pipeline import ask, build_rag_index, load_pipeline_config, run_eval

RESULT_DIR = Path(__file__).with_name("results")
TEST_RESULT_PATH = RESULT_DIR / "test_eval.json"


def _setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def cmd_data(args: argparse.Namespace) -> int:
    summary = write_dataset()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    docs = load_docs()
    queries = load_queries()
    config = load_pipeline_config()
    index = build_rag_index(docs, config)
    result = ask(index, args.query)
    print(f"query: {args.query}")
    print(f"top-{config.top_k}:")
    docs_gold = [q["gold_doc_ids"] for q in queries if q["query"] == args.query]
    gold = docs_gold[0] if docs_gold else []
    for rank, hit in enumerate(result.hits, start=1):
        gold_mark = "n/a" if not gold else str(hit.doc_id in gold)
        print(f"  {rank}. {hit.chunk_id} score={hit.score:.4f} gold={gold_mark}")
    print("context:")
    for line in result.context.splitlines():
        print(f"  {line}")
    print(f"answer: {result.answer.text}")
    print(f"citations: {result.answer.citations}")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    docs = load_docs()
    queries = load_queries()
    config = load_pipeline_config()
    index = build_rag_index(docs, config)
    report = run_eval(index, queries, split=args.split)
    k = report["top_k"]
    print(
        f"split={args.split} queries={report['queries']} top_k={k} "
        f"recall@{k}={report['recall_at_k']} mrr={report['mrr']}"
    )
    for row in report["rows"]:
        print(
            f"  {row['query_id']} recall@{k}={row['recall_at_k']} "
            f"rr={row['reciprocal_rank']:.4f} top={row['top_doc_ids']} "
            f"gold={row['gold_doc_ids']} q={row['query']}"
        )
    if args.split == "test":
        RESULT_DIR.mkdir(parents=True, exist_ok=True)
        TEST_RESULT_PATH.write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"test 结果已写入 {TEST_RESULT_PATH}（test 只评一次，不回调用参数）")
    return 0


def cmd_badcases(args: argparse.Namespace) -> int:
    reports = run_badcases()
    for report in reports:
        print(f"[{report.case_id}] {report.title}")
        print(f"  earliest_break: {report.earliest_break}")
        print(f"  query: {report.query}")
        print(f"  symptom: {report.symptom}")
        print(f"  evidence: {report.evidence}")
        print(f"  fix: {report.fix_direction}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A1 RAG 基础与最小闭环")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("data", help="生成 60 篇知识库文档、30 条查询与 summary.json")

    ask_parser = sub.add_parser("ask", help="对一条查询跑最小闭环")
    ask_parser.add_argument("query", help="自然语言查询")

    eval_parser = sub.add_parser("eval", help="跑检索读数（dev 或 test）")
    eval_parser.add_argument("--split", choices=("dev", "test"), default="dev")

    sub.add_parser("badcases", help="跑 4 个构造 badcase 的链路归因")

    return parser


def main(argv: list[str] | None = None) -> int:
    _setup_logging()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "data":
        return cmd_data(args)
    if args.command == "ask":
        return cmd_ask(args)
    if args.command == "eval":
        return cmd_eval(args)
    if args.command == "badcases":
        return cmd_badcases(args)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
