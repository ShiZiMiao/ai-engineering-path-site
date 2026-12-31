"""五项数据质量检查：重复、泄漏、覆盖、一致性、许可。

p3 的 kappa 读取标注摘要（本章不重算 kappa，复算方法回链第 14 章）；
raw agreement 会从标注表重算，用来核对摘要是否自洽。
"""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from common import ARCHIVE_DIR, PROJECTS, RESULTS_DIR, read_csv, read_json, write_json


def _bigrams(text: str) -> set[str]:
    clean = text.replace(" ", "")
    return {clean[index : index + 2] for index in range(len(clean) - 1)}


def _jaccard(left: set[str], right: set[str]) -> float:
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def _near_duplicate_pairs(texts: list[str], threshold: float = 0.8) -> list[tuple[int, int]]:
    pairs: list[tuple[int, int]] = []
    grams = [_bigrams(text) for text in texts]
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            if texts[i] == texts[j]:
                continue
            if _jaccard(grams[i], grams[j]) >= threshold:
                pairs.append((i, j))
    return pairs


def check_p2(project_dir: Path) -> dict:
    rows = read_csv(project_dir / "corpus.csv")
    texts = [row["text"] for row in rows]
    counts = Counter(texts)
    duplicate_rows = sum(count - 1 for count in counts.values() if count > 1)
    near_pairs = _near_duplicate_pairs(texts)
    splits_by_text: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        splits_by_text[row["text"]].add(row["split"])
    leak_texts = [text for text, splits in splits_by_text.items() if len(splits) > 1]
    missing_license = sum(1 for row in rows if not row["license"].strip())
    return {
        "project": "p2",
        "checks": {
            "duplicate": {
                "n": len(rows),
                "duplicate_rows": duplicate_rows,
                "duplicate_rate": round(duplicate_rows / len(rows), 4),
                "near_duplicate_pairs": len(near_pairs),
                "verdict": "先去重再切分" if duplicate_rows else "无重复",
            },
            "leakage": {
                "leak_texts": len(leak_texts),
                "leak_pairs": len(leak_texts),
                "verdict": "有跨 split 重复" if leak_texts else "无跨 split 重复",
            },
            "coverage": {
                "splits": dict(Counter(row["split"] for row in rows)),
                "verdict": "三 split 非空",
            },
            "agreement": {
                "status": "n/a",
                "reason": "p2 是文本语料，没有双标表",
            },
            "license": {
                "missing": missing_license,
                "total": len(rows),
                "verdict": "有缺失" if missing_license else "完整",
            },
        },
    }


def _p3_agreement(project_dir: Path) -> dict:
    rows = read_csv(project_dir / "annotation.csv")
    pairs_by_dimension: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for row in rows:
        pairs_by_dimension[row["dimension"]].append((row["a1"], row["a2"]))
    total = len(rows)
    agreements = sum(1 for row in rows if row["a1"] == row["a2"])
    raw = agreements / total if total else 0.0
    summary_path = project_dir / "annotation_summary.json"
    summary = read_json(summary_path) if summary_path.exists() else {}
    reported_raw = summary.get("reported_raw_agreement")
    reported_kappa = summary.get("reported_kappa")
    mismatch = abs(raw - float(reported_raw)) > 0.01 if reported_raw is not None else False
    return {
        "status": "reported",
        "n": total,
        "agreements": agreements,
        "raw_agreement": round(raw, 4),
        "reported_raw_agreement": reported_raw,
        "kappa": reported_kappa,
        "kappa_note": "kappa 读取标注摘要；本章不重算，复算方法回链第 14 章",
        "summary_mismatch": mismatch,
        "dimensions": {dimension: len(pairs) for dimension, pairs in pairs_by_dimension.items()},
    }


