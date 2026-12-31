"""Data helpers for the chapter 18 retrieval labs.

The product catalogue is the chapter 17 teaching set (400 listings, 100
families).  The ANN lab uses a separate, purely numeric synthetic set: it has
no product meaning and is only used to study index mechanics.
"""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from pathlib import Path

import numpy as np

CATEGORIES = ("数码", "图书", "生活用品", "家具")
EXPECTED_ROWS = 400
EXPECTED_FAMILIES = 100
EXPECTED_SPLITS = {"train": 60, "val": 20, "test": 20}


@dataclass(frozen=True)
class Listing:
    listing_id: str
    family_id: str
    title: str
    desc: str
    category: str
    condition: str
    is_accessory: int
    confusable_with: str


def read_listings(path: Path) -> list[Listing]:
    """Read the chapter 17 CSV and fail loudly if the shape changed."""
    if not path.exists():
        raise FileNotFoundError(f"missing {path}; run `cd ../ch17 && python main.py data` first")
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != EXPECTED_ROWS:
        raise ValueError(f"expected {EXPECTED_ROWS} data rows, got {len(rows)}")
    listings = [
        Listing(
            listing_id=row["listing_id"],
            family_id=row["family_id"],
            title=row["title"],
            desc=row["desc"],
            category=row["category"],
            condition=row["condition"],
            is_accessory=int(row["is_accessory"]),
            confusable_with=row["confusable_with"],
        )
        for row in rows
    ]
    families = {item.family_id for item in listings}
    if len(families) != EXPECTED_FAMILIES:
        raise ValueError(f"expected {EXPECTED_FAMILIES} families, got {len(families)}")
    return listings


def family_split(listings: list[Listing], seed: int = 1702) -> dict[str, str]:
    """Reproduce the chapter 17 family-level 60/20/20 split.

    Confusable main/accessory pairs stay on the same side.  The implementation
    is intentionally identical to chapter 17 so the two chapters share one
    split; we copy the small amount of logic rather than importing that
    chapter's modules.
    """
    seen: dict[str, Listing] = {}
    order: list[str] = []
    for item in listings:
        if item.family_id not in seen:
            seen[item.family_id] = item
            order.append(item.family_id)

    mapping: dict[str, str] = {}
    for category_index, category in enumerate(CATEGORIES):
        mains = [
            seen[family_id]
            for family_id in order
            if seen[family_id].category == category and seen[family_id].is_accessory == 0
        ]
        pairs = [(item.family_id, item.confusable_with) for item in mains if item.confusable_with]
        standalone = [item.family_id for item in mains if not item.confusable_with]
        rng = random.Random(seed + category_index)
        rng.shuffle(pairs)
        rng.shuffle(standalone)
        for unit in pairs[:3]:
            for family_id in unit:
                mapping[family_id] = "train"
        for unit in pairs[3:4]:
            for family_id in unit:
                mapping[family_id] = "val"
        for unit in pairs[4:5]:
            for family_id in unit:
                mapping[family_id] = "test"
        for family_id in standalone[:9]:
            mapping[family_id] = "train"
        for family_id in standalone[9:12]:
            mapping[family_id] = "val"
        for family_id in standalone[12:15]:
            mapping[family_id] = "test"

    counts = {
        split: sum(1 for value in mapping.values() if value == split) for split in EXPECTED_SPLITS
    }
    if counts != EXPECTED_SPLITS:
        raise ValueError(f"unexpected family split: {counts}")
    return mapping


def split_indices(listings: list[Listing], mapping: dict[str, str], split: str) -> list[int]:
    return [index for index, item in enumerate(listings) if mapping[item.family_id] == split]


def make_ann_vectors(
    count: int = 50_000,
    dim: int = 128,
    clusters: int = 64,
    seed: int = 1801,
) -> tuple[np.ndarray, np.ndarray]:
    """Generate normalized vectors in Gaussian clusters.

    These vectors are not product embeddings.  The cluster count is a data
    property; the IVF ``nlist`` is an index parameter and is chosen separately.
    """
    rng = np.random.default_rng(seed)
    centers = rng.normal(size=(clusters, dim)).astype(np.float32)
    labels = rng.integers(0, clusters, size=count)
    noise = rng.normal(scale=0.35, size=(count, dim)).astype(np.float32)
    vectors = centers[labels] + noise
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    return vectors.astype(np.float32), labels.astype(np.int32)


def make_ann_queries(
    count: int = 200,
    dim: int = 128,
    clusters: int = 64,
    seed: int = 1802,
    center_seed: int = 1801,
) -> np.ndarray:
    """Draw queries from the same cluster centers as the vectors.

    ``seed`` controls query labels/noise; ``center_seed`` must match the vector
    generator so the queries are not drawn from a different distribution.
    """
    center_rng = np.random.default_rng(center_seed)
    centers = center_rng.normal(size=(clusters, dim)).astype(np.float32)
    rng = np.random.default_rng(seed)
    labels = rng.integers(0, clusters, size=count)
    noise = rng.normal(scale=0.35, size=(count, dim)).astype(np.float32)
    queries = centers[labels] + noise
    queries /= np.linalg.norm(queries, axis=1, keepdims=True)
    return queries.astype(np.float32)
