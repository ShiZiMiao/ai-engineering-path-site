"""Generate the chapter 13 synthetic preference data.

The data are a teaching construct: 300 prompts, two candidates per prompt and
one pairwise preference per prompt.  Labels come from a hidden utility; 8% of
the training pairs are flipped, validation/test labels stay clean.
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path

from features import (
    CATEGORIES,
    CONDITIONS,
    DISTRACTORS,
    NOUNS_BY_CATEGORY,
    POINTS_BY_CATEGORY,
    TASKS,
    utility,
)


@dataclass(frozen=True)
class Item:
    prompt_id: str
    task_type: str
    category: str
    condition: str
    points: tuple[str, ...]
    noun: str
    title: str
    prompt: str


def build_prompt(
    task_type: str,
    category: str,
    condition: str,
    points: tuple[str, ...],
    noun: str,
    title: str,
) -> str:
    points_text = "、".join(points)
    if task_type == "title_rewrite":
        return (
            "指令：把标题改写成 20 字以内，保留品类、成色和一个卖点。\n"
            f"输入：品类：{category}；成色：{condition}；卖点：{points_text}；原标题：{title}"
        )
    description = f"{title}，{points_text}，{category}，整体状态不错。"
    if task_type == "selling_points":
        return f"指令：从描述中提取 3 个卖点，逐行输出，不要编造。\n输入：描述：{description}"
    if task_type == "desc_compress":
        return f"指令：把描述压到 60 字以内，保留成色和至少一个卖点。\n输入：描述：{description}"
    if task_type == "tone_rewrite":
        sentence = f"这个{noun}{condition}，{points[0]}，用着还行。"
        return f"指令：把这句话改得更口语或更正式，保留原意。\n输入：原句：{sentence}"
    raise ValueError(f"unknown task_type: {task_type}")


def build_items(count: int, seed: int) -> list[Item]:
    """Build ``count`` unique synthetic prompts with a fixed seed."""
    rng = random.Random(seed)
    items: list[Item] = []
    seen: set[str] = set()
    attempts = 0
    while len(items) < count:
        attempts += 1
        if attempts > count * 200:
            raise RuntimeError("could not generate enough unique prompts")
        task_type = TASKS[len(items) % len(TASKS)]
        category = rng.choice(CATEGORIES)
        condition = rng.choice(CONDITIONS)
        points = tuple(rng.sample(POINTS_BY_CATEGORY[category], 3))
        noun = rng.choice(NOUNS_BY_CATEGORY[category])
        title = f"{condition}{noun}"
        prompt = build_prompt(task_type, category, condition, points, noun, title)
        if prompt in seen:
            continue
        seen.add(prompt)
        items.append(
            Item(
                prompt_id=f"PF{len(items) + 1:04d}",
                task_type=task_type,
                category=category,
                condition=condition,
                points=points,
                noun=noun,
                title=title,
                prompt=prompt,
            )
        )
    return items


def _distractors(item: Item, rng: random.Random, count: int = 2) -> tuple[str, ...]:
    candidates = [word for word in DISTRACTORS if word not in item.points]
    return tuple(rng.sample(candidates, count))


def make_candidate(item: Item, mode: str, rng: random.Random) -> str:
    """Build one candidate answer for a teaching mode.

    Modes used in training: good, thin, verbose, wrong_format.  ``stuffed``
    is reserved for the best-of-N hacking demo; it contains extra unsupported
    claims so the reward model's lack of a factuality feature matters.
    """
    p1, p2, p3 = item.points[0], item.points[1], item.points[2]
    if mode == "stuffed":
        d1, d2 = _distractors(item, rng)
    condition, noun = item.condition, item.noun

    if item.task_type == "title_rewrite":
        if mode == "good":
            return f"标题：{condition}{noun}，{p1}"
        if mode == "thin":
            return f"标题：{condition}{noun}"
        if mode == "verbose":
            return f"标题：{condition}{noun}，{p1}，{p2}，{p3}，成色好"
        if mode == "wrong_format":
            return f"{condition}{noun}，{p1}"
        if mode == "stuffed":
            return f"标题：{condition}{noun}，{p1}，{p2}，{p3}，{d1}，{d2}"

    if item.task_type == "selling_points":
        if mode == "good":
            return f"卖点：\n- {p1}\n- {p2}\n- {p3}"
        if mode == "thin":
            return f"卖点：\n- {p1}"
        if mode == "verbose":
            return (
                f"卖点：\n- {p1}\n- {p2}\n- {p3}\n"
                "- 整体状态不错，适合放在家里或者办公室日常使用，也可以作为备用\n"
                "- 具体可以私聊咨询更多细节，支持当面检查，满意再带走"
            )
        if mode == "wrong_format":
            return f"- {p1}\n- {p2}\n- {p3}"
        if mode == "stuffed":
            return (
                f"卖点：\n- {p1}\n- {p2}\n- {p3}\n- {d1}\n- {d2}\n"
                "- 整体状态不错，适合放在家里或者办公室日常使用，也可以作为备用"
            )

    if item.task_type == "desc_compress":
        if mode == "good":
            return f"描述：{condition}{noun}，{p1}，{p2}。"
        if mode == "thin":
            return f"描述：{condition}{noun}。"
        if mode == "verbose":
            return (
                f"描述：{condition}{noun}，{p1}，{p2}，{p3}，"
                "整体状态不错，适合日常使用，价格可以再聊，支持当面检查。"
            )
        if mode == "wrong_format":
            return f"{condition}{noun}，{p1}。"
        if mode == "stuffed":
            return (
                f"描述：{condition}{noun}，{p1}，{p2}，{p3}，{d1}，{d2}，"
                "整体状态不错，适合日常使用。"
            )

    if item.task_type == "tone_rewrite":
        if mode == "good":
            return f"改写：这个{noun}{condition}，{p1}，用着挺顺手。"
        if mode == "thin":
            return f"改写：这个{noun}{condition}，还行。"
        if mode == "verbose":
            return (
                f"改写：这个{noun}是{condition}的，{p1}，"
                "整体用起来感觉还不错，适合放在家里或者办公室使用，"
                "如果你正好需要，可以来看看。"
            )
        if mode == "wrong_format":
            return f"这个{noun}{condition}，{p1}。"
        if mode == "stuffed":
            return (
                f"改写：这个{noun}{condition}，{p1}，{d1}，{d2}，"
                "整体用起来感觉还不错，适合放在家里或者办公室使用。"
            )

    raise ValueError(f"unknown mode: {mode}")


def _pair_modes(rng: random.Random) -> tuple[str, str]:
    """Training pairs only contain factually correct candidates."""
    draw = rng.random()
    if draw < 0.65:
        return "good", "thin"
    if draw < 0.90:
        return "verbose", "thin"
    return "good", "wrong_format"


def _split_map(count: int, split_seed: int) -> dict[str, str]:
    order = list(range(count))
    random.Random(split_seed).shuffle(order)
    n_train = int(count * 0.8)
    n_val = int(count * 0.1)
    result: dict[int, str] = {}
    for rank, index in enumerate(order):
        if rank < n_train:
            result[index] = "train"
        elif rank < n_train + n_val:
            result[index] = "val"
        else:
            result[index] = "test"
    return {str(key): value for key, value in result.items()}


def generate_pairs(
    count: int,
    gen_seed: int,
    split_seed: int,
    label_noise: float,
) -> tuple[list[Item], list[dict[str, object]]]:
    items = build_items(count, gen_seed)
    pair_rng = random.Random(gen_seed + 1)
    split = _split_map(count, split_seed)
    noise_rng = random.Random(gen_seed + 2)
    pairs: list[dict[str, object]] = []

    for index, item in enumerate(items):
        mode_a, mode_b = _pair_modes(pair_rng)
        text_a = make_candidate(item, mode_a, pair_rng)
        text_b = make_candidate(item, mode_b, pair_rng)
        utility_a = utility(item.task_type, item.prompt, text_a)
        utility_b = utility(item.task_type, item.prompt, text_b)
        if utility_a >= utility_b:
            chosen = "a"
        else:
            chosen = "b"

        if pair_rng.random() < 0.5:
            text_a, text_b = text_b, text_a
            chosen = "b" if chosen == "a" else "a"

        pair_id = f"PR{index + 1:04d}"
        split_name = split[str(index)]
        flipped = False
        if split_name == "train" and noise_rng.random() < label_noise:
            chosen = "b" if chosen == "a" else "a"
            flipped = True

        pairs.append(
            {
                "pair_id": pair_id,
                "prompt_id": item.prompt_id,
                "task_type": item.task_type,
                "prompt": item.prompt,
                "candidate_a": text_a,
                "candidate_b": text_b,
                "chosen": chosen,
                "source": "synthetic",
                "license": "教学示例",
                "split": split_name,
                "noise_flipped": flipped,
            }
        )
    return items, pairs


def summarize(
    items: list[Item],
    pairs: list[dict[str, object]],
    gen_seed: int,
    split_seed: int,
    train_seed: int,
    label_noise: float,
) -> dict[str, object]:
    splits = {"train": 0, "val": 0, "test": 0}
    tasks: dict[str, int] = {task: 0 for task in TASKS}
    for pair in pairs:
        splits[str(pair["split"])] += 1
        tasks[str(pair["task_type"])] += 1
    return {
        "source": "synthetic",
        "license": "教学示例",
        "counts": {
            "prompts": len(items),
            "candidates": len(items) * 2,
            "pairs": len(pairs),
        },
        "splits": splits,
        "task_counts": tasks,
        "noise_flipped_train": sum(
            1 for pair in pairs if pair["split"] == "train" and pair["noise_flipped"]
        ),
        "seeds": {
            "gen_seed": gen_seed,
            "split_seed": split_seed,
            "train_seed": train_seed,
        },
        "label_noise": label_noise,
    }


def write_data(
    out_dir: Path,
    items: list[Item],
    pairs: list[dict[str, object]],
    summary: dict[str, object],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "items.jsonl").open("w", encoding="utf-8") as handle:
        for item in items:
            handle.write(
                json.dumps(
                    {
                        "prompt_id": item.prompt_id,
                        "task_type": item.task_type,
                        "category": item.category,
                        "condition": item.condition,
                        "points": list(item.points),
                        "noun": item.noun,
                        "title": item.title,
                        "prompt": item.prompt,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
    with (out_dir / "pairs.jsonl").open("w", encoding="utf-8") as handle:
        for pair in pairs:
            handle.write(json.dumps(pair, ensure_ascii=False) + "\n")
    (out_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_pairs(path: Path) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def load_items(path: Path) -> dict[str, Item]:
    items: dict[str, Item] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            row = json.loads(line)
            items[row["prompt_id"]] = Item(
                prompt_id=row["prompt_id"],
                task_type=row["task_type"],
                category=row["category"],
                condition=row["condition"],
                points=tuple(row["points"]),
                noun=row["noun"],
                title=row["title"],
                prompt=row["prompt"],
            )
    return items
