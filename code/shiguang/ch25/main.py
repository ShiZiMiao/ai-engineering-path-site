"""第 25 章参考实现 CLI。

命令：summary / ci / test / effect / ab / coverage / bootstrap / permutation /
power / peeking / figures / check。
"""

from __future__ import annotations

import argparse
import logging
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from experiments import (
    ABConfig,
    decide,
    peeking_simulation,
    power_simulation,
    simulate_ab,
    summarize_ab,
)
from inference import (
    chi_square_crosscheck,
    coverage_simulation,
    exact_coverage,
    fisher_crosscheck,
    mean_ci_t,
    normal_ci,
    odds_ratio,
    proportion_se,
    relative_lift,
    risk_difference_ci,
    ttest_1samp_crosscheck,
    two_proportion_ztest,
    wilson_ci,
)
from load import load_dataset
from resampling import bootstrap_ci, permutation_test

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "exports"
THRESHOLD = 0.01

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)


def _book_assets() -> Path | None:
    if len(ROOT.parents) < 3:
        return None
    candidate = ROOT.parents[2] / "book" / "assets" / "images" / "ch25"
    return candidate if candidate.exists() else None


def _load() -> tuple[pd.DataFrame, dict[str, Any]]:
    return load_dataset()


def _amounts(lines: pd.DataFrame) -> np.ndarray:
    completed = lines["status"].eq("已完成") & lines["amount"].notna()
    return lines.loc[completed, "amount"].astype(float).to_numpy()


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
    print(f"two_by_two={report['two_by_two']}")


def cmd_ci(_args: argparse.Namespace) -> None:
    lines, report = _load()
    n = report["order_structure"]["orders"]
    observed = report["order_structure"]["completed_orders"]
    p_hat = observed / n
    se = proportion_se(observed, n)
    low_normal, high_normal = normal_ci(observed, n)
    low_wilson, high_wilson = wilson_ci(observed, n)
    print(
        f"proportion: n={n} x={observed} p_hat={p_hat:.4f} se={se:.4f} "
        f"normal_ci=[{low_normal:.4f}, {high_normal:.4f}] "
        f"wilson_ci=[{low_wilson:.4f}, {high_wilson:.4f}]"
    )
    amount = mean_ci_t(_amounts(lines))
    print(
        "amount: "
        f"n={int(amount['n'])} mean={amount['mean']:.2f} sd={amount['sd']:.2f} "
        f"se={amount['se']:.2f} df={int(amount['df'])} t={amount['critical']:.4f} "
        f"ci=[{amount['low']:.2f}, {amount['high']:.2f}]"
    )


def cmd_test(_args: argparse.Namespace) -> None:
    _, report = _load()
    table = report["two_by_two"]
    x_digital = table["digital_completed"]
    n_digital = table["digital_total"]
    x_non = table["non_digital_completed"]
    n_non = table["non_digital_total"]
    test = two_proportion_ztest(x_digital, n_digital, x_non, n_non)
    interval = risk_difference_ci(x_digital, n_digital, x_non, n_non)
    chi = chi_square_crosscheck(
        [
            [x_digital, n_digital - x_digital],
            [x_non, n_non - x_non],
        ]
    )
    fisher = fisher_crosscheck(
        [
            [x_digital, n_digital - x_digital],
            [x_non, n_non - x_non],
        ]
    )
    print(
        f"2x2: digital={x_digital}/{n_digital} non_digital={x_non}/{n_non} "
        f"p_digital={test['p_1']:.4f} p_non_digital={test['p_2']:.4f}"
    )
    print(
        f"diff={test['diff']:.4f} pooled={test['pooled']:.4f} "
        f"pooled_se={test['pooled_se']:.4f} z={test['z']:.4f} p_value={test['p_value']:.4f}"
    )
    print(
        f"risk_difference_ci=[{interval['low']:.4f}, {interval['high']:.4f}] "
        f"(unpooled se={interval['se']:.4f})"
    )
    print(
        f"crosscheck: chi2={chi['chi2']:.4f} chi2_p={chi['p_value']:.4f} "
        f"min_expected={chi['min_expected']:.2f} fisher_p={fisher:.4f}"
    )
    print(
        "warning=observations_not_independent: 56 lines from 44 orders; "
        "12 double-line orders share status. p/CI are calculation demos, not a valid conclusion."
    )


