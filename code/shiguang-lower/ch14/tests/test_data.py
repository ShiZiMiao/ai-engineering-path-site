"""Checks for the synthetic evaluation data shapes and counts."""

from __future__ import annotations

import evaldata
import systems


def test_item_counts_and_ids() -> None:
    items = evaldata.build_items(count=240, seed=2071)
    assert len(items) == 240
    assert len({item.eval_id for item in items}) == 240
    by_task = {
        task: 0 for task in ("title_rewrite", "selling_points", "desc_compress", "tone_rewrite")
    }
    for item in items:
        by_task[item.task_type] += 1
        assert len(item.points) == 3
        assert item.eval_id.startswith("EV")
    assert by_task == {
        "title_rewrite": 60,
        "selling_points": 60,
        "desc_compress": 60,
        "tone_rewrite": 60,
    }


def test_outputs_preferences_and_double_labels() -> None:
    items = evaldata.build_items(count=240, seed=2071)
    outputs = systems.build_outputs(items, seed=2072)
    preferences, double_labels = evaldata.build_preferences(items, outputs, seed=2073)
    assert len(outputs) == 480
    assert len(preferences) == 240
    assert len(double_labels) == 40
    assert sum(1 for row in preferences if row["double_labeled"] == "true") == 40
    assert {row["system"] for row in outputs} == {"v1", "v2"}


def test_train_pool_counts() -> None:
    items = evaldata.build_items(count=240, seed=2071)
    docs = evaldata.build_train_pool(items, total_docs=2000, exact=30, near=10, seed=2074)
    injected = [row for row in docs if row["injected_eval_id"]]
    assert len(docs) == 2000
    assert len(injected) == 40
    assert len({row["injected_eval_id"] for row in injected}) == 40


def test_generation_is_deterministic() -> None:
    first = evaldata.build_items(count=40, seed=2071)
    second = evaldata.build_items(count=40, seed=2071)
    assert [item.eval_id for item in first] == [item.eval_id for item in second]
    assert [item.reference for item in first] == [item.reference for item in second]


def test_output_and_contam_seeds_change_selection() -> None:
    items = evaldata.build_items(count=60, seed=2071)
    first = systems.build_outputs(items, seed=2072)
    second = systems.build_outputs(items, seed=2073)
    assert first != second
    docs_a = evaldata.build_train_pool(items, total_docs=100, exact=8, near=4, seed=2074)
    docs_b = evaldata.build_train_pool(items, total_docs=100, exact=8, near=4, seed=2075)
    leaked_a = {row["injected_eval_id"] for row in docs_a if row["injected_eval_id"]}
    leaked_b = {row["injected_eval_id"] for row in docs_b if row["injected_eval_id"]}
    assert len(leaked_a) == len(leaked_b) == 12
    assert leaked_a != leaked_b
