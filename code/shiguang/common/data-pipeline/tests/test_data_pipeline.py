"""pytest 用例：软件测试 + 数据测试（夹具为手写构造行，不是数据集）。"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"
sys.path.insert(0, str(BASE))

from checks import check_distribution, check_leakage, check_schema, has_failure, run_checks  # noqa: E402
from kappa import cohen_kappa, raw_agreement  # noqa: E402
from pipeline import load_contract, read_rows, run_pipeline  # noqa: E402


def _load(name: str):
    return read_rows(FIXTURES / name)


def _contract(**overrides):
    c = load_contract(FIXTURES / "contract.json")
    c.update(overrides)
    return c


def test_fixture_pipeline_counts_and_order():
    rows, _ = _load("fixture_events_pipeline.csv")
    contract = _contract()
    out, ledger, extra = run_pipeline(rows, contract)
    assert ledger["raw"] == 12
    # 1 空文本（FX007 清洗后为空）+ 1 PII 占位符（FX008）+ 1 许可不明（FX009）
    assert ledger["clean"] == 9
    # FX004 与 FX001 完全重复；FX005 是 FX001 的近重复
    assert ledger["dedup_exact"] == 8
    assert ledger["dedup_near"] == 7
    assert sum(ledger["split"].values()) == 7
    assert ledger["final"] == 7
    assert "split" in extra or "split" not in (rows[0].keys())
    assert all(r["split"] in {"train", "val", "test"} for r in out)


def test_time_split_respects_time_order():
    rows, _ = _load("fixture_events_pipeline.csv")
    out, _, _ = run_pipeline(rows, _contract())

    def tmax(name):
        return max(r["ts"] for r in out if r["split"] == name)

    def tmin(name):
        return min(r["ts"] for r in out if r["split"] == name)

    assert tmax("train") <= tmin("val")
    assert tmax("val") <= tmin("test")


def test_group_split_keeps_groups_intact():
    rows, _ = _load("fixture_events_pipeline.csv")
    contract = _contract(split={"by": "group", "ratios": [0.6, 0.2, 0.2], "seed": 7})
    out, _, _ = run_pipeline(rows, contract)
    seen: dict[str, set[str]] = {}
    for r in out:
        seen.setdefault(r["group_id"], set()).add(r["split"])
    assert all(len(v) == 1 for v in seen.values())


def test_seed_required_and_no_default_split():
    rows, _ = _load("fixture_events_pipeline.csv")
    contract = _contract(split={"by": "random", "ratios": [0.6, 0.2, 0.2]})
    with pytest.raises(ValueError):
        run_pipeline(rows, contract)
    contract = _contract(split={"by": "random"})
    with pytest.raises(ValueError):
        run_pipeline(rows, contract)


def test_clean_split_fixture_passes_all_checks():
    rows, _ = _load("fixture_events_pipeline.csv")
    contract = _contract()
    out, _, _ = run_pipeline(rows, contract)
    report = run_checks(out, contract)
    assert not has_failure(report), json.dumps(report, ensure_ascii=False)
    assert report["schema"]["status"] == "pass"
    assert report["leakage"]["status"] == "pass"


def test_schema_fail_on_missing_required_col():
    rows, _ = _load("fixture_events_pipeline.csv")
    out, _, _ = run_pipeline(rows, _contract())
    for r in out:
        r.pop("label")
    result = check_schema(out, _contract())
    assert result["status"] == "fail"
    assert any("label" in r for r in result["reasons"])


def test_schema_fail_on_duplicate_id():
    rows, _ = _load("fixture_events_pipeline.csv")
    out, _, _ = run_pipeline(rows, _contract())
    out[1]["rec_id"] = out[0]["rec_id"]
    result = check_schema(out, _contract())
    assert result["status"] == "fail"


def test_distribution_fail_on_missing_rate():
    rows, _ = _load("fixture_events_pipeline.csv")
    out, _, _ = run_pipeline(rows, _contract())
    out[0]["note_text"] = ""
    out[1]["note_text"] = ""
    result = check_distribution(out, _contract(thresholds={**_contract()["thresholds"], "max_missing_rate": 0.05}))
    assert result["status"] == "fail"


def test_distribution_fail_on_label_share():
    rows, _ = _load("fixture_events_pipeline.csv")
    out, _, _ = run_pipeline(rows, _contract())
    for r in out:
        r["label"] = "ok"
    result = check_distribution(out, _contract(thresholds={**_contract()["thresholds"], "max_label_share": 0.5}))
    assert result["status"] == "fail"


def test_leakage_fixture_goes_red_on_all_three_signals():
    rows, _ = _load("fixture_timestamp_leak.csv")
    contract = _contract()
    report = check_leakage(rows, contract)
    text = " ".join(report["reasons"])
    assert report["status"] == "fail"
    assert "精确重复" in text
    assert "分组重叠" in text
    assert "train 最晚时间晚于 val 最早时间" in text
    assert "禁止进入特征" in text


def test_leakage_fail_on_cross_split_near_duplicate():
    rows = [
        {
            "rec_id": "FX901",
            "ts": "2024-02-01",
            "group_id": "GX901",
            "note_text": "机械键盘 九成新 箱说全 可小刀",
            "label": "ok",
            "split": "train",
        },
        {
            "rec_id": "FX902",
            "ts": "2024-02-02",
            "group_id": "GX902",
            "note_text": "机械键盘 九成新 箱说全 可小刀 可包邮",
            "label": "ok",
            "split": "val",
        },
        {
            "rec_id": "FX903",
            "ts": "2024-02-02",
            "group_id": "GX903",
            "note_text": "蓝牙耳机 全新 未拆封 包邮",
            "label": "ok",
            "split": "val",
        },
        {
            "rec_id": "FX904",
            "ts": "2024-02-03",
            "group_id": "GX904",
            "note_text": "折叠椅 全新 送配件",
            "label": "ok",
            "split": "test",
        },
        {
            "rec_id": "FX905",
            "ts": "2024-02-04",
            "group_id": "GX905",
            "note_text": "保温杯 全新 包邮",
            "label": "ok",
            "split": "test",
        },
    ]
    contract = _contract()
    result = check_leakage(rows, contract)
    assert result["status"] == "fail"
    reasons = " ".join(result["reasons"])
    assert "近重复" in reasons
    assert "精确重复" not in reasons
    assert "分组重叠" not in reasons
    assert "时间" not in reasons


def test_skip_semantics_when_roles_or_thresholds_missing():
    rows, _ = _load("fixture_events_pipeline.csv")
    out, _, _ = run_pipeline(rows, _contract())
    contract = _contract(time_col=None, group_col=None, text_col=None)
    report = run_checks(out, contract)
    assert report["schema"]["status"] == "pass"
    assert report["schema"].get("skipped")
    assert report["leakage"]["status"] == "pass"
    assert report["leakage"].get("skipped")
    assert any("时间顺序" in s or "time_col" in s for s in report["leakage"]["skipped"])
    # 无阈值时分布检查 skip 而不是静默 pass
    contract2 = _contract(thresholds={}, label_col=None, allowed_labels=None)
    report2 = run_checks(out, contract2)
    assert report2["distribution"]["status"] == "skip"
    assert any("max_missing_rate" in s for s in report2["distribution"]["skipped"])


def test_no_time_col_cannot_time_split():
    rows, _ = _load("fixture_events_pipeline.csv")
    contract = _contract(time_col=None)
    with pytest.raises(ValueError):
        run_pipeline(rows, contract)


def test_kappa_values_and_degenerate_case():
    with (FIXTURES / "fixture_double_label.csv").open(encoding="utf-8", newline="") as f:
        lines = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    rows = list(csv.DictReader(lines))
    a = [r["rater1"] for r in rows]
    b = [r["rater2"] for r in rows]
    assert raw_agreement(a, b) == pytest.approx(0.9)
    result = cohen_kappa(a, b)
    assert result["p_e"] == pytest.approx(0.74)
    assert result["kappa"] == pytest.approx((0.9 - 0.74) / (1 - 0.74))
    degenerate = cohen_kappa(["x"] * 5, ["x"] * 5)
    assert degenerate["kappa"] is None
    assert "skip" in degenerate["note"]


def test_high_raw_agreement_low_kappa_trap():
    # 构造示例：类别分布高度倾斜，raw agreement 0.9 但扣除碰巧一致后 kappa 只有 0.44
    a = ["通过"] * 85 + ["通过"] * 5 + ["拒绝"] * 5 + ["拒绝"] * 5
    b = ["通过"] * 85 + ["拒绝"] * 5 + ["通过"] * 5 + ["拒绝"] * 5
    result = cohen_kappa(a, b)
    assert result["raw_agreement"] == pytest.approx(0.9)
    assert result["p_e"] == pytest.approx(0.82)
    assert result["kappa"] == pytest.approx((0.9 - 0.82) / (1 - 0.82))
    assert result["kappa"] < 0.5


def test_cli_exit_codes(tmp_path):
    out_dir = tmp_path / "out"
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    r1 = subprocess.run(
        [sys.executable, str(BASE / "main.py"), "clean-dedup-split", "--out-dir", str(out_dir)],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert r1.returncode == 0, r1.stderr
    assert (out_dir / "ledger.json").exists()
    r2 = subprocess.run(
        [sys.executable, str(BASE / "main.py"), "check", "--input", str(out_dir)],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert r2.returncode == 0, r2.stdout
    report = json.loads(r2.stdout)
    assert report["ok"] is True
    bad = tmp_path / "bad.csv"
    rows, fields = _load("fixture_timestamp_leak.csv")
    with bad.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    r3 = subprocess.run(
        [sys.executable, str(BASE / "main.py"), "check", "--input", str(bad)],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert r3.returncode == 1
    r4 = subprocess.run(
        [sys.executable, str(BASE / "main.py"), "check", "--input", str(tmp_path / "missing.csv")],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert r4.returncode == 2
