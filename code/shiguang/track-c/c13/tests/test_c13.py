"""C13 软件测试：验证命令行工具行为（不是模型评测，不是论文复现结论）。

夹具是测试夹具，不是数据集；不用于业务读数。
所有参数显式传入；CLI 退出码：ok→0，fail→1，错误→2（stderr 打 error:）。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import kd_toy  # noqa: E402
import merge_toy  # noqa: E402
import prune_toy  # noqa: E402
import repro_check  # noqa: E402
from stats_util import accuracy, cosine, cross_entropy, softmax  # noqa: E402

FIX = ROOT / "fixtures"


def run_cli(*args: str) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONUTF8": "1"}
    return subprocess.run(
        [sys.executable, str(ROOT / "main.py"), *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )


def _load(name: str) -> dict:
    return json.loads((FIX / name).read_text(encoding="utf-8"))


# ---- stats_util ----


def test_stats_util():
    p = softmax([1.0, 1.0])
    assert abs(sum(p) - 1.0) < 1e-12 and abs(p[0] - 0.5) < 1e-12
    hot = softmax([1000.0, 0.0])
    assert abs(hot[0] - 1.0) < 1e-12
    flat = softmax([1.0, 0.0], temperature=10.0)
    sharp = softmax([1.0, 0.0], temperature=1.0)
    assert flat[0] < sharp[0]
    assert abs(cross_entropy([1.0, 0.0], [1.0, 0.0])) < 1e-12
    assert abs(cosine([1.0, 0.0], [1.0, 0.0]) - 1.0) < 1e-12
    assert abs(cosine([0.0, 0.0], [1.0, 0.0])) < 1e-12
    assert accuracy([[1.0, 0.0], [0.0, 1.0]], [0, 0]) == 0.5
    with pytest.raises(ValueError):
        softmax([])
    with pytest.raises(ValueError):
        softmax([1.0], temperature=0.0)


# ---- kdistill ----


def test_kdistill_ok_and_deterministic():
    cfg = _load("kdistill_ok.json")
    res = kd_toy.run(cfg)
    assert res["status"] == "ok", res["failed"]
    assert res == kd_toy.run(cfg)
    assert res["estimated"] is True and res["model_kind"] == "toy_softmax_classifier" and res["not_real_model"] is True
    assert res["assumptions"] and res["unverified"]
    assert 0.0 <= res["student_hard_accuracy"] <= 1.0
    assert 0.0 <= res["student_kd_accuracy"] <= 1.0
    assert abs(res["kd_minus_hard"] - (res["student_kd_accuracy"] - res["student_hard_accuracy"])) < 1e-12
    assert res["teacher_soft_entropy"] > 0.0
    assert res["student_kd_loss"] >= 0.0
    assert len(res["variants"]) == len(cfg["variants"])
    for var in res["variants"]:
        assert 0.0 <= var["student_kd_accuracy"] <= 1.0
        assert var["soft_entropy_at_T"] > 0.0


def test_kdistill_bad_and_invalid_args():
    bad = kd_toy.run(_load("kdistill_bad.json"))
    assert bad["status"] == "fail"
    assert any(f.startswith("temperature_non_positive") for f in bad["failed"])
    assert any(f.startswith("alpha_out_of_range") for f in bad["failed"])
    assert any(f == "student_capacity_gt_teacher:20>12" for f in bad["failed"])
    cfg = _load("kdistill_ok.json")
    cfg.pop("temperature")
    with pytest.raises(ValueError):
        kd_toy.run(cfg)
    cfg2 = _load("kdistill_ok.json")
    cfg2["temperature"] = "hot"
    with pytest.raises(ValueError):
        kd_toy.run(cfg2)


def test_kdistill_cli_exit_codes():
    ok = run_cli("kdistill", "--config", str(FIX / "kdistill_ok.json"))
    assert ok.returncode == 0, ok.stderr
    assert json.loads(ok.stdout)["status"] == "ok"
    bad = run_cli("kdistill", "--config", str(FIX / "kdistill_bad.json"))
    assert bad.returncode == 1
    err = run_cli("kdistill")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- prune ----


def test_prune_ok_monotonic_and_deterministic():
    cfg = _load("prune_ok.json")
    res = prune_toy.run(cfg)
    assert res["status"] == "ok", res["failed"]
    assert res == prune_toy.run(cfg)
    assert res["estimated"] is True and res["model_kind"] == "toy_weights" and res["not_real_model"] is True
    assert res["sparsity_not_equal_speedup"] is True
    assert res["remaining_params"] == res["total_w1_params"] - res["pruned_count"]
    assert res["finetune_keeps_pruned_zero"] is True
    low = prune_toy.run({**cfg, "sparsity": 0.25, "variants": []})
    high = prune_toy.run({**cfg, "sparsity": 0.5, "variants": []})
    assert high["remaining_params"] < low["remaining_params"]
    assert len(res["variants"]) == len(cfg["variants"])
    assert res["variants"][1]["scheme"] == "structured"
    assert abs(res["variants"][1]["remaining_ratio"] - 0.5) < 1e-12
    # 结构化 8 隐层 × 0.5 = 4 行 × 6 权重 = 24（按元素计）
    assert res["variants"][1]["pruned_count"] == 24
    assert res["variants"][1]["remaining_params"] == 24


def test_prune_bad_and_invalid_args():
    bad = prune_toy.run(_load("prune_bad.json"))
    assert bad["status"] == "fail"
    assert any(f.startswith("structured_rows_not_integral:main") for f in bad["failed"])
    assert any(f.startswith("sparsity_out_of_range:bad_range") for f in bad["failed"])
    cfg = _load("prune_ok.json")
    with pytest.raises(ValueError):
        prune_toy.run({**cfg, "scheme": "random"})
    cfg2 = _load("prune_ok.json")
    cfg2.pop("sparsity")
    with pytest.raises(ValueError):
        prune_toy.run(cfg2)


def test_prune_cli_exit_codes():
    ok = run_cli("prune", "--config", str(FIX / "prune_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("prune", "--config", str(FIX / "prune_bad.json"))
    assert bad.returncode == 1
    err = run_cli("prune")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- merge ----


def test_merge_ok_and_deterministic():
    cfg = _load("merge_ok.json")
    res = merge_toy.run(cfg)
    assert res["status"] == "ok", res["failed"]
    assert res == merge_toy.run(cfg)
    assert res["estimated"] is True and res["model_kind"] == "toy_weight_merge" and res["not_real_model"] is True
    assert res["lineage_ok"] is True
    methods = res["methods"]
    assert set(methods) == {"soup_uniform", "soup_greedy", "slerp", "ties"}
    for m in methods.values():
        assert 0.0 <= m["accuracy"] <= 1.0
    assert 0.0 <= res["sign_conflict_rate"] <= 1.0 and 0.0 <= res["ties_trim_ratio"] <= 1.0
    assert methods["ties"]["sign_conflict_rate"] == pytest.approx(res["sign_conflict_rate"])
    assert methods["ties"]["trim_ratio"] == pytest.approx(res["ties_trim_ratio"])


def test_merge_candidate_seed_and_task_effective():
    """候选自己的 seed 与 task 必须实际影响任务数据与微调结果。"""
    cfg = _load("merge_ok.json")
    xs, ys, centers = merge_toy._make_val(cfg)
    base = merge_toy._make_base(cfg, centers)
    cand = cfg["candidates"][0]
    model = merge_toy._make_candidate(cfg, base, centers, cand)
    same = merge_toy._make_candidate(cfg, base, centers, cand)
    assert model == same
    other_seed = merge_toy._make_candidate(cfg, base, centers, {**cand, "seed": 99991})
    assert other_seed != model
    other_task = merge_toy._make_candidate(cfg, base, centers, {**cand, "task": "task_zzz"})
    assert other_task != model


def test_merge_ties_trim_monotonic():
    cfg = _load("merge_ok.json")
    small = merge_toy.run({**cfg, "top_k_pct": 0.25})
    large = merge_toy.run({**cfg, "top_k_pct": 0.75})
    assert small["status"] == "ok" and large["status"] == "ok"
    assert small["ties_trim_ratio"] >= large["ties_trim_ratio"] - 1e-12
    cfg1 = merge_toy.run({**cfg, "top_k_pct": 1.0})
    assert cfg1["ties_trim_ratio"] == pytest.approx(0.0)


def test_merge_bad_and_lineage():
    bad = merge_toy.run(_load("merge_bad.json"))
    assert bad["status"] == "fail"
    assert any(f.startswith("top_k_pct_out_of_range") for f in bad["failed"])
    assert "lineage_base_mismatch:MRB01" in bad["failed"]
    assert "lineage_architecture_mismatch:MRB02" in bad["failed"]
    assert "lineage_tokenizer_mismatch:MRB02" in bad["failed"]
    cfg = _load("merge_ok.json")
    one = merge_toy.run({**cfg, "candidates": cfg["candidates"][:1]})
    assert one["status"] == "fail" and "at_least_two_candidates_required_for_slerp" in one["failed"]
    with pytest.raises(ValueError):
        merge_toy.run({**cfg, "base_id": ""})
    cfg2 = _load("merge_ok.json")
    cfg2.pop("candidates")
    with pytest.raises(ValueError):
        merge_toy.run(cfg2)


def test_merge_cli_exit_codes():
    ok = run_cli("merge", "--config", str(FIX / "merge_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("merge", "--config", str(FIX / "merge_bad.json"))
    assert bad.returncode == 1
    err = run_cli("merge")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- repro ----


def test_repro_ok_statistical_not_reproduced():
    ok = repro_check.run(_load("repro_ok.json"))
    assert ok["status"] == "ok", ok["failed"]
    assert ok["estimated"] is True and ok["model_kind"] == "reproduction_record_checker"
    assert ok["not_real_model"] is True
    assert ok["reproduction_status"] == "reproduced"
    assert ok["checks"]["checklist_complete"] is True
    assert ok["verified_claims"] and not ok["unverified_claims"]
    stat = repro_check.run(_load("repro_statistical.json"))
    assert stat["status"] == "ok", stat["failed"]
    assert stat["reproduction_status"] == "statistical_only"
    assert stat["seed_count"] == 3
    not_rep = repro_check.run(_load("repro_not_reproduced.json"))
    assert not_rep["status"] == "ok", not_rep["failed"]
    assert not_rep["reproduction_status"] == "not_reproduced"
    assert not_rep["unverified_claims"] == ["CL01"]
    trend = repro_check.run(_load("repro_trend.json"))
    assert trend["status"] == "ok", trend["failed"]
    assert trend["reproduction_status"] == "trend_only"
    assert trend["claim_comparison"][0]["trend_ok"] is True
    assert trend["verified_claims"] == []
    assert trend["unverified_claims"] == ["CL01"]


def test_repro_trend_and_invalid_trend():
    cfg = _load("repro_trend.json")
    # 同数据去掉 trend 字段 → 超容差且无方向 → not_reproduced（展示“必须写 trend”）
    no_trend = {**cfg, "claims": [{k: v for k, v in cfg["claims"][0].items() if k != "trend"}]}
    assert repro_check.run(no_trend)["reproduction_status"] == "not_reproduced"
    wrong = {**cfg, "claims": [{**cfg["claims"][0], "trend": "lower"}]}
    assert repro_check.run(wrong)["reproduction_status"] == "not_reproduced"
    with pytest.raises(ValueError):
        repro_check.run({**cfg, "claims": [{**cfg["claims"][0], "trend": "up"}]})


def test_repro_bad_defects():
    bad = repro_check.run(_load("repro_bad.json"))
    assert bad["status"] == "fail"
    assert "missing_checklist:model_card" in bad["failed"]
    assert "missing_checklist:result_record.path" in bad["failed"]
    assert "single_seed_claiming_statistical" in bad["failed"]
    assert "eval_set_used_for_tuning" in bad["failed"]
    assert "contamination_not_checked" in bad["failed"]
    assert "declared_reproduced_but_out_of_tolerance" in bad["failed"]
    assert "missing_unverified_note" in bad["failed"]


def test_repro_paper_only_and_invalid_args():
    cfg = _load("repro_ok.json")
    paper = {
        **cfg,
        "record_id": "RP-PAPER-01",
        "reproduction_level": "paper_only",
        "record_declares_reproduced": False,
    }
    res = repro_check.run(paper)
    assert res["status"] == "ok", res["failed"]
    assert res["reproduction_status"] == "paper_only_unverified"
    with pytest.raises(ValueError):
        repro_check.run({**cfg, "reproduction_level": "unknown"})
    broken = _load("repro_ok.json")
    broken.pop("seeds")
    with pytest.raises(ValueError):
        repro_check.run(broken)


def test_repro_cli_exit_codes():
    ok = run_cli("repro", "--config", str(FIX / "repro_ok.json"))
    assert ok.returncode == 0, ok.stderr
    bad = run_cli("repro", "--config", str(FIX / "repro_bad.json"))
    assert bad.returncode == 1
    err = run_cli("repro")
    assert err.returncode == 2 and "error:" in err.stderr


# ---- check / figures / out 副本 ----


def test_check_cli():
    res = run_cli("check")
    assert res.returncode == 0, res.stderr
    assert "check: ok" in res.stdout


def test_out_copy_not_polluting_fixtures(tmp_path):
    try:
        import make_figures
    except Exception:  # pragma: no cover
        pytest.skip("make_figures import failed")
    paths = make_figures.main(str(tmp_path / "figs"))
    assert len(paths) == 4
    for p in paths:
        assert p.exists() and p.stat().st_size > 500
        assert "<svg" in p.read_text(encoding="utf-8")
    src = FIX / "prune_ok.json"
    before = src.read_text(encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    copy = out / "prune_ok_copy.json"
    copy.write_text(before, encoding="utf-8")
    cfg = _load("prune_ok.json")
    cfg["sparsity"] = 1.5
    copy.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    res = run_cli("prune", "--config", str(copy))
    assert res.returncode == 1
    assert src.read_text(encoding="utf-8") == before
