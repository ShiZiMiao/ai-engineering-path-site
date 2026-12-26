"""Build the chapter 14 synthetic evaluation data.

The data are a teaching construct: 240 product-copy items, two deterministic
systems (v1/v2), 240 pairwise human preferences and 40 double labels.  The
outputs come from templates, not from any real model.  Counts and seeds are
written to ``summary.json``; the text never claims measured model quality.
"""

from __future__ import annotations

import csv
import hashlib
import json
import random
from dataclasses import dataclass
from pathlib import Path

import checks
import systems


@dataclass(frozen=True)
class EvalItem:
    """One evaluation item with checkable input fields and a reference answer."""

    eval_id: str
    task_type: str
    category: str
    condition: str
    points: tuple[str, ...]
    noun: str
    prompt: str
    input_text: str
    max_chars: int
    min_points: int
    reference: str


def _instruction(task_type: str) -> str:
    if task_type == "title_rewrite":
        return "把标题改写成 20 字以内，保留品类、成色和一个卖点。"
    if task_type == "selling_points":
        return "从描述中提取 3 个卖点，逐行输出，不要编造。"
    if task_type == "desc_compress":
        return "把描述压到 60 字以内，保留成色和至少一个卖点。"
    if task_type == "tone_rewrite":
        return "把这句话改得更口语或更正式，保留原意。"
    raise ValueError(f"unknown task_type: {task_type}")


def _input_text(
    task_type: str,
    category: str,
    condition: str,
    points: tuple[str, ...],
    noun: str,
) -> str:
    points_text = "、".join(points)
    if task_type == "title_rewrite":
        return (
            f"品类：{category}；成色：{condition}；卖点：{points_text}；原标题：{condition}{noun}"
        )
    if task_type in {"selling_points", "desc_compress"}:
        return f"描述：{condition}{noun}，{points_text}，整体状态不错。"
    if task_type == "tone_rewrite":
        return f"原句：这个{condition}{noun}，{points[0]}，用着还行。"
    raise ValueError(f"unknown task_type: {task_type}")


def _reference(
    task_type: str,
    condition: str,
    points: tuple[str, ...],
    noun: str,
) -> str:
    p1, p2, p3 = points
    if task_type == "title_rewrite":
        return f"标题：{condition}{noun}，{p1}"
    if task_type == "selling_points":
        return f"卖点：\n- {p1}\n- {p2}\n- {p3}"
    if task_type == "desc_compress":
        return f"描述：{condition}{noun}，{p1}，{p2}。"
    if task_type == "tone_rewrite":
        return f"改写：这个{condition}{noun}{p1}，用着还行。"
    raise ValueError(f"unknown task_type: {task_type}")


def _max_chars(task_type: str) -> int:
    return 20 if task_type == "title_rewrite" else 60


def _min_points(task_type: str) -> int:
    return 3 if task_type == "selling_points" else 1


def build_items(count: int = 240, seed: int = 2071) -> list[EvalItem]:
    """Build ``count`` items, evenly split across the four tasks."""
    if count < len(checks.TASKS):
        raise ValueError("count must be at least the number of tasks")
    rng = random.Random(seed)
    items: list[EvalItem] = []
    seen: set[str] = set()
    per_task = count // len(checks.TASKS)
    remainder = count % len(checks.TASKS)
    for task_index, task_type in enumerate(checks.TASKS):
        target = per_task + (1 if task_index < remainder else 0)
        made = 0
        attempts = 0
        while made < target:
            attempts += 1
            if attempts > target * 500:
                raise RuntimeError(f"could not generate enough unique {task_type} items")
            category = rng.choice(checks.CATEGORIES)
            condition = rng.choice(checks.CONDITIONS)
            points = tuple(rng.sample(checks.POINTS_BY_CATEGORY[category], 3))
            noun = rng.choice(checks.NOUNS_BY_CATEGORY[category])
            prompt = _instruction(task_type)
            input_text = _input_text(task_type, category, condition, points, noun)
            key = f"{task_type}|{input_text}"
            if key in seen:
                continue
            seen.add(key)
            items.append(
                EvalItem(
                    eval_id=f"EV{len(items) + 1:04d}",
                    task_type=task_type,
                    category=category,
                    condition=condition,
                    points=points,
                    noun=noun,
                    prompt=prompt,
                    input_text=input_text,
                    max_chars=_max_chars(task_type),
                    min_points=_min_points(task_type),
                    reference=_reference(task_type, condition, points, noun),
                )
            )
            made += 1
    return items


