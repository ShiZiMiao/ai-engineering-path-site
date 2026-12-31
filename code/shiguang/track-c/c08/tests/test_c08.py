"""C8 软件测试：验证命令行工具行为（不是模型评测，不是业务读数）。

夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
所有阈值、k、b、r、seed 显式传入；CLI 退出码：ok→0，ok_with_skip/fail/skip→1，错误→2。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import decontaminate  # noqa: E402
import dedup  # noqa: E402
import manifest  # noqa: E402
import plan_model  # noqa: E402
import practice  # noqa: E402
import quality  # noqa: E402
import synthetic  # noqa: E402

FIX = ROOT / "fixtures"


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "main.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


# ---- plan ----


def test_plan_small_ok():
    res = run_cli("plan", "--fixture", str(FIX / "plan_small.json"))
    assert res.returncode == 0, res.stderr
    data = json.loads(res.stdout)
    assert data["status"] == "ok"
    assert data["docs"] == 1000000
    assert data["shards"] == 16
    assert data["docs_per_shard"] == 62500
    assert data["est_candidate_pairs"] < data["total_pairs"]
    assert data["assumptions"] and data["unverified"]


def test_plan_bad_exit_2():
    res = run_cli("plan", "--fixture", str(FIX / "plan_bad.json"))
    assert res.returncode == 2
    assert "error:" in res.stderr


def test_collision_probability_monotonic():
    low = plan_model.collision_probability(0.2, 32, 4)
    high = plan_model.collision_probability(0.9, 32, 4)
    assert high > low
    assert 0.0 <= low <= 1.0 and 0.0 <= high <= 1.0


# ---- dedup ----


def test_dedup_exact_and_near():
    res = dedup.run(FIX / "docs.jsonl", FIX / "pairs_labels.json", threshold=0.5, k=5, bands=8, rows=2, seed=7)
    assert res["exact_dropped"] == 1
    assert res["kept_after_exact"] == 6
    docs = {d["doc_id"]: d["text"] for d in dedup.load_docs(FIX / "docs.jsonl")}
    score = dedup.jaccard(dedup.shingles(docs["D0001"], 5), dedup.shingles(docs["D0003"], 5))
    assert score >= 0.5, score
    assert res["candidate_pairs"] <= res["total_pairs"]
    assert res["labeled_metrics"]["true_positive"] <= res["labeled_metrics"]["predicted_pairs"]
    assert res["status"] == "ok"


def test_dedup_cli_requires_all_params():
    res = run_cli(
        "dedup", "--docs", str(FIX / "docs.jsonl"), "--pairs", str(FIX / "pairs_labels.json"), "--threshold", "0.5"
    )
    assert res.returncode == 2
    assert "error:" in res.stderr


def test_dedup_cli_ok():
    res = run_cli(
        "dedup",
        "--docs",
        str(FIX / "docs.jsonl"),
        "--pairs",
        str(FIX / "pairs_labels.json"),
        "--threshold",
        "0.5",
        "--k",
        "5",
        "--b",
        "8",
        "--r",
        "2",
        "--seed",
        "7",
    )
    assert res.returncode == 0, res.stderr
    assert json.loads(res.stdout)["status"] == "ok"


# ---- quality ----


def _quality(tmp_path: Path, threshold: float, seed: int = 7) -> dict:
    return quality.run(FIX / "quality_docs.jsonl", FIX / "quality_labels.json", threshold, seed, 8, 0.3)


def test_quality_threshold_monotonic():
    high = _quality(Path(), 0.9)
    low = _quality(Path(), 0.1)
    assert high["kept"] <= low["kept"]
    assert high["classifier"]["seed"] == 7
    assert high["heldout"] > 0 and high["train"] > 0
    assert "heldout_ratio" in high["classifier"]


def test_quality_cli_missing_threshold_exit_2():
    res = run_cli(
        "quality",
        "--docs",
        str(FIX / "quality_docs.jsonl"),
        "--labels",
        str(FIX / "quality_labels.json"),
        "--seed",
        "7",
        "--min-len",
        "8",
        "--max-punct-ratio",
        "0.3",
    )
    assert res.returncode == 2
    assert "error:" in res.stderr


# ---- synthetic ----


def test_synthetic_ok_with_decontam():
    res = synthetic.run(FIX / "synthetic_ok.jsonl", FIX / "docs.jsonl", FIX / "decontam_config.json")
    assert res["status"] == "ok", res["failed"]
    assert all(c["status"] == "pass" for c in res["checks"].values())
    for c in res["checks"].values():
        assert set(c) == {"id", "status", "reason", "detail"}


def test_synthetic_bad_detects_defects():
    res = synthetic.run(FIX / "synthetic_bad.jsonl", FIX / "docs.jsonl", None)
    assert res["status"] == "fail"
    assert "license_recorded" in res["failed"]
    assert "provenance_fields" in res["failed"]
    assert any(item["check"] == "decontam_evidence" for item in res["skipped"])
    assert res["checks"]["decontam_evidence"]["status"] == "skip"
    assert res["checks"]["decontam_evidence"]["reason"]


def test_synthetic_without_decontam_is_ok_with_skip_exit_1():
    res = run_cli("synthetic", "--records", str(FIX / "synthetic_ok.jsonl"), "--real", str(FIX / "docs.jsonl"))
    assert res.returncode == 1
    assert json.loads(res.stdout)["status"] == "ok_with_skip"


# ---- manifest ----


def test_manifest_ok_and_bad():
    ok = manifest.validate_manifest(manifest.load_fixture(FIX / "manifest_ok.json"))
    assert ok["status"] == "ok", ok["failed"]
    assert all(c["status"] == "pass" for c in ok["checks"])
    bad = manifest.validate_manifest(manifest.load_fixture(FIX / "manifest_bad.json"))
    assert bad["status"] == "fail"
    assert len(bad["failed"]) >= 5
    assert "required_fields" in bad["failed"]
    assert "split_valid" in bad["failed"]
    for c in bad["checks"]:
        assert set(c) == {"id", "status", "reason", "detail"}
        assert c["status"] in ("pass", "fail")


def test_manifest_cli():
    res = run_cli("manifest", "--fixture", str(FIX / "manifest_bad.json"))
    assert res.returncode == 1
    assert json.loads(res.stdout)["status"] == "fail"


# ---- decontaminate ----


def test_decontaminate_hits_and_skip():
    res = decontaminate.run(FIX / "decontam_docs.jsonl", FIX / "benchmark_items.json", FIX / "decontam_config.json")
    assert res["exact_hits"] and res["near_hits"] and res["canary_hits"]
    assert res["minhash_hits"], "minhash 方法应真正执行"
    assert res["time_split_hits"] and res["source_quarantine_hits"]
    assert res["pre_post_eval"]["status"] == "skip"
    assert res["pre_post_eval"]["reason"]
    assert res["status"] == "fail", "检测到泄漏应判 fail"
    # extra_hits 只按“不同 benchmark_id”计数：D0010 同时含 B002 与 B004 → 2 个不同项
    ids = {hit["doc_id"]: hit["benchmark_ids"] for hit in res["extra_hits_need_review"]}
    assert "D0010" in ids and ids["D0010"] == ["B002", "B004"], ids
    assert "D0001" not in ids, "同一项被 exact 与 ngram 同时命中不算多个"


def test_decontaminate_extra_hits_counts_distinct_items():
    res = decontaminate.run(FIX / "decontam_docs.jsonl", FIX / "benchmark_items.json", FIX / "decontam_config.json")
    for hit in res["extra_hits_need_review"]:
        assert hit["count"] == len(hit["benchmark_ids"]) >= 2


def test_decontaminate_unknown_method_exit_2(tmp_path: Path):
    cfg = json.loads((FIX / "decontam_config.json").read_text(encoding="utf-8"))
    cfg["methods"] = cfg["methods"] + ["minhashx"]
    bad = tmp_path / "bad_cfg.json"
    bad.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    res = run_cli(
        "decontaminate",
        "--docs",
        str(FIX / "decontam_docs.jsonl"),
        "--benchmark",
        str(FIX / "benchmark_items.json"),
        "--config",
        str(bad),
    )
    assert res.returncode == 2
    assert "error:" in res.stderr


def test_decontaminate_clean_docs_is_ok():
    res = run_cli(
        "decontaminate",
        "--docs",
        str(FIX / "decontam_docs_clean.jsonl"),
        "--benchmark",
        str(FIX / "benchmark_items.json"),
        "--config",
        str(FIX / "decontam_config.json"),
    )
    assert res.returncode == 0, res.stderr
    payload = json.loads(res.stdout)
    assert payload["status"] == "ok"
    assert not payload["exact_hits"] and not payload["near_hits"] and not payload["minhash_hits"]
    assert not payload["canary_hits"] and not payload["time_split_hits"] and not payload["source_quarantine_hits"]
    assert payload["pre_post_eval"]["status"] == "skip"


def test_decontaminate_missing_benchmark_is_skip():
    res = run_cli("decontaminate", "--docs", str(FIX / "decontam_docs.jsonl"))
    assert res.returncode == 1
    payload = json.loads(res.stdout)
    assert payload["status"] == "skip"
    assert payload["skipped"]
    assert payload["pre_post_eval"]["status"] == "skip"


def test_decontaminate_missing_config_exit_2():
    res = run_cli(
        "decontaminate", "--docs", str(FIX / "decontam_docs.jsonl"), "--benchmark", str(FIX / "benchmark_items.json")
    )
    assert res.returncode == 2
    assert "error:" in res.stderr


def test_decontaminate_version_mismatch_exit_2(tmp_path: Path):
    cfg = json.loads((FIX / "decontam_config.json").read_text(encoding="utf-8"))
    cfg["benchmark_version"] = "other-version"
    bad = tmp_path / "bad_cfg.json"
    bad.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    res = run_cli(
        "decontaminate",
        "--docs",
        str(FIX / "decontam_docs.jsonl"),
        "--benchmark",
        str(FIX / "benchmark_items.json"),
        "--config",
        str(bad),
    )
    assert res.returncode == 2
    assert "error:" in res.stderr


# ---- check & practice ----


def test_cli_check():
    res = run_cli("check")
    assert res.returncode == 0, res.stdout + res.stderr


def test_practice_lsh_prob():
    assert _skip_if_not_implemented(lambda: practice.lsh_collision_prob(0.9, 32, 4)) > 0.99
    assert 0.0 <= practice.lsh_collision_prob(0.0, 32, 4) < 1e-6


def test_practice_dedup_by_hash():
    docs = [{"doc_id": "A", "text": "你好"}, {"doc_id": "B", "text": "你好"}, {"doc_id": "C", "text": "世界"}]
    kept, dropped = _skip_if_not_implemented(lambda: practice.dedup_by_hash(docs))
    assert kept == ["A", "C"]
    assert dropped == [{"doc_id": "B", "duplicate_of": "A"}]


def test_practice_counts_conserved():
    counts = {
        "raw": 100,
        "license_dropped": 10,
        "clean_dropped": 5,
        "exact_dropped": 5,
        "near_dropped": 10,
        "final": 70,
        "train": 50,
        "val": 10,
        "test": 10,
    }
    assert _skip_if_not_implemented(lambda: practice.counts_conserved(counts)) is True
    broken = dict(counts, final=71)
    assert practice.counts_conserved(broken) is False
    assert practice.counts_conserved({}) is False


def test_practice_skip_is_not_pass():
    assert _skip_if_not_implemented(lambda: practice.skip_is_not_pass("ok")) is True
    for status in ("ok_with_skip", "skip", "fail", ""):
        assert practice.skip_is_not_pass(status) is False
