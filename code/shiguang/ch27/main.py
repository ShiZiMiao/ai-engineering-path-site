"""第 27 章参考实现 CLI。

命令：table / split / fit / overfit / figures / check。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from data import make_listings
from fit import design_matrix, fit_lstsq, minmax_apply, minmax_fit, mse, predict
from split import split_indices

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "exports"
DEGREES = (0, 1, 3, 9, 21)
Splits = tuple[np.ndarray, np.ndarray, np.ndarray]


def _book_assets() -> Path | None:
    if len(ROOT.parents) < 3:
        return None
    candidate = ROOT.parents[2] / "book" / "assets" / "images" / "ch27"
    return candidate if candidate.exists() else None


def _prepare(seed: int = 42) -> tuple[dict[str, np.ndarray], np.ndarray, np.ndarray, Splits]:
    table = make_listings(seed=seed)
    x = table["listed_price"].astype(float)
    y = table["sold_price"].astype(float)
    train_idx, val_idx, test_idx = split_indices(len(x), seed=seed)
    low, high = minmax_fit(x[train_idx])
    x_scaled = minmax_apply(x, low, high)
    return table, x_scaled, y, (train_idx, val_idx, test_idx)


def _losses(
    x: np.ndarray,
    y: np.ndarray,
    splits: Splits,
    degree: int,
) -> tuple[float, float, np.ndarray]:
    train_idx, val_idx, _ = splits
    features = design_matrix(x, degree)
    weights = fit_lstsq(features[train_idx], y[train_idx])
    train_loss = mse(y[train_idx], predict(features[train_idx], weights))
    val_loss = mse(y[val_idx], predict(features[val_idx], weights))
    return train_loss, val_loss, weights


def cmd_table(args: argparse.Namespace) -> None:
    table, _, _, _ = _prepare(seed=args.seed)
    count = len(table["listing_id"])
    print(f"n={count}")
    print(f"X shape=({count}, 1)  y shape=({count},)")
    print("listing_id  listed_price  sold_price")
    for index in range(5):
        print(
            f"{table['listing_id'][index]:<10} "
            f"{table['listed_price'][index]:>12} "
            f"{table['sold_price'][index]:>11}"
        )
    print("note=synthetic teaching sample; not platform transactions or scale")


def cmd_split(args: argparse.Namespace) -> None:
    _, _, _, splits = _prepare(seed=args.seed)
    train_idx, val_idx, test_idx = splits
    union = np.concatenate([train_idx, val_idx, test_idx])
    disjoint = len(np.unique(union)) == len(union)
    print(
        f"n={len(union)} train={len(train_idx)} val={len(val_idx)} "
        f"test={len(test_idx)} disjoint={disjoint} seed={args.seed}"
    )
    print("note=60/20/20 hold-out; the remainder goes to the training set")


def cmd_fit(args: argparse.Namespace) -> None:
    _, x, y, splits = _prepare(seed=args.seed)
    train_loss, val_loss, weights = _losses(x, y, splits, 1)
    print(f"degree=1 n_features={len(weights)}")
    print(f"train_loss(MSE)={train_loss:.2f} val_loss(MSE)={val_loss:.2f}")
    print("note=listed_price is scaled with train-only min-max before fitting")


def cmd_overfit(args: argparse.Namespace) -> None:
    _, x, y, splits = _prepare(seed=args.seed)
    print("degree  n_features  train_loss(MSE)  val_loss(MSE)")
    results: dict[int, tuple[float, float]] = {}
    for degree in DEGREES:
        train_loss, val_loss, weights = _losses(x, y, splits, degree)
        results[degree] = (train_loss, val_loss)
        print(f"{degree:>6}  {len(weights):>10}  {train_loss:>15.2f}  {val_loss:>13.2f}")
    best_degree = min(results, key=lambda degree: results[degree][1])
    train_idx, _, test_idx = splits
    features = design_matrix(x, best_degree)
    weights = fit_lstsq(features[train_idx], y[train_idx])
    test_loss = mse(y[test_idx], predict(features[test_idx], weights))
    print(f"chosen_degree={best_degree}")
    print(f"test_loss(MSE)={test_loss:.2f} (reported once)")
    print(f"note=choose on val; touch test only once; seed={args.seed}")


def cmd_figures(args: argparse.Namespace) -> None:
    from make_figures import write_book_figures

    EXPORTS.mkdir(exist_ok=True)
    for path in write_book_figures(EXPORTS, _book_assets(), seed=args.seed):
        print(path)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def cmd_check(args: argparse.Namespace) -> None:
    table, x, y, splits = _prepare(seed=args.seed)
    train_idx, val_idx, test_idx = splits
    _require(len(table["listing_id"]) == 120, "n should be 120")
    _require((len(train_idx), len(val_idx), len(test_idx)) == (72, 24, 24), "split sizes changed")
    union = np.concatenate([train_idx, val_idx, test_idx])
    _require(len(np.unique(union)) == 120, "split is not a partition")

    for degree in DEGREES:
        features = design_matrix(x[:5], degree)
        _require(features.shape == (5, degree + 1), "design matrix has the wrong shape")
        _require(np.allclose(features[:, 0], 1.0), "design matrix should start with a ones column")

    _require(mse(y[:5], y[:5]) == 0.0, "perfect prediction should have zero MSE")

    results = {degree: _losses(x, y, splits, degree)[:2] for degree in DEGREES}
    _require(results[0][0] > results[1][0], "degree 0 should underfit the training set")
    _require(results[0][1] > results[1][1], "degree 0 should underfit the validation set")
    _require(results[21][0] < results[1][0], "degree 21 should fit the training set better")
    _require(results[21][1] > results[1][1], "degree 21 should generalize worse")
    # 选中次数随 seed 变（例如 seed 4 可能选 9），这里不硬性要求某个次数。
    _require(np.intersect1d(train_idx, test_idx).size == 0, "train/test overlap")

    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = [
        ("table", cmd_table, "print the teaching table and X/y shapes"),
        ("split", cmd_split, "print the 60/20/20 split"),
        ("fit", cmd_fit, "fit degree 1 and report train/val loss"),
        ("overfit", cmd_overfit, "compare degrees 0/1/3/9/21"),
        ("figures", cmd_figures, "write the overfitting figure"),
        ("check", cmd_check, "check the key invariants"),
    ]
    for name, handler, help_text in commands:
        subparser = subparsers.add_parser(name, help=help_text)
        subparser.add_argument("--seed", type=int, default=42)
        subparser.set_defaults(func=handler)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
