"""C1 测试：P2 只读链路、数据测试正反例、练习断言。

夹具只用于验证函数行为，不是数据集；不使用已登记 ID 前缀。
"""

from __future__ import annotations

import pytest

import c1_checks
import practice
import slice_manifest
from p2_readonly import load_p2
from slice_manifest import build


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def _row(
    doc_id: str,
    text: str,
    license_name: str = "synthetic-a",
    title: str = "测试标题文本",
) -> dict:
    return {
        "doc_id": doc_id,
        "source": "campus_notes",
        "license": license_name,
        "category": "数码",
        "condition": "九成新",
        "selling_points": "青轴、箱说全",
        "title": title,
        "description": "测试描述文本，仅用于验证函数行为。",
        "raw_text": text,
    }


def test_p2_small_chain() -> None:
    bundle = load_p2(raw_docs=100, seed=2041, near_dup_threshold=0.9)
    stats = bundle["stats"]
    assert stats["raw"] == 100
    assert c1_checks.check_counts(stats)["status"] == "pass"
    splits = {name: [r.as_dict() for r in bundle[name]] for name in ("train", "val", "test")}
    flat = [r for rows in splits.values() for r in rows]
    assert c1_checks.check_schema(flat)["status"] == "pass"
    assert c1_checks.check_license(flat)["status"] == "pass"
    assert c1_checks.check_pii(flat)["status"] == "pass"
    assert c1_checks.check_split_disjoint(splits)["status"] == "pass"
    assert c1_checks.check_exact_split_overlap(splits)["status"] == "pass"
    assert c1_checks.check_near_split_overlap(splits, threshold=0.9)["status"] == "pass"
    contamination = c1_checks.check_contamination(splits)
    assert contamination["status"] == "skip"
    assert "无外部评测集" in contamination["skipped"][0]


def test_build_manifest_writes_outputs(tmp_path) -> None:
    result = build(tmp_path, raw_docs=100, seed=2041, near_threshold=0.9)
    manifest = result["manifest"]
    stats = result["stats"]
    checks = result["checks"]
    assert manifest["seed"] == 2041
    assert manifest["split_counts"] == {
        "train": stats["train"],
        "val": stats["val"],
        "test": stats["test"],
    }
    assert manifest["temp_cleaned"] is True
    assert "不是后续继续预训练与对齐实验包" in manifest["note"]
    for name in ("stats.json", "manifest.json", "checks.json", "DATA_CARD.md"):
        assert (tmp_path / name).exists()
    assert (tmp_path / "train.jsonl").exists() is False
    assert checks["checks"]["contamination"]["status"] == "skip"
    assert any("contamination" in item for item in checks["skipped"])
    card = (tmp_path / "DATA_CARD.md").read_text(encoding="utf-8")
    assert "待确认 / 教学示例" in card
    assert "synthetic-a" in card and "synthetic-b" in card
    assert "无外部评测集" in card
    assert "全部通过" not in card
    assert "无 fail（含 1 项 skip：contamination）" in card
    assert "基础册第 47 章" in card
    assert "P1/P3/P4" not in card


