"""Checks for the four rule-based evaluation criteria."""

from __future__ import annotations

import checks
import evaldata
import systems


def _one_per_task() -> dict[str, evaldata.EvalItem]:
    items = evaldata.build_items(count=4, seed=2071)
    return {item.task_type: item for item in items}


def test_reference_passes_all_checks() -> None:
    for item in _one_per_task().values():
        result = checks.check_all(item, item.reference)
        assert checks.pass_all(result), (item.task_type, result)


def test_wrong_format_fails_format_only() -> None:
    for item in _one_per_task().values():
        result = checks.check_all(item, systems.wrong_format(item))
        assert not result["format"]
        assert result["fact"]


def test_stuffed_fails_fact() -> None:
    for item in _one_per_task().values():
        output = systems.stuffed(item)
        result = checks.check_all(item, output)
        assert not result["fact"], (item.task_type, output)


def test_verbose_fails_length_for_text_tasks() -> None:
    for task_type, item in _one_per_task().items():
        if task_type == "selling_points":
            continue
        result = checks.check_all(item, systems.verbose(item))
        assert not result["length"], (task_type, systems.verbose(item))


def test_thin_fails_coverage_or_length() -> None:
    for task_type, item in _one_per_task().items():
        output = systems.thin(item)
        result = checks.check_all(item, output)
        if task_type in {"title_rewrite", "desc_compress", "selling_points"}:
            assert not result["coverage"], (task_type, output)