def _bucket(key: str, salt: str) -> int:
    digest = hashlib.sha256(f"{key}:{salt}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def build_outputs(items: list[EvalItem], seed: int = 2072) -> list[dict[str, str]]:
    """Delegate to :mod:`systems`; kept here for a stable data API."""
    return systems.build_outputs(items, seed)


def _utility(item: EvalItem, output: str) -> float:
    fact = float(checks.fact_ok(item.task_type, item.input_text, output, item.prompt))
    coverage = checks.coverage_count(output) / 3.0
    fmt = float(checks.format_ok(item.task_type, output))
    within = float(checks.length_ok(item.task_type, output))
    answer = checks.body(output, item.task_type)
    too_long = max(0, len(answer) - item.max_chars) / item.max_chars
    return 2.0 * fact + 1.2 * coverage + 0.6 * fmt + 0.3 * within - 0.8 * too_long


def _flip(choice: str) -> str:
    return {"v1": "v2", "v2": "v1", "tie": "v2"}[choice]


def _choice(item: EvalItem, v1: str, v2: str, seed: int, noise_pct: int) -> str:
    delta = _utility(item, v1) - _utility(item, v2)
    if abs(delta) < 0.05:
        choice = "tie"
    elif delta > 0:
        choice = "v1"
    else:
        choice = "v2"
    if _bucket(item.eval_id, f"label:{seed}") < noise_pct:
        choice = _flip(choice)
    return choice


def build_preferences(
    items: list[EvalItem],
    outputs: list[dict[str, str]],
    seed: int = 2073,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Build 240 pairwise preferences and 40 double labels.

    The labels come from a hidden utility plus deterministic label noise; they
    are a teaching construct, not real user preferences.
    """
    by_item: dict[str, dict[str, str]] = {}
    for row in outputs:
        by_item.setdefault(row["eval_id"], {})[row["system"]] = row["output"]
    preferences: list[dict[str, str]] = []
    double_labels: list[dict[str, str]] = []
    for index, item in enumerate(items):
        v1 = by_item[item.eval_id]["v1"]
        v2 = by_item[item.eval_id]["v2"]
        choice = _choice(item, v1, v2, seed=seed, noise_pct=10)
        pair_id = f"PV{index + 1:04d}"
        double = index % 6 == 0
        preferences.append(
            {
                "pair_id": pair_id,
                "eval_id": item.eval_id,
                "human_choice": choice,
                "labeler": "A1",
                "double_labeled": "true" if double else "false",
            }
        )
        if double:
            choice2 = _choice(item, v1, v2, seed=seed + 1, noise_pct=20)
            double_labels.append(
                {
                    "pair_id": pair_id,
                    "eval_id": item.eval_id,
                    "human2_choice": choice2,
                    "labeler": "A2",
                }
            )
    return preferences, double_labels


def build_train_pool(
    items: list[EvalItem],
    total_docs: int = 2000,
    exact: int = 30,
    near: int = 10,
    seed: int = 2074,
) -> list[dict[str, str]]:
    """Build a synthetic training pool with exact and near-duplicate leaks.

    The seed rotates which items leak; the counts stay fixed.  Exact and near
    leaks are stratified across the four tasks; the clean subset keeps the same
    task mix as the full evaluation set.
    """
    if exact + near > len(items):
        raise ValueError("not enough items for the requested injections")
    docs: list[dict[str, str]] = []
    for index in range(total_docs):
        docs.append(
            {
                "doc_id": f"TD{index + 1:04d}",
                "text": f"合成训练记录 {index + 1:04d}：这是一条与评测无关的商品说明。",
                "injected_eval_id": "",
            }
        )
    by_task: dict[str, list[EvalItem]] = {task: [] for task in checks.TASKS}
    for item in items:
        by_task[item.task_type].append(item)
    exact_slots = [exact // 4 + (1 if index < exact % 4 else 0) for index in range(4)]
    near_slots = [near // 4 + (1 if index < near % 4 else 0) for index in range(4)]
    chosen: list[tuple[EvalItem, str]] = []
    for task_index, task in enumerate(checks.TASKS):
        pool = by_task[task]
        need = exact_slots[task_index] + near_slots[task_index]
        shift = (seed + task_index * 11) % len(pool)
        selected = (pool[shift:] + pool[:shift])[:need]
        chosen.extend((item, "exact") for item in selected[: exact_slots[task_index]])
        chosen.extend((item, "near") for item in selected[exact_slots[task_index] : need])
    if len(chosen) != exact + near:
        raise RuntimeError("stratified injection did not produce the requested count")
    for index, (item, kind) in enumerate(chosen):
        text = item.input_text
        if kind == "near":
            text = text.replace("，", "， ", 1)
            if text == item.input_text:
                middle = len(text) // 2
                text = text[:middle] + " " + text[middle:]
        docs[index]["text"] = f"合成训练记录 {index + 1:04d}：{text}。补充说明：仅用于教学。"
        docs[index]["injected_eval_id"] = item.eval_id
    return docs


def write_csv(path: Path, rows: list[dict[str, str]], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_items(path: Path) -> list[EvalItem]:
    rows = read_csv(path)
    return [
        EvalItem(
            eval_id=row["eval_id"],
            task_type=row["task_type"],
            category=row["category"],
            condition=row["condition"],
            points=tuple(row["points"].split("|")),
            noun=row["noun"],
            prompt=row["prompt"],
            input_text=row["input_text"],
            max_chars=int(row["max_chars"]),
            min_points=int(row["min_points"]),
            reference=row["reference"],
        )
        for row in rows
    ]


def write_data(
    out_dir: Path,
    items: list[EvalItem],
    outputs: list[dict[str, str]],
    preferences: list[dict[str, str]],
    double_labels: list[dict[str, str]],
    docs: list[dict[str, str]],
    summary: dict[str, object],
) -> None:
    write_csv(
        out_dir / "eval_items.csv",
        [
            {
                "eval_id": item.eval_id,
                "task_type": item.task_type,
                "category": item.category,
                "condition": item.condition,
                "points": "|".join(item.points),
                "noun": item.noun,
                "prompt": item.prompt,
                "input_text": item.input_text,
                "max_chars": str(item.max_chars),
                "min_points": str(item.min_points),
                "reference": item.reference,
            }
            for item in items
        ],
        [
            "eval_id",
            "task_type",
            "category",
            "condition",
            "points",
            "noun",
            "prompt",
            "input_text",
            "max_chars",
            "min_points",
            "reference",
        ],
    )
    write_csv(
        out_dir / "outputs.csv",
        outputs,
        ["eval_id", "system", "output", "output_seed"],
    )
    write_csv(
        out_dir / "preferences.csv",
        preferences,
        ["pair_id", "eval_id", "human_choice", "labeler", "double_labeled"],
    )
    write_csv(
        out_dir / "double_labels.csv",
        double_labels,
        ["pair_id", "eval_id", "human2_choice", "labeler"],
    )
    write_csv(
        out_dir / "train_pool.csv",
        docs,
        ["doc_id", "text", "injected_eval_id"],
    )
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def summarize(
    items: list[EvalItem],
    outputs: list[dict[str, str]],
    preferences: list[dict[str, str]],
    double_labels: list[dict[str, str]],
    docs: list[dict[str, str]],
    seeds: dict[str, int],
) -> dict[str, object]:
    by_task = {task: 0 for task in checks.TASKS}
    for item in items:
        by_task[item.task_type] += 1
    return {
        "counts": {
            "items": len(items),
            "outputs": len(outputs),
            "preferences": len(preferences),
            "double_labels": len(double_labels),
            "train_docs": len(docs),
        },
        "by_task": by_task,
        "seeds": seeds,
        "design": {
            "v1_wrong_format_pct": 20,
            "v1_thin_pct": 20,
            "v2_stuffed_pct": 10,
            "v2_verbose_pct": 10,
            "overall_weights": {"format": 0.2, "fact": 0.4, "length": 0.2, "coverage": 0.2},
            "guardrails": ["format", "fact", "length"],
        },
        "note": "Teaching construct; outputs are template-generated, not model inference.",
    }
