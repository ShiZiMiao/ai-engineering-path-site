"""Cost accounting for P3: annotation hours, inference seconds, VLM tokens."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Callable

from config import COST
from routes import vlm_cost_model


def annotation_hours(results_dir: Path) -> dict[str, Any]:
    path = Path(results_dir) / "annotation_cost.json"
    if not path.exists():
        return {"total_hours": None, "note": "run annotate first"}
    return json.loads(path.read_text(encoding="utf-8"))


def inference_seconds_per_1000(
    paths: list[str],
    predict: Callable[[list[str]], list[dict[str, str]]],
    repeats: int = 3,
) -> dict[str, float | int]:
    """Measure wall-clock seconds per 1,000 images; median of repeated runs."""
    timings = []
    for _ in range(repeats):
        start = time.perf_counter()
        predict(paths)
        timings.append(time.perf_counter() - start)
    timings.sort()
    median = timings[len(timings) // 2]
    per_1000 = median * (1000.0 / max(1, len(paths)))
    return {
        "n_images": len(paths),
        "repeats": repeats,
        "median_seconds": median,
        "seconds_per_1000": per_1000,
    }


def human_review_scenario(joint_accuracy: float, n_images: int = 1000) -> dict[str, float | int]:
    """Assumption-based time account for manual entry vs prefill + confirmation."""
    manual_hours = n_images * COST["manual_entry_sec"] / 3600.0
    errors = max(0, int(round((1.0 - joint_accuracy) * n_images)))
    prefill_hours = (n_images * COST["confirm_sec"] + errors * COST["fix_sec"]) / 3600.0
    return {
        "n_images": n_images,
        "joint_accuracy": joint_accuracy,
        "estimated_errors": errors,
        "manual_hours": manual_hours,
        "prefill_hours": prefill_hours,
        "saved_hours": manual_hours - prefill_hours,
        "note": "Assumption-based scenario, not a measured time study.",
    }


def frontier(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Mark routes dominated on both joint accuracy and inference seconds.

    Only routes with the same joint dimension (e.g. three-dim vs four-dim) are
    compared; otherwise a route that covers text would be called "dominated"
    by a route that does not.
    """
    usable = [
        (index, row)
        for index, row in enumerate(rows)
        if isinstance(row.get("joint"), (int, float))
        and isinstance(row.get("inference_seconds_per_1000"), (int, float))
        and row.get("joint_dims")
    ]
    out = []
    for index, row in enumerate(rows):
        item = dict(row)
        if any(index == usable_index for usable_index, _ in usable):
            dominated = any(
                other_index != index
                and other.get("joint_dims") == row.get("joint_dims")
                and other["joint"] >= row["joint"]
                and other["inference_seconds_per_1000"] <= row["inference_seconds_per_1000"]
                and (
                    other["joint"] > row["joint"]
                    or other["inference_seconds_per_1000"] < row["inference_seconds_per_1000"]
                )
                for other_index, other in usable
            )
            item["dominated"] = dominated
        else:
            item["dominated"] = None
        out.append(item)
    return out


def run_cost(
    results_dir: Path,
    routes: list[dict[str, Any]],
    inference: dict[str, Any],
    training: dict[str, Any] | None = None,
    output: Path | None = None,
) -> dict[str, Any]:
    anno = annotation_hours(results_dir)
    vlm = vlm_cost_model()
    payload = {
        "annotation": anno,
        "training": training or {},
        "inference": inference,
        "vlm": vlm,
        "routes": frontier(routes),
        "note": (
            "Annotation hours are estimates from assumed seconds; training minutes and "
            "inference seconds are measured on this machine; VLM tokens are estimated. "
            "No money conversion."
        ),
    }
    if output is not None:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return payload
