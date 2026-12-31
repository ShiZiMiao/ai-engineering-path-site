"""成本归一：只保留原生单位，不折金额。

主表列秒/人时/token/次数；费率模板只给字段与 null，缺费率时报告显示
“未配置费率”，不显示 0 或金额。
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from common import ARCHIVE_DIR, CONFIG_DIR, PROJECTS, RESULTS_DIR, read_json, write_csv, write_json

RATE_FIELDS = ("cpu_hour", "label_hour", "api_input_per_mtok", "api_output_per_mtok")


def load_rate_status(config_dir: Path = CONFIG_DIR) -> dict:
    path = config_dir / "rates.example.json"
    if not path.exists():
        return {"status": "未配置费率", "currency": None, "source": None}
    payload = read_json(path)
    missing = [field for field in RATE_FIELDS if payload.get(field) is None]
    return {
        "status": "未配置费率" if missing else "已配置（读者自填）",
        "missing_fields": missing,
        "currency": payload.get("currency"),
        "source": "configs/rates.example.json",
    }


def _entry_status(
    entry: dict,
    stage_units: dict[str, set[str]],
    shared_keys: Counter,
    project_dir: Path,
) -> list[str]:
    flags: list[str] = []
    if len(stage_units[entry["stage"]]) > 1:
        flags.append("unit_mismatch")
    if entry["basis"] == "estimated" and not entry.get("formula"):
        flags.append("missing_formula")
    if entry["basis"] == "measured" and not entry.get("source"):
        flags.append("missing_source")
    if entry["basis"] == "measured" and entry.get("source"):
        if not (project_dir / str(entry["source"])).exists():
            flags.append("source_missing")
    key = (entry["unit"], entry["value"], entry.get("source", ""))
    if entry.get("shared") and shared_keys[key] > 1:
        flags.append("shared_duplicate")
    return flags


def run_cost(archive_dir: Path = ARCHIVE_DIR, results_dir: Path = RESULTS_DIR) -> dict:
    """归一二份档案的成本条目，写 ``results/cost.json`` 与 ``cost.csv``。"""
    rows: list[dict[str, object]] = []
    projects: list[dict] = []
    rate = load_rate_status()
    for project in PROJECTS:
        path = archive_dir / project / "cost.json"
        if not path.exists():
            projects.append({"project": project, "error": "cost.json missing"})
            continue
        entries = read_json(path).get("entries", [])
        stage_units: dict[str, set[str]] = defaultdict(set)
        shared_keys: Counter = Counter()
        for entry in entries:
            stage_units[entry["stage"]].add(entry["unit"])
            if entry.get("shared"):
                shared_keys[(entry["unit"], entry["value"], entry.get("source", ""))] += 1
        project_rows = []
        for entry in entries:
            flags = _entry_status(entry, stage_units, shared_keys, archive_dir / project)
            row = {
                "project": project,
                "stage": entry["stage"],
                "value": entry["value"],
                "unit": entry["unit"],
                "basis": entry["basis"],
                "source": entry.get("source", ""),
                "shared": "yes" if entry.get("shared") else "no",
                "extra": "yes" if entry.get("extra") else "no",
                "rate_status": rate["status"],
                "status": ";".join(flags) if flags else "ok",
            }
            rows.append(row)
            project_rows.append(row)
        projects.append({"project": project, "entries": project_rows})

    write_json(
        results_dir / "cost.json",
        {
            "rate_status": load_rate_status(),
            "projects": projects,
            "note": "只列原生单位；不折金额；共享成本不摊进单条路线。",
        },
    )
    write_csv(
        results_dir / "cost.csv",
        rows,
        [
            "project",
            "stage",
            "value",
            "unit",
            "basis",
            "source",
            "shared",
            "extra",
            "rate_status",
            "status",
        ],
    )
    return {"rows": rows, "rate_status": load_rate_status()}
