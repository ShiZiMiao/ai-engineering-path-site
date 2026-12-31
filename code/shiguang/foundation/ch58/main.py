"""第 22 章审计器命令行入口。"""

from __future__ import annotations

import argparse
import logging

from archive import build_archive
from claims import run_claims
from common import ARCHIVE_DIR, PROJECTS, RESULTS_DIR, setup_logging
from cost import run_cost
from inventory import run_inventory
from quality import run_quality
from report import run_report

LOGGER = logging.getLogger("ch22")


def _ensure_archive() -> bool:
    if not (ARCHIVE_DIR / "summary.json").exists():
        LOGGER.error("archive/ 不存在；先跑 python main.py archive")
        return False
    return True


def _run_analyses() -> None:
    run_inventory()
    run_quality()
    run_cost()
    run_claims()


def _reports(project: str | None) -> None:
    targets = [project] if project else list(PROJECTS)
    for target in targets:
        path = run_report(target)
        LOGGER.info("report: %s", path.relative_to(RESULTS_DIR.parent))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 22 章实验档案审计器")
    parser.add_argument("--verbose", action="store_true", help="输出调试日志")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("archive", help="生成三份构造档案")
    sub.add_parser("inventory", help="证据链盘点")
    sub.add_parser("quality", help="五项数据质量检查")
    sub.add_parser("cost", help="成本归一")
    sub.add_parser("claims", help="结论强度分级")
    report_parser = sub.add_parser("report", help="生成一页报告骨架")
    report_parser.add_argument("--project", choices=PROJECTS, default=None)
    all_parser = sub.add_parser("all", help="全链：档案→盘点→质量→成本→结论→报告")
    all_parser.add_argument("--project", choices=PROJECTS, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    setup_logging(args.verbose)

    if args.command == "archive":
        summary = build_archive()
        LOGGER.info("archive: %s", summary["projects"])
        return 0

    if args.command == "all":
        summary = build_archive()
        LOGGER.info("archive: %s", summary["projects"])
        _run_analyses()
        _reports(args.project)
        return 0

    if not _ensure_archive():
        return 1

    if args.command == "inventory":
        manifest = run_inventory()
        LOGGER.info("manifest: %s", [item["project"] for item in manifest["projects"]])
    elif args.command == "quality":
        payload = run_quality()
        LOGGER.info("quality: %s", [item["project"] for item in payload["projects"]])
    elif args.command == "cost":
        payload = run_cost()
        LOGGER.info("cost rows: %s", len(payload["rows"]))
    elif args.command == "claims":
        payload = run_claims()
        LOGGER.info("claims: %s", [item["project"] for item in payload["projects"]])
    elif args.command == "report":
        _run_analyses()
        _reports(args.project)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
