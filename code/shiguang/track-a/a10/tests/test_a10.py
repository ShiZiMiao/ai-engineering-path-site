"""A10 离线检查测试：check_cost_latency.py 的正反例。

不连接真实模型/缓存/向量库：只验证离线文本/结构 + 小段行为检查；
所有数据为构造夹具，不是数据集或真实账单。
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from check_cost_latency import BASE_DIR, run_checks

COPY_FILES = (
    "router.py",
    "token_budget.py",
    "cache.py",
    "semantic_cache.py",
    "batch.py",
    "ledger.py",
    "main.py",
    "check_cost_latency.py",
    "README.md",
    "RUNS.md",
    "CHECKLIST.md",
    "DATA_CARD.md",
    "review-record.md",
    "requirements.txt",
    "pyproject.toml",
    ".gitignore",
)
COPY_DIRS = ("fixtures", "tests")


def copy_project(tmp_path: Path) -> Path:
    target = tmp_path / "a10"
    target.mkdir()
    for name in COPY_FILES:
        if (BASE_DIR / name).is_file():
            shutil.copy2(BASE_DIR / name, target / name)
    for dirname in COPY_DIRS:
        if (BASE_DIR / dirname).is_dir():
            shutil.copytree(BASE_DIR / dirname, target / dirname)
    return target


def failed_names(base_dir: Path) -> list[str]:
    return [name for name, ok, _ in run_checks(base_dir) if not ok]


def detail_of(base_dir: Path, name: str) -> str:
    for item_name, ok, detail in run_checks(base_dir):
        if item_name == name and not ok:
            return detail
    return ""


def test_checks_all_pass_on_project() -> None:
    assert failed_names(BASE_DIR) == []


def test_rejects_missing_fallback_tier(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "fixtures" / "route_table.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    table["rules"][0].pop("fallback_tier")
    path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    assert "路由规则与回退" in failed_names(base)


def test_rejects_model_name_in_route_table(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "fixtures" / "route_table.json"
    table = json.loads(path.read_text(encoding="utf-8"))
    table["rules"][0]["tier"] = "gpt-4o-mini"
    path.write_text(json.dumps(table, ensure_ascii=False), encoding="utf-8")
    assert "路由规则与回退" in failed_names(base)


def test_rejects_real_model_name_in_router(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "router.py"
    text = path.read_text(encoding="utf-8") + "\nMODEL_NAME = 'gpt-4o'\n"
    path.write_text(text, encoding="utf-8")
    assert "无真实模型名/价格/网络调用" in failed_names(base)


def test_rejects_network_import(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "router.py"
    text = path.read_text(encoding="utf-8") + "\nimport requests\n"
    path.write_text(text, encoding="utf-8")
    assert "无真实模型名/价格/网络调用" in failed_names(base)


def test_rejects_zero_output_reserve(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "token_budget.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        'if output_reserve <= 0:\n        raise BudgetError("output_reserve 必须大于 0；输出预留为 0 会让模型没有输出空间")',
        "if output_reserve < 0:\n        pass",
    )
    path.write_text(text, encoding="utf-8")
    assert "token 预算与裁剪" in failed_names(base)


def test_rejects_trim_drops_system(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "token_budget.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace("kept = systems + remaining + [current]", "kept = remaining + [current]")
    path.write_text(text, encoding="utf-8")
    assert "token 预算与裁剪" in failed_names(base)


def test_rejects_cache_key_missing_tier(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "cache.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace('    "tier",\n', "")
    path.write_text(text, encoding="utf-8")
    assert "精确缓存与 TTL/隔离" in failed_names(base)


def test_rejects_cache_ttl_disabled(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "cache.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "if at_ms - entry.created_at_ms > entry.ttl_seconds * 1000:",
        "if False:",
    )
    path.write_text(text, encoding="utf-8")
    assert "精确缓存与 TTL/隔离" in failed_names(base)


def test_rejects_no_store_written(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "cache.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        '        if scope == SCOPE_NO_STORE:\n            self.stats["rejected_no_store"] += 1\n            return False\n',
        "",
    )
    path.write_text(text, encoding="utf-8")
    assert "精确缓存与 TTL/隔离" in failed_names(base)


def test_rejects_semantic_skip_entity_check(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "semantic_cache.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        '    if query_entities != entry_entities:\n        return ValidationResult(ok=False, reason="entity_mismatch")\n',
        "",
    )
    path.write_text(text, encoding="utf-8")
    assert "语义缓存与三类误命中" in failed_names(base)


def test_rejects_semantic_skip_negation_check(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "semantic_cache.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "    if query_condition != entry_condition or query_negation != entry_negation:",
        "    if False:",
    )
    path.write_text(text, encoding="utf-8")
    assert "语义缓存与三类误命中" in failed_names(base)


def test_rejects_semantic_uncertain_returns_hit(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "semantic_cache.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "    if any(word in normalized_query for word in UNCERTAIN_WORDS):\n"
        '        return ValidationResult(ok=False, reason="uncertain")\n',
        "",
    )
    text = text.replace(
        "    if len(query_entities) > 1 and query_entities != entry_entities:\n"
        '        return ValidationResult(ok=False, reason="uncertain")\n',
        "",
    )
    path.write_text(text, encoding="utf-8")
    assert "语义缓存与三类误命中" in failed_names(base)


def test_rejects_batch_partial_failure_crashes(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "batch.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "    return JobResult(\n        job_id=job.job_id,\n        ok=False,",
        "    raise RuntimeError('batch aborted')\n    return JobResult(\n        job_id=job.job_id,\n        ok=False,",
    )
    path.write_text(text, encoding="utf-8")
    assert "批处理与部分失败" in failed_names(base)


def test_rejects_interactive_in_batch(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "batch.py"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "            interactive.append(job)",
        "            batchable.append(job)",
    )
    path.write_text(text, encoding="utf-8")
    assert "批处理与部分失败" in failed_names(base)


def test_rejects_price_number_in_placeholder(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "fixtures" / "pricing_placeholders.json"
    pricing = json.loads(path.read_text(encoding="utf-8"))
    pricing["input_per_1m_tokens"] = 2.0
    path.write_text(json.dumps(pricing, ensure_ascii=False), encoding="utf-8")
    assert "成本核算表与延迟" in failed_names(base)


def test_rejects_price_number_in_placeholder_output(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "fixtures" / "pricing_placeholders.json"
    pricing = json.loads(path.read_text(encoding="utf-8"))
    pricing["output_per_1m_tokens"] = 8.0
    path.write_text(json.dumps(pricing, ensure_ascii=False), encoding="utf-8")
    assert "成本核算表与延迟" in failed_names(base)


def test_rejects_missing_data_card_wording(tmp_path: Path) -> None:
    base = copy_project(tmp_path)
    path = base / "DATA_CARD.md"
    path.write_text("# 数据\n无边界说明\n", encoding="utf-8")
    assert "清单与文档口径" in failed_names(base)