def cmd_effect(_args: argparse.Namespace) -> None:
    _, report = _load()
    table = report["two_by_two"]
    x_digital = table["digital_completed"]
    n_digital = table["digital_total"]
    x_non = table["non_digital_completed"]
    n_non = table["non_digital_total"]
    p_digital = x_digital / n_digital
    p_non = x_non / n_non
    interval = risk_difference_ci(x_digital, n_digital, x_non, n_non)
    print(
        f"absolute_diff={p_digital - p_non:.4f} relative_lift="
        f"{relative_lift(p_digital, p_non):.4f} "
        f"odds_ratio={odds_ratio(x_digital, n_digital - x_digital, x_non, n_non - x_non):.4f}"
    )
    print(f"risk_difference_ci=[{interval['low']:.4f}, {interval['high']:.4f}]")
    print("interpretation: 2.2pp absolute / 2.9% relative; interval is very wide")


def cmd_ab(_args: argparse.Namespace) -> None:
    config = ABConfig()
    data = simulate_ab(config)
    summary = summarize_ab(data)
    print(
        f"design: n_per_arm={config.n_per_arm} p_control={config.p_control:.3f} "
        f"p_treatment={config.p_treatment:.3f} seed={config.seed} threshold={THRESHOLD:.2f}"
    )
    print(
        f"observed: control={int(summary['x_control'])}/{int(summary['n_control'])}="
        f"{summary['p_control']:.4f} "
        f"treatment={int(summary['x_treatment'])}/{int(summary['n_treatment'])}="
        f"{summary['p_treatment']:.4f}"
    )
    print(
        f"diff={summary['diff']:.4f} relative_lift={summary['relative_lift']:.4f} "
        f"odds_ratio={summary['odds_ratio']:.4f} pooled_se={summary['pooled_se']:.4f} "
        f"z={summary['z']:.4f} p_value={summary['p_value']:.4f} "
        f"ci=[{summary['ci_low']:.4f}, {summary['ci_high']:.4f}]"
    )
    print(f"decision={decide(summary, threshold=THRESHOLD, guardrail_ok=None)}")
    print("guardrail=not_simulated: 最终上线需人工确认退款率未变差")
    print("note=constructed simulation; not platform data; not P1 launch")


def cmd_coverage(_args: argparse.Namespace) -> None:
    _, report = _load()
    p = report["order_completed_rate"]
    result = coverage_simulation(p, n=44, trials=1000, rng=np.random.default_rng(42))
    normal_exact = exact_coverage(p, n=44, method="normal")
    wilson_exact = exact_coverage(p, n=44, method="wilson")
    print(
        f"coverage: assumed_p={result['p']:.4f} n={result['n']} trials={result['trials']} "
        f"cover_count={result['cover_count']} coverage={result['coverage']:.4f} "
        f"confidence={result['confidence']:.2f}"
    )
    print(
        f"exact_coverage: normal={normal_exact:.4f} wilson={wilson_exact:.4f} "
        "(nominal confidence is not the same as actual coverage)"
    )
    print("note=assumed p is the teaching truth; real projects do not know it")


def cmd_bootstrap(_args: argparse.Namespace) -> None:
    lines, _ = _load()
    values = _amounts(lines)
    result = bootstrap_ci(values, np.mean, n_resamples=10_000, seed=42)
    t_result = mean_ci_t(values)
    print(
        f"bootstrap_mean: n={int(result['n'])} observed={result['observed']:.2f} "
        f"resamples={int(result['n_resamples'])} "
        f"ci=[{result['low']:.2f}, {result['high']:.2f}]"
    )
    print(f"t_ci: mean={t_result['mean']:.2f} ci=[{t_result['low']:.2f}, {t_result['high']:.2f}]")
    print(f"ttest_crosscheck={ttest_1samp_crosscheck(values, 200.0)}")


def cmd_permutation(_args: argparse.Namespace) -> None:
    data = simulate_ab(ABConfig())
    control = data.loc[data["group"].eq("control"), "converted"].to_numpy()
    treatment = data.loc[data["group"].eq("treatment"), "converted"].to_numpy()
    result = permutation_test(treatment, control, n_resamples=2000, seed=42)
    summary = summarize_ab(data)
    print(
        f"permutation: observed_diff={result['observed_diff']:.4f} "
        f"resamples={int(result['n_resamples'])} p_value={result['p_value']:.4f}"
    )
    print(f"z_test: p_value={summary['p_value']:.4f}")
    print("note=permutation assumes exchangeability under H0; check the design first")


def cmd_power(_args: argparse.Namespace) -> None:
    small = power_simulation(n_per_arm=4000, p_control=0.10, p_treatment=0.125, trials=200)
    tiny = power_simulation(n_per_arm=15_000, p_control=0.10, p_treatment=0.11, trials=200)
    print(
        f"power_2.5pp: n_per_arm={int(small['n_per_arm'])} "
        f"power={small['power']:.3f} trials={int(small['trials'])}"
    )
    print(
        f"power_1pp: n_per_arm={int(tiny['n_per_arm'])} "
        f"power={tiny['power']:.3f} trials={int(tiny['trials'])}"
    )
    print("note=power depends on the true effect, not on the business threshold")