def test_injected_failures() -> None:
    base_a = "甲乙丙丁戊己庚辛壬癸子丑寅卯辰"
    splits = {
        "train": [_row("T1", base_a), _row("T2", "己庚辛壬癸子丑寅卯辰巳午未申酉")],
        "val": [_row("V1", "戌亥甲乙丙丁戊己庚辛壬癸")],
        "test": [_row("X1", "子丑寅卯辰巳午未申酉戌亥")],
    }
    assert c1_checks.check_split_disjoint(splits)["status"] == "pass"
    assert c1_checks.check_exact_split_overlap(splits)["status"] == "pass"
    assert c1_checks.check_near_split_overlap(splits, threshold=0.9)["status"] == "pass"
    # 跨 split 同 doc_id / 同文本 / 近重复应失败
    dup_id = {k: [dict(r) for r in v] for k, v in splits.items()}
    dup_id["val"].append(_row("T1", "戌亥"))
    assert c1_checks.check_split_disjoint(dup_id)["status"] == "fail"
    dup_text = {k: [dict(r) for r in v] for k, v in splits.items()}
    dup_text["test"].append(_row("X2", base_a))
    assert c1_checks.check_exact_split_overlap(dup_text)["status"] == "fail"
    near = {k: [dict(r) for r in v] for k, v in splits.items()}
    near["test"].append(_row("X3", base_a + "巳"))
    assert c1_checks.check_near_split_overlap(near, threshold=0.9)["status"] == "fail"
    # 污染检查：无评测集 skip，命中 fail，干净 pass
    assert c1_checks.check_contamination(splits)["status"] == "skip"
    hit = c1_checks.check_contamination(splits, eval_texts=["甲乙丙丁戊"])
    assert hit["status"] == "fail"
    clean = c1_checks.check_contamination(splits, eval_texts=["完全无关的新文本内容"])
    assert clean["status"] == "pass"
    # PII 出现在标题等字段也要能抓到
    pii = [_row("P1", "正常文本", title="含 [手机号] 的标题")]
    assert c1_checks.check_pii(pii)["status"] == "fail"
    # 许可不明 / 缺字段 / 计数不守恒应失败
    bad_license = [_row("L1", "测试", license_name="unknown")]
    assert c1_checks.check_license(bad_license)["status"] == "fail"
    bad_row = _row("M1", "庚")
    del bad_row["title"]
    assert c1_checks.check_schema([bad_row])["status"] == "fail"
    stats = {
        "raw": 10,
        "license_dropped": 2,
        "clean_dropped": 1,
        "exact_dropped": 1,
        "near_dropped": 1,
        "final": 5,
        "train": 3,
        "val": 1,
        "test": 1,
    }
    assert c1_checks.check_counts(stats)["status"] == "pass"
    stats["final"] = 6
    assert c1_checks.check_counts(stats)["status"] == "fail"


def test_input_validation_errors(tmp_path) -> None:
    with pytest.raises(ValueError):
        slice_manifest.validate_inputs(raw_docs=50, near_threshold=0.9)
    with pytest.raises(ValueError):
        slice_manifest.validate_inputs(raw_docs=100, near_threshold=1.5)


def test_cli_entry_returns_2_on_input_error(tmp_path, monkeypatch) -> None:
    """slice_manifest.main 与 p2_readonly.main 对输入/环境错误返回退出码 2。"""
    code = slice_manifest.main(["--out-dir", str(tmp_path), "--raw-docs", "50"])
    assert code == 2
    monkeypatch.setenv("SHIGUANG_CH47_DIR", str(tmp_path / "no-such-ch47"))
    import p2_readonly

    assert p2_readonly.main() == 2


def test_practice_assertions() -> None:
    """三个 TODO 的输入输出约定；未实现时自动 skip，实现后按断言校验。"""

    def check_license() -> None:
        empty = practice.license_decision({})
        assert empty == {"keep": [], "exclude": [], "excluded_rows": 0, "record": []}
        result = practice.license_decision(
            {"campus_notes": ("synthetic-a", 2), "unknown_source": ("unknown", 1)}
        )
        assert result["keep"] == ["campus_notes"]
        assert result["exclude"] == ["unknown_source"]
        assert result["excluded_rows"] == 1
        excluded = [r for r in result["record"] if r["decision"] == "exclude"]
        assert excluded and excluded[0]["source"] == "unknown_source"

    def check_leak() -> None:
        assert practice.before_split_leak({}) == 0
        splits = {
            "train": [_row("T1", "甲"), _row("T2", "乙")],
            "val": [_row("V1", "甲")],
            "test": [_row("X1", "甲"), _row("X2", "丙")],
        }
        assert practice.before_split_leak(splits) == 2

    def check_counts() -> None:
        assert practice.count_conservation({}) is False
        good = {
            "raw": 10,
            "license_dropped": 2,
            "clean_dropped": 1,
            "exact_dropped": 1,
            "near_dropped": 1,
            "final": 5,
            "train": 3,
            "val": 1,
            "test": 1,
        }
        assert practice.count_conservation(good) is True
        assert practice.count_conservation(dict(good, final=6)) is False
        missing = {k: v for k, v in good.items() if k != "train"}
        assert practice.count_conservation(missing) is False

    _skip_if_not_implemented(check_license)
    _skip_if_not_implemented(check_leak)
    _skip_if_not_implemented(check_counts)
