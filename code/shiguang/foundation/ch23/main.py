"""第 23 章参考实现 CLI：features / vectors / similarity / svd / figures / check。"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np

from features import (
    FEATURE_NAMES,
    build_feature_matrix,
    build_raw_feature_matrix,
    load_products,
)
from similarity import top_k_similar
from svd_demo import (
    energy_share,
    project_2d,
    rank_k_reconstruction,
    relative_reconstruction_error,
    svd_components,
)
from vectors import cosine_matrix, cosine_similarity, dot, l2_norm, normalize_rows

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "exports"


def _book_assets() -> Path | None:
    if len(ROOT.parents) < 3:
        return None
    candidate = ROOT.parents[3] / "book" / "assets" / "images" / "ch23"
    return candidate if candidate.exists() else None


logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _load() -> tuple[list[dict[str, str]], np.ndarray, list[str], list[bool]]:
    rows = load_products()
    features, item_ids, imputed = build_feature_matrix(rows)
    return rows, features, item_ids, imputed


def cmd_features(_args: argparse.Namespace) -> None:
    _, features, item_ids, imputed = _load()
    print(f"shape = {features.shape}")
    print(f"features = {FEATURE_NAMES}")
    print(f"imputed = {[item for item, flag in zip(item_ids, imputed) if flag]}")
    print("X =")
    print(np.array2string(features, precision=3, suppress_small=True))


def cmd_vectors(_args: argparse.Namespace) -> None:
    left = np.array([3.0, 4.0])
    right = np.array([4.0, 3.0])
    print(f"||left||_2 = {l2_norm(left):.4f}")
    print(f"left . right = {dot(left, right):.4f}")
    print(f"cos(left, right) = {cosine_similarity(left, right):.4f}")
    print(f"normalized left = {normalize_rows(left[None, :])[0]}")


def cmd_similarity(_args: argparse.Namespace) -> None:
    rows, features, item_ids, _ = _load()
    raw = build_raw_feature_matrix(rows)
    query = item_ids.index("SP003")

    print("raw top3 for SP003:")
    for item_id, score in top_k_similar(raw, item_ids, query, k=3):
        print(f"  {item_id} {score:.6f}")

    print("scaled top3 for SP003:")
    for item_id, score in top_k_similar(features, item_ids, query, k=3):
        print(f"  {item_id} {score:.6f}")

    matrix = cosine_matrix(features)
    print(
        "similarity matrix: "
        f"shape={matrix.shape}, "
        f"diagonal={np.round(np.diag(matrix), 4)}, "
        f"symmetric={np.allclose(matrix, matrix.T)}"
    )


def cmd_svd(_args: argparse.Namespace) -> None:
    _, features, _, _ = _load()
    u, s, vt = svd_components(features)
    print(f"singular_values = {np.round(s, 4)}")
    share = energy_share(s)
    print(f"energy_share = {np.round(share, 4)}")
    print(f"cumulative_energy = {np.round(np.cumsum(share), 4)}")
    for k in range(1, len(s) + 1):
        approximation = rank_k_reconstruction(u, s, vt, k)
        error = relative_reconstruction_error(features, approximation)
        print(f"k={k} relative_error={error:.4f}")
    print("projection =")
    print(np.round(project_2d(features, vt), 4))


def cmd_figures(_args: argparse.Namespace) -> None:
    from make_figures import generate_all

    EXPORTS.mkdir(exist_ok=True)
    for path in generate_all(EXPORTS, _book_assets()):
        print(path)


def cmd_check(_args: argparse.Namespace) -> None:
    _, features, _, imputed = _load()
    if features.shape != (8, 6):
        raise AssertionError(f"unexpected shape: {features.shape}")
    matrix = cosine_matrix(features)
    if not np.allclose(np.diag(matrix), 1.0):
        raise AssertionError("diagonal is not 1")
    if not np.allclose(matrix, matrix.T):
        raise AssertionError("similarity matrix is not symmetric")
    if sum(imputed) != 1:
        raise AssertionError("expected exactly one imputed price")
    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = [
        ("features", cmd_features),
        ("vectors", cmd_vectors),
        ("similarity", cmd_similarity),
        ("svd", cmd_svd),
        ("figures", cmd_figures),
        ("check", cmd_check),
    ]
    for name, function in commands:
        subparser = subparsers.add_parser(name)
        subparser.set_defaults(function=function)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.function(args)


if __name__ == "__main__":
    main()
