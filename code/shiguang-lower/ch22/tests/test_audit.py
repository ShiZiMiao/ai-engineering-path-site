"""第 22 章审计器的测试：每个植入缺陷至少有一个断言。"""

from __future__ import annotations

from pathlib import Path

import pytest

from archive import build_archive
from claims import run_claims
from common import read_json, write_json
from cost import load_rate_status, run_cost
from inventory import run_inventory
from quality import check_diffusion, check_p2, check_p3, run_quality
from report import run_report


@pytest.fixture()
def built(tmp_path: Path) -> tuple[Path, Path]:
    archive_dir = tmp_path / "archive"
    results_dir = tmp_path / "results"
    build_archive(archive_dir)
    return archive_dir, results_dir


def _by_project(payload: dict, project: str) -> dict:
    for entry in payload["projects"]:
        if entry["project"] == project:
            return entry
    raise AssertionError(f"missing project {project}")


def test_archive_counts(built: tuple[Path, Path]) -> None:
    archive_dir, _ = built
    p2 = check_p2(archive_dir / "p2")
    checks = p2["checks"]
    assert checks["duplicate"]["duplicate_rows"] == 8
    assert checks["duplicate"]["near_duplicate_pairs"] == 2
    assert checks["leakage"]["leak_texts"] == 2
    assert checks["license"]["missing"] == 5

    p3 = check_p3(archive_dir / "p3")
    assert p3["checks"]["leakage"]["leak_items"] == 4
    assert p3["checks"]["gold"]["missing_items"] == 6
    assert p3["checks"]["agreement"]["raw_agreement"] == 0.8222
    assert p3["checks"]["agreement"]["kappa"] == 0.61

    diffusion = check_diffusion(archive_dir / "diffusion")
    assert diffusion["checks"]["coverage"]["missing_in_train"] == ["书"]


def test_inventory_finds_missing_links(built: tuple[Path, Path]) -> None:
    archive_dir, results_dir = built
    manifest = run_inventory(archive_dir, results_dir)
    p2 = _by_project(manifest, "p2")
    assert "metrics#test" in p2["missing"]
    assert "P2-C2:samples.jsonl" in p2["missing"]
    assert "run.json#seed" in p2["incomplete"]
    assert "DATA_CARD.md#偏差" in p2["incomplete"]

    p3 = _by_project(manifest, "p3")
    assert "MODEL_CARD.md#限制" in p3["incomplete"]
    assert "run.json#environment" in p3["incomplete"]
    assert "metrics#test" not in p3["missing"]

    diffusion = _by_project(manifest, "diffusion")
    assert "metrics#test" in diffusion["missing"]
    assert "run.json#environment" in diffusion["incomplete"]


def test_cost_flags(built: tuple[Path, Path]) -> None:
    archive_dir, results_dir = built
    rows = run_cost(archive_dir, results_dir)["rows"]
    p2_inference = [row for row in rows if row["project"] == "p2" and row["stage"] == "inference"]
    assert len(p2_inference) == 2
    assert all("unit_mismatch" in row["status"] for row in p2_inference)

    p3_shared = [
        row for row in rows if row["project"] == "p3" and row["stage"] in {"labeling", "evaluation"}
    ]
    assert all("shared_duplicate" in row["status"] for row in p3_shared)
    p3_extra = [row for row in rows if row["project"] == "p3" and row["extra"] == "yes"]
    assert len(p3_extra) == 1

    diffusion_eval = [
        row for row in rows if row["project"] == "diffusion" and row["stage"] == "evaluation"
    ]
    assert diffusion_eval and "missing_formula" in diffusion_eval[0]["status"]
    assert load_rate_status()["status"] == "未配置费率"


def test_claims_levels(built: tuple[Path, Path]) -> None:
    archive_dir, results_dir = built
    payload = run_claims(archive_dir, results_dir)
    claims = {
        (project["project"], claim["claim_id"]): claim
        for project in payload["projects"]
        for claim in project.get("claims", [])
    }
    assert claims[("p2", "P2-C1")]["supported_level"] == "推测"
    assert claims[("p2", "P2-C1")]["status"] == "降级"
    assert claims[("p2", "P2-C2")]["status"] == "未验证"
    assert claims[("p2", "P2-C3")]["supported_level"] == "实测"
    assert claims[("p2", "P2-C3")]["status"] == "成立"

    assert claims[("p3", "P3-C1")]["supported_level"] == "估算"
    assert claims[("p3", "P3-C1")]["status"] == "降级"
    assert claims[("p3", "P3-C2")]["supported_level"] == "实测"
    assert claims[("p3", "P3-C2")]["status"] == "成立"
    assert claims[("p3", "P3-C3")]["supported_level"] == "推测"
    assert claims[("p3", "P3-C3")]["status"] == "降级"

    assert claims[("diffusion", "D-C1")]["supported_level"] == "推测"
    assert claims[("diffusion", "D-C1")]["status"] == "降级"
    assert claims[("diffusion", "D-C2")]["supported_level"] == "估算"
    assert claims[("diffusion", "D-C2")]["status"] == "降级"


def test_claim_value_mismatch(built: tuple[Path, Path]) -> None:
    archive_dir, results_dir = built
    path = archive_dir / "p2" / "claims.json"
    payload = read_json(path)
    for claim in payload["claims"]:
        if claim["claim_id"] == "P2-C3":
            claim["expected_value"] = 9.99
    write_json(path, payload)
    payload = run_claims(archive_dir, results_dir)
    claim = next(
        item
        for project in payload["projects"]
        for item in project.get("claims", [])
        if item["claim_id"] == "P2-C3"
    )
    assert claim["status"] == "未验证"
    assert any("不一致" in item for item in claim["missing"])


def test_report_keeps_unverified_and_no_amount(built: tuple[Path, Path]) -> None:
    archive_dir, results_dir = built
    run_inventory(archive_dir, results_dir)
    run_quality(archive_dir, results_dir)
    run_cost(archive_dir, results_dir)
    run_claims(archive_dir, results_dir)
    path = run_report("p2", archive_dir, results_dir)
    text = path.read_text(encoding="utf-8")
    assert "未验证" in text
    assert "未配置费率" in text
    assert "<待人工填写>" in text
    assert "P2-C1" in text
    assert "seed 未记录" in text
    assert "¥" not in text
    assert "CNY" not in text
