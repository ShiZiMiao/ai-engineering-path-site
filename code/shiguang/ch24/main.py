"""第 24 章参考实现 CLI。

命令：summary / distributions / expectation / bayes / sampling / info / figures / check。
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from information import cross_entropy, entropy, kl_divergence
from load import load_dataset
from probability import (
    bayes,
    bernoulli_pmf,
    binomial_pmf,
    conditional_probability,
    expected_value,
    normal_pdf,
    variance,
)
from sampling import running_proportion, simulate_completion_counts, simulate_summary

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "exports"

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _book_assets() -> Path | None:
    if len(ROOT.parents) < 3:
        return None
    candidate = ROOT.parents[2] / "book" / "assets" / "images" / "ch24"
    return candidate if candidate.exists() else None


def _load() -> tuple[pd.DataFrame, dict[str, Any]]:
    return load_dataset()


def cmd_summary(_args: argparse.Namespace) -> None:
    _, report = _load()
    print(
        "raw_rows={raw_rows} clean_rows={clean_rows} orders={orders} "
        "products={products} amount_lines={amount_lines} gmv={gmv:.0f}".format(**report)
    )
    print(f"order_status={report['order_status']}")
    print(f"line_status={report['line_status']}")
    print(
        "rates={"
        f"'order_completed': {report['order_completed_rate']:.4f}, "
        f"'line_completed': {report['line_completed_rate']:.4f}"
        "}"
    )
    print(f"order_structure={report['order_structure']}")
    print(f"amount_line_share={report['amount_line_share']:.4f}")


def cmd_distributions(_args: argparse.Namespace) -> None:
    _, report = _load()
    n = report["order_structure"]["orders"]
    p = report["order_completed_rate"]
    p0 = bernoulli_pmf(0, p)
    p1 = bernoulli_pmf(1, p)
    print(f"bernoulli: p={p:.4f} P(0)={p0:.4f} P(1)={p1:.4f}")
    pmf_sum = sum(binomial_pmf(k, n, p) for k in range(n + 1))
    completed = report["order_structure"]["completed_orders"]
    p_observed = binomial_pmf(completed, n, p)
    print(f"binomial: n={n} p={p:.4f} P(k={completed})={p_observed:.4f}")
    print(f"binomial_pmf_sum={pmf_sum:.6f}")
    print(f"normal_pdf(0, 0, 1)={normal_pdf(0.0, 0.0, 1.0):.4f}")


def cmd_expectation(_args: argparse.Namespace) -> None:
    _, report = _load()
    n = report["order_structure"]["orders"]
    p = report["order_completed_rate"]
    die_values = np.arange(1, 7, dtype=float)
    die_weights = np.full(6, 1.0 / 6.0)
    die_mean = expected_value(die_values, die_weights)
    die_var = variance(die_values, die_weights)
    print(f"die: E={die_mean:.4f} Var={die_var:.4f}")
    bernoulli_var = variance([0.0, 1.0], [1.0 - p, p])
    print(f"bernoulli: E={p:.4f} Var={bernoulli_var:.4f}")
    binomial_mean = n * p
    binomial_var = n * p * (1.0 - p)
    print(f"binomial: E={binomial_mean:.4f} Var={binomial_var:.4f} std={np.sqrt(binomial_var):.4f}")
    amount = report["amount"]
    print(
        f"amount_n={int(amount['n'])} mean={amount['mean']:.2f} median={amount['median']:.1f} "
        f"std_sample={amount['std_sample']:.2f} std_pop={amount['std_pop']:.2f}"
    )
    print(f"amount_line_share={report['amount_line_share']:.4f}")


def cmd_bayes(_args: argparse.Namespace) -> None:
    _, report = _load()
    table = report["two_by_two"]
    print(
        "2x2: digital_completed={digital_completed} digital_not={digital_not} "
        "digital_total={digital_total}".format(**table)
    )
    print(
        "     non_digital_completed={non_digital_completed} non_digital_not={non_digital_not} "
        "non_digital_total={non_digital_total}".format(**table)
    )
    print(
        "     total_completed={total_completed} total_not={total_not} total={total}".format(**table)
    )
    p_completed_given_digital = conditional_probability(
        table["digital_completed"], table["digital_total"]
    )
    p_digital_given_completed = conditional_probability(
        table["digital_completed"], table["total_completed"]
    )
    print(
        f"P(completed|digital)={p_completed_given_digital:.4f} "
        f"P(digital|completed)={p_digital_given_completed:.4f}"
    )
    p_matched_non_digital = conditional_probability(
        table["matched_non_digital_completed"], table["matched_non_digital_total"]
    )
    print(f"matched_non_digital_completed_rate={p_matched_non_digital:.4f}")
    for prior in (0.01, 0.10):
        posterior = bayes(prior, 0.90, 0.05)
        flagged = int(round(10_000 * (0.90 * prior + 0.05 * (1.0 - prior))))
        true_positive = int(round(10_000 * 0.90 * prior))
        print(
            f"bayes prior={prior:.2f}: flagged={flagged} true_positive={true_positive} "
            f"precision={posterior:.4f}"
        )


def cmd_sampling(_args: argparse.Namespace) -> None:
    _, report = _load()
    n = report["order_structure"]["orders"]
    p = report["order_completed_rate"]
    rng = np.random.default_rng(42)
    counts = simulate_completion_counts(n_orders=n, p=p, trials=1000, rng=rng)
    summary = simulate_summary(counts)
    completed = report["order_structure"]["completed_orders"]
    print(
        f"simulation: n={n} p={p:.4f} trials={int(summary['trials'])} "
        f"mean={summary['mean']:.2f} std={summary['std']:.2f} "
        f"min={int(summary['min'])} max={int(summary['max'])}"
    )
    print(f"observed_completed={completed}")
    running = running_proportion(p, 5000, rng=rng)
    print(f"running_proportion_last={running[-1]:.4f}")


def cmd_info(_args: argparse.Namespace) -> None:
    probs = np.array([0.8, 0.2])
    model = np.array([0.5, 0.5])
    print(f"entropy={entropy(probs):.4f}")
    print(f"cross_entropy={cross_entropy(probs, model):.4f}")
    print(f"kl={kl_divergence(probs, model):.4f}")
    print(f"entropy_nats={entropy(probs, base=np.e):.4f}")


def cmd_figures(_args: argparse.Namespace) -> None:
    from make_figures import generate_all

    EXPORTS.mkdir(exist_ok=True)
    for path in generate_all(EXPORTS, _book_assets()):
        print(path)


def cmd_check(_args: argparse.Namespace) -> None:
    _, report = _load()
    if report["order_completed_rate"] != 32 / 44:
        raise AssertionError("order completion rate changed")
    if report["line_completed_rate"] != 44 / 56:
        raise AssertionError("line completion rate changed")
    if report["amount_lines"] != 39:
        raise AssertionError("amount lines changed")
    if report["gmv"] != 8060.0:
        raise AssertionError("gmv changed")
    if report["order_structure"]["double_line_completed"] != 12:
        raise AssertionError("double-line order count changed")
    if conditional_probability(16, 20) != 0.8:
        raise AssertionError("conditional probability changed")
    if not np.isclose(bayes(0.01, 0.90, 0.05), 90 / 585):
        raise AssertionError("bayes posterior changed")
    if not np.isclose(entropy([0.8, 0.2]), 0.721928):
        raise AssertionError("entropy changed")
    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = [
        ("summary", cmd_summary),
        ("distributions", cmd_distributions),
        ("expectation", cmd_expectation),
        ("bayes", cmd_bayes),
        ("sampling", cmd_sampling),
        ("info", cmd_info),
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
