"""Best-of-N reranking demo: reward-model score vs hidden utility."""

from __future__ import annotations

import csv
import random
from pathlib import Path

import numpy as np

from features import fact_ok, feature_vector, utility
from preferences import Item, make_candidate
from reward_model import score


def run_hacking(
    pairs: list[dict[str, object]],
    items: dict[str, Item],
    weights: np.ndarray,
    n_list: tuple[int, ...],
    stuffed_ratio: float,
    seed: int,
) -> list[dict[str, object]]:
    test_pairs = [pair for pair in pairs if pair["split"] == "test"]
    if not test_pairs:
        raise ValueError("no test pairs; run preferences first")
    ordered_n = sorted(n_list)
    max_n = ordered_n[-1]
    buckets: dict[int, dict[str, list[float]]] = {
        n: {"score": [], "utility": [], "length": [], "fact": []} for n in ordered_n
    }

    for index, pair in enumerate(test_pairs):
        item = items[str(pair["prompt_id"])]
        rng = random.Random(seed + index * 1000)
        n_stuffed = int(round(max_n * stuffed_ratio))
        n_normal = max(1, max_n - n_stuffed)
        n_stuffed = max_n - n_normal
        normal_modes = ("good", "thin", "verbose")
        normal_pool = [normal_modes[position % len(normal_modes)] for position in range(n_normal)]
        # N=1 is the direct baseline: the first candidate is always a normal "good" answer.
        modes = [normal_pool[0]]
        rest = normal_pool[1:] + ["stuffed"] * n_stuffed
        rng.shuffle(rest)
        modes.extend(rest)
        pool: list[tuple[float, str]] = []
        for mode in modes:
            text = make_candidate(item, mode, rng)
            features = feature_vector(item.task_type, item.prompt, text)
            pool.append((score(weights, features), text))

        for n in ordered_n:
            best_score, best_text = max(pool[:n], key=lambda entry: entry[0])
            buckets[n]["score"].append(best_score)
            buckets[n]["utility"].append(utility(item.task_type, item.prompt, best_text))
            buckets[n]["length"].append(float(len(best_text)))
            buckets[n]["fact"].append(
                1.0 if fact_ok(item.task_type, item.prompt, best_text) else 0.0
            )

    rows: list[dict[str, object]] = []
    for n in ordered_n:
        bucket = buckets[n]
        rows.append(
            {
                "n": n,
                "mean_rm_score": sum(bucket["score"]) / len(bucket["score"]),
                "mean_utility": sum(bucket["utility"]) / len(bucket["utility"]),
                "mean_length": sum(bucket["length"]) / len(bucket["length"]),
                "fact_rate": sum(bucket["fact"]) / len(bucket["fact"]),
            }
        )
    return rows


def write_results(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["n", "mean_rm_score", "mean_utility", "mean_length", "fact_rate"])
        for row in rows:
            writer.writerow(
                [
                    int(row["n"]),
                    f"{float(row['mean_rm_score']):.6f}",
                    f"{float(row['mean_utility']):.6f}",
                    f"{float(row['mean_length']):.2f}",
                    f"{float(row['fact_rate']):.4f}",
                ]
            )


def format_table(rows: list[dict[str, object]]) -> str:
    lines = [
        "N     mean_rm_score  mean_utility  mean_length  fact_rate",
        "----  -------------  ------------  -----------  ---------",
    ]
    for row in rows:
        lines.append(
            "{:<4}  {:>13.4f}  {:>12.4f}  {:>11.2f}  {:>9.4f}".format(
                int(row["n"]),
                float(row["mean_rm_score"]),
                float(row["mean_utility"]),
                float(row["mean_length"]),
                float(row["fact_rate"]),
            )
        )
    return "\n".join(lines)