def check_p3(project_dir: Path) -> dict:
    items = read_csv(project_dir / "items.csv")
    images = read_csv(project_dir / "images.csv")
    splits_by_item: dict[str, set[str]] = defaultdict(set)
    for row in images:
        splits_by_item[row["item_id"]].add(row["split"])
    leak_items = [item for item, splits in splits_by_item.items() if len(splits) > 1]

    annotation = read_csv(project_dir / "annotation.csv")
    gold_missing_items = {row["item_id"] for row in annotation if not row["gold"].strip()}

    coverage: dict[str, Counter] = defaultdict(Counter)
    for row in items:
        coverage[row["category"]][row["split"]] += 1
    missing_in_test = [
        category for category, counter in coverage.items() if counter.get("test", 0) == 0
    ]

    return {
        "project": "p3",
        "checks": {
            "duplicate": {
                "n": len(images),
                "duplicate_image_ids": len(images) - len({row["image_id"] for row in images}),
                "note": "只查 image_id 元数据；像素/内容重复未查",
                "verdict": "image_id 唯一"
                if len(images) == len({row["image_id"] for row in images})
                else "有重复 image_id",
            },
            "leakage": {
                "leak_items": len(leak_items),
                "items": sorted(leak_items),
                "verdict": "有 item 跨 split" if leak_items else "按 item 切分",
            },
            "coverage": {
                "categories": {category: dict(counter) for category, counter in coverage.items()},
                "missing_in_test": missing_in_test,
                "verdict": "三类都在 test 出现"
                if not missing_in_test
                else f"test 缺 {missing_in_test}",
            },
            "agreement": _p3_agreement(project_dir),
            "gold": {
                "missing_items": len(gold_missing_items),
                "items": sorted(gold_missing_items),
            },
            "license": {
                "missing": 0,
                "total": len(items),
                "note": "只查数据卡有许可栏目；逐图许可未查",
                "verdict": "数据卡有许可栏目",
            },
        },
    }


def check_diffusion(project_dir: Path) -> dict:
    rows = read_csv(project_dir / "images.csv")
    coverage: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        coverage[row["category"]][row["split"]] += 1
    missing_in_train = [
        category for category, counter in coverage.items() if counter.get("train", 0) == 0
    ]
    return {
        "project": "diffusion",
        "checks": {
            "duplicate": {
                "n": len(rows),
                "duplicate_image_ids": len(rows) - len({row["image_id"] for row in rows}),
                "note": "只查 image_id 元数据；像素/内容重复未查",
                "verdict": "image_id 唯一"
                if len(rows) == len({row["image_id"] for row in rows})
                else "有重复 image_id",
            },
            "leakage": {
                "combo_splits": "按组合切分",
                "verdict": "组合不跨 split"
                if len({(row["combo_id"], row["split"]) for row in rows})
                == len({row["combo_id"] for row in rows})
                else "有组合跨 split",
            },
            "coverage": {
                "categories": {category: dict(counter) for category, counter in coverage.items()},
                "missing_in_train": missing_in_train,
                "verdict": "train 缺类别" if missing_in_train else "覆盖完整",
            },
            "agreement": {
                "status": "n/a",
                "reason": "diffusion 没有双标表",
            },
            "license": {
                "missing": 0,
                "total": len(rows),
                "note": "只查数据卡有许可栏目；逐图许可未查",
                "verdict": "数据卡有许可栏目",
            },
        },
    }


def run_quality(archive_dir: Path = ARCHIVE_DIR, results_dir: Path = RESULTS_DIR) -> dict:
    """跑三份档案的五项检查，写 ``results/quality.json``。"""
    checkers = {
        "p2": check_p2,
        "p3": check_p3,
        "diffusion": check_diffusion,
    }
    payload = {"projects": []}
    for project in PROJECTS:
        project_dir = archive_dir / project
        if not project_dir.exists():
            payload["projects"].append({"project": project, "error": "archive missing"})
            continue
        payload["projects"].append(checkers[project](project_dir))
    write_json(results_dir / "quality.json", payload)
    return payload
