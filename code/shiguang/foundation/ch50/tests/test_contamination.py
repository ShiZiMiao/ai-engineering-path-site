"""Checks for contamination injection, detection and score inflation."""

from __future__ import annotations

import checks
import contamination
import evaldata
import systems


def test_exact_and_near_leaks_are_detected() -> None:
    items = evaldata.build_items(count=40, seed=2071)
    docs = evaldata.build_train_pool(items, total_docs=60, exact=5, near=2, seed=2074)
    leaked = {row["injected_eval_id"] for row in docs if row["injected_eval_id"]}
    detected = contamination.detect(items, docs)
    flagged = {eval_id for eval_id, row in detected.items() if row["flagged"]}
    assert len(leaked) == 7
    assert leaked.issubset(flagged)
    assert sum(1 for row in detected.values() if row["exact"]) >= 5
    assert sum(1 for row in detected.values() if row["near"]) >= 2


def test_containment_bounds() -> None:
    item = evaldata.build_items(count=4, seed=2071)[0]
    assert contamination.containment(item.input_text, item.input_text) == 1.0
    assert contamination.containment(item.input_text, "完全无关的合成记录") < 0.8


def test_memorizer_inflates_leaked_subsets() -> None:
    items = evaldata.build_items(count=40, seed=2071)
    outputs = systems.build_outputs(items, seed=2072)
    docs = evaldata.build_train_pool(items, total_docs=60, exact=5, near=2, seed=2074)
    leaked = {row["injected_eval_id"] for row in docs if row["injected_eval_id"]}
    weights = {"format": 0.2, "fact": 0.4, "length": 0.2, "coverage": 0.2}
    _, summary = contamination.score_compare(items, outputs, leaked, weights)
    all_rates = summary["all"]
    clean_rates = summary["clean"]
    leaked_rates = summary["leaked"]
    assert isinstance(all_rates, dict)
    assert isinstance(clean_rates, dict)
    assert isinstance(leaked_rates, dict)
    assert leaked_rates["pass_all"] == 1.0
    assert clean_rates["pass_all"] < 1.0
    assert all_rates["pass_all"] > clean_rates["pass_all"]


def test_leaked_reference_passes_all_checks() -> None:
    items = evaldata.build_items(count=40, seed=2071)
    for item in items[:7]:
        assert checks.pass_all(checks.check_all(item, item.reference))
