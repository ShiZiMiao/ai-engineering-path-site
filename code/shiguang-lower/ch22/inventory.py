"""证据链盘点：数据卡/配置/运行记录/指标/claim 是否齐全。"""

from __future__ import annotations

import re
from pathlib import Path

from common import ARCHIVE_DIR, PROJECTS, RESULTS_DIR, read_csv, read_json, write_json

REQUIRED_RUN_FIELDS = ("run_id", "command", "seed", "config", "environment")
REQUIRED_DATA_CARD = ("来源", "许可", "规模", "切分", "seed", "偏差")
REQUIRED_MODEL_CARD = ("用途", "限制", "评测", "许可")
REQUIRED_FILES = (
    "DATA_CARD.md",
    "MODEL_CARD.md",
    "RUNS.md",
    "run.json",
    "config.json",
    "claims.json",
    "cost.json",
)


def _headings(path: Path) -> set[str]:
    if not path.exists():
        return set()
    text = path.read_text(encoding="utf-8")
    return {match.strip() for match in re.findall(r"^##\s+(.+)$", text, flags=re.MULTILINE)}


def _has_test(project_dir: Path) -> bool:
    csv_path = project_dir / "metrics.csv"
    if csv_path.exists():
        return any(row.get("split") == "test" for row in read_csv(csv_path))
    json_path = project_dir / "metrics.json"
    if json_path.exists():
        payload = read_json(json_path)
        if payload.get("split") == "test":
            return True
        routes = payload.get("routes", [])
        return any(route.get("split") == "test" for route in routes)
    return False


def check_project(project_dir: Path) -> dict:
    """返回一个项目的 present/missing/incomplete 清单。"""
    present: list[str] = []
    missing: list[str] = []
    incomplete: list[str] = []

    for name in REQUIRED_FILES:
        path = project_dir / name
        if path.exists():
            present.append(name)
        else:
            missing.append(name)

    for name in ("metrics.csv", "metrics.json"):
        if (project_dir / name).exists():
            present.append(name)

    data_card = _headings(project_dir / "DATA_CARD.md")
    for section in REQUIRED_DATA_CARD:
        if section not in data_card:
            incomplete.append(f"DATA_CARD.md#{section}")

    model_card = _headings(project_dir / "MODEL_CARD.md")
    for section in REQUIRED_MODEL_CARD:
        if section not in model_card:
            incomplete.append(f"MODEL_CARD.md#{section}")

    run_path = project_dir / "run.json"
    run: dict = {}
    if run_path.exists():
        run = read_json(run_path)
        for field in REQUIRED_RUN_FIELDS:
            value = run.get(field)
            if value in (None, ""):
                incomplete.append(f"run.json#{field}")
        config = run.get("config")
        if config and not (project_dir / str(config)).exists():
            incomplete.append(f"run.json#config:{config}")
    else:
        missing.append("run.json")

    if not _has_test(project_dir):
        missing.append("metrics#test")

    claims_path = project_dir / "claims.json"
    if claims_path.exists():
        claims = read_json(claims_path).get("claims", [])
        for claim in claims:
            claim_id = claim.get("claim_id")
            for source in claim.get("source_files", []):
                if not (project_dir / source).exists():
                    missing.append(f"{claim_id}:{source}")
            for required in ("DATA_CARD.md", "MODEL_CARD.md", "run.json"):
                if not (project_dir / required).exists():
                    missing.append(f"{claim_id}:{required}")
            config = run.get("config")
            if config and not (project_dir / str(config)).exists():
                missing.append(f"{claim_id}:{config}")
            metric_file = claim.get("metric_file")
            if metric_file and not (project_dir / metric_file).exists():
                missing.append(f"{claim_id}:{metric_file}")

    first_gap = (missing + incomplete + [None])[0]
    return {
        "project": project_dir.name,
        "present": sorted(present),
        "missing": sorted(missing),
        "incomplete": sorted(incomplete),
        "first_gap": first_gap,
        "has_test": _has_test(project_dir),
    }


def run_inventory(archive_dir: Path = ARCHIVE_DIR, results_dir: Path = RESULTS_DIR) -> dict:
    """盘点三份档案，写 ``results/manifest.json``。"""
    manifest = {"projects": []}
    for project in PROJECTS:
        project_dir = archive_dir / project
        if not project_dir.exists():
            manifest["projects"].append(
                {
                    "project": project,
                    "present": [],
                    "missing": ["archive"],
                    "incomplete": [],
                    "first_gap": "archive",
                    "has_test": False,
                }
            )
            continue
        manifest["projects"].append(check_project(project_dir))
    write_json(results_dir / "manifest.json", manifest)
    return manifest


def main() -> None:
    run_inventory()


if __name__ == "__main__":
    main()