def cmd_peeking(_args: argparse.Namespace) -> None:
    result = peeking_simulation()
    print(
        f"peeking: trials={int(result['trials'])} looks={int(result['looks'])} "
        f"false_positive={int(result['false_positive'])} "
        f"rate={result['false_positive_rate']:.4f}"
    )
    print("note=repeated looks inflate the false positive rate above alpha")


def cmd_figures(_args: argparse.Namespace) -> None:
    from make_figures import generate_all

    EXPORTS.mkdir(exist_ok=True)
    for path in generate_all(EXPORTS, _book_assets()):
        print(path)


def cmd_check(_args: argparse.Namespace) -> None:
    lines, report = _load()
    structure = report["order_structure"]
    if structure["completed_orders"] / structure["orders"] != 32 / 44:
        raise AssertionError("order completion rate changed")
    if structure["completed_lines"] / structure["lines"] != 44 / 56:
        raise AssertionError("line completion rate changed")
    if report["amount_lines"] != 39 or report["gmv"] != 8060.0:
        raise AssertionError("amount summary changed")

    se = proportion_se(32, 44)
    if not math.isclose(se, 0.06714, abs_tol=1e-4):
        raise AssertionError(f"proportion_se changed: {se}")
    low, high = normal_ci(32, 44)
    if not (math.isclose(low, 0.5957, abs_tol=1e-3) and math.isclose(high, 0.8589, abs_tol=1e-3)):
        raise AssertionError(f"normal_ci changed: {low}, {high}")
    low, high = wilson_ci(32, 44)
    if not (math.isclose(low, 0.5815, abs_tol=1e-3) and math.isclose(high, 0.8365, abs_tol=1e-3)):
        raise AssertionError(f"wilson_ci changed: {low}, {high}")

    test = two_proportion_ztest(16, 20, 28, 36)
    if not math.isclose(test["p_value"], 0.8460, abs_tol=1e-3):
        raise AssertionError(f"two-proportion p changed: {test['p_value']}")
    interval = risk_difference_ci(16, 20, 28, 36)
    if not (
        math.isclose(interval["low"], -0.1995, abs_tol=1e-3)
        and math.isclose(interval["high"], 0.2440, abs_tol=1e-3)
    ):
        raise AssertionError(f"risk difference CI changed: {interval}")
    if not math.isclose(odds_ratio(16, 4, 28, 8), 8 / 7, abs_tol=1e-6):
        raise AssertionError("odds ratio changed")

    amount = mean_ci_t(_amounts(lines))
    if not (130.0 < amount["low"] < 132.0 and 281.0 < amount["high"] < 284.0):
        raise AssertionError(f"mean CI changed: {amount['low']}, {amount['high']}")

    data = simulate_ab(ABConfig())
    if len(data) != 8000:
        raise AssertionError("A/B row count changed")
    if data["listing_id"].duplicated().any():
        raise AssertionError("listing_id must be unique")
    if data["group"].value_counts().to_dict() != {"control": 4000, "treatment": 4000}:
        raise AssertionError("A/B groups must be 4000/4000")
    if data.isna().any().any():
        raise AssertionError("A/B data must not have missing values")

    coverage = coverage_simulation(32 / 44, 44, trials=200, rng=np.random.default_rng(42))
    if not 0.85 <= coverage["coverage"] <= 0.99:
        raise AssertionError(f"coverage out of range: {coverage['coverage']}")
    if not math.isclose(exact_coverage(32 / 44, 44, method="normal"), 0.9248, abs_tol=1e-3):
        raise AssertionError("exact normal coverage changed")
    if not math.isclose(exact_coverage(32 / 44, 44, method="wilson"), 0.9395, abs_tol=1e-3):
        raise AssertionError("exact Wilson coverage changed")

    bootstrap = bootstrap_ci(_amounts(lines), np.mean, n_resamples=500, seed=42)
    if not bootstrap["low"] < bootstrap["high"]:
        raise AssertionError(f"bootstrap interval is invalid: {bootstrap}")

    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = [
        ("summary", cmd_summary),
        ("ci", cmd_ci),
        ("test", cmd_test),
        ("effect", cmd_effect),
        ("ab", cmd_ab),
        ("coverage", cmd_coverage),
        ("bootstrap", cmd_bootstrap),
        ("permutation", cmd_permutation),
        ("power", cmd_power),
        ("peeking", cmd_peeking),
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
