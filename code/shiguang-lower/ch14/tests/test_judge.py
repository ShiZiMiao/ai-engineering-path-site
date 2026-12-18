"""Checks for the stub judge and its designed biases."""

from __future__ import annotations

import checks
import evaldata
import judge
import systems


def _items() -> list[evaldata.EvalItem]:
    return evaldata.build_items(count=40, seed=2071)


def test_stub_prefers_stuffed_description() -> None:
    items = evaldata.build_items(count=4, seed=2071)
    item = next(item for item in items if item.task_type == "desc_compress")
    v1 = item.reference
    v2 = systems.stuffed(item)
    assert not checks.fact_ok(item.task_type, item.input_text, v2)
    assert judge.stub_score(item, v2) > judge.stub_score(item, v1)


def test_order_bias_flips_verdict() -> None:
    item = _items()[0]
    v1 = item.reference
    v2 = systems.verbose(item)
    assert judge.judge_pair(item, v1, v2, order="ab", position_bias=1.0) == "v1"
    assert judge.judge_pair(item, v1, v2, order="ba", position_bias=1.0) == "v2"


def test_run_judge_summary_ranges() -> None:
    items = _items()
    outputs = systems.build_outputs(items, seed=2072)
    preferences, double_labels = evaldata.build_preferences(items, outputs, seed=2073)
    rows, summary = judge.run_judge(
        items,
        outputs,
        preferences,
        double_labels,
        position_bias=0.15,
    )
    assert len(rows) == len(items)
    assert summary["n"] == float(len(items))
    assert 0.0 <= summary["agreement"] <= 1.0
    assert -1.0 <= summary["kappa"] <= 1.0
    assert 0.0 <= summary["flip_rate"] <= 1.0
    assert -1.0 <= summary["human_kappa"] <= 1.0
