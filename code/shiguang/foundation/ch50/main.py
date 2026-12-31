"""Command line entry point for the chapter 14 evaluation experiments."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import contamination
import evaldata
import judge
import metrics
import regression
import systems

BASE = Path(__file__).resolve().parent
DEFAULT_CONFIG = BASE / "configs" / "eval.json"
DATA = BASE / "data"
RESULTS = BASE / "results"

LOGGER = logging.getLogger("ch14")


def load_config(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def apply_smoke(config: dict[str, object]) -> dict[str, object]:
    """Small deterministic settings for CI and quick checks."""
    smoke = json.loads(json.dumps(config))
    smoke["data"]["count"] = 40
    smoke["contaminate"]["docs"] = 200
    smoke["contaminate"]["exact"] = 5
    smoke["contaminate"]["near"] = 2
    smoke["ci"]["n_subsample"] = [10, 20, 40]
    return smoke


def _load_items() -> list[evaldata.EvalItem]:
    path = DATA / "eval_items.csv"
    if not path.exists():
        LOGGER.error("missing %s; run `python main.py data` first", path)
        raise SystemExit(1)
    return evaldata.load_items(path)


def _load_outputs() -> list[dict[str, str]]:
    path = DATA / "outputs.csv"
    if not path.exists():
        LOGGER.error("missing %s; run `python main.py data` first", path)
        raise SystemExit(1)
    return evaldata.read_csv(path)


def _load_preferences() -> list[dict[str, str]]:
    path = DATA / "preferences.csv"
    if not path.exists():
        LOGGER.error("missing %s; run `python main.py data` first", path)
        raise SystemExit(1)
    return evaldata.read_csv(path)


def _load_double_labels() -> list[dict[str, str]]:
    path = DATA / "double_labels.csv"
    if not path.exists():
        LOGGER.error("missing %s; run `python main.py data` first", path)
        raise SystemExit(1)
    return evaldata.read_csv(path)


def _load_docs() -> list[dict[str, str]]:
    path = DATA / "train_pool.csv"
    if not path.exists():
        LOGGER.error("missing %s; run `python main.py data` first", path)
        raise SystemExit(1)
    return evaldata.read_csv(path)


def _as_dict(value: object, name: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"config section {name!r} must be an object")
    return value


def _as_list(value: object, name: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"config section {name!r} must be a list")
    return value


def _weights(config: dict[str, object]) -> dict[str, float]:
    weights = _as_dict(config["weights"], "weights")
    required = {"format", "fact", "length", "coverage"}
    if not required.issubset(weights):
        raise ValueError(f"weights must contain {sorted(required)}")
    return {name: float(weights[name]) for name in required}


def cmd_data(args: argparse.Namespace, config: dict[str, object]) -> int:
    settings = _as_dict(config["data"], "data")
    items = evaldata.build_items(count=int(settings["count"]), seed=int(settings["gen_seed"]))
    outputs = systems.build_outputs(items, seed=int(settings["output_seed"]))
    preferences, double_labels = evaldata.build_preferences(
        items, outputs, seed=int(settings["label_seed"])
    )
    contaminate = _as_dict(config["contaminate"], "contaminate")
    docs = evaldata.build_train_pool(
        items,
        total_docs=int(contaminate["docs"]),
        exact=int(contaminate["exact"]),
        near=int(contaminate["near"]),
        seed=int(contaminate["seed"]),
    )
    seeds = {
        "gen_seed": int(settings["gen_seed"]),
        "output_seed": int(settings["output_seed"]),
        "label_seed": int(settings["label_seed"]),
        "contam_seed": int(contaminate["seed"]),
    }
    summary = evaldata.summarize(items, outputs, preferences, double_labels, docs, seeds)
    evaldata.write_data(DATA, items, outputs, preferences, double_labels, docs, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def _eval_summary(
    items: list[evaldata.EvalItem],
    outputs: list[dict[str, str]],
    weights: dict[str, float],
) -> tuple[dict[str, dict[str, float]], list[dict[str, object]]]:
    by_item: dict[str, dict[str, str]] = {}
    for row in outputs:
        by_item.setdefault(row["eval_id"], {})[row["system"]] = row["output"]
    summary: dict[str, dict[str, float]] = {}
    table: list[dict[str, object]] = []
    for system in ("v1", "v2"):
        rows = [metrics.metric_row(item, by_item[item.eval_id][system], weights) for item in items]
        summary[system] = metrics.rates(rows)
        table.append({"system": system, "n": len(rows), **summary[system]})
    return summary, table


def _print_eval_table(table: list[dict[str, object]]) -> None:
    print("system  n    format  fact   length  coverage  overall  pass_all")
    for row in table:
        print(
            f"{row['system']:<7}{int(row['n']):<5}"
            f"{metrics.pct(float(row['format'])):>7} "
            f"{metrics.pct(float(row['fact'])):>6} "
            f"{metrics.pct(float(row['length'])):>7} "
            f"{metrics.pct(float(row['coverage'])):>9} "
            f"{float(row['overall']):>8.3f} "
            f"{metrics.pct(float(row['pass_all'])):>9}"
        )


def cmd_eval(args: argparse.Namespace, config: dict[str, object]) -> int:
    items = _load_items()
    outputs = _load_outputs()
    weights = _weights(config)
    summary, table = _eval_summary(items, outputs, weights)
    RESULTS.mkdir(parents=True, exist_ok=True)
    evaldata.write_csv(
        RESULTS / "eval.csv",
        [
            {
                "system": row["system"],
                "n": str(row["n"]),
                **{name: f"{float(row[name]):.4f}" for name in metrics.CHECK_NAMES},
                "overall": f"{float(row['overall']):.4f}",
                "pass_all": f"{float(row['pass_all']):.4f}",
            }
            for row in table
        ],
        ["system", "n", *metrics.CHECK_NAMES, "overall", "pass_all"],
    )
    _print_eval_table(table)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def cmd_judge(args: argparse.Namespace, config: dict[str, object]) -> int:
    items = _load_items()
    outputs = _load_outputs()
    preferences = _load_preferences()
    double_labels = _load_double_labels()
    settings = _as_dict(config["judge"], "judge")
    rows, summary = judge.run_judge(
        items,
        outputs,
        preferences,
        double_labels,
        position_bias=float(settings["position_bias"]),
    )
    RESULTS.mkdir(parents=True, exist_ok=True)
    evaldata.write_csv(
        RESULTS / "judge.csv",
        rows,
        [
            "eval_id",
            "judge_ab",
            "judge_ba",
            "human_choice",
            "flip",
            "len_v1",
            "len_v2",
            "format_v1",
            "format_v2",
        ],
    )
    print(judge.format_summary(summary))
    return 0


def cmd_contaminate(args: argparse.Namespace, config: dict[str, object]) -> int:
    items = _load_items()
    outputs = _load_outputs()
    docs = _load_docs()
    weights = _weights(config)
    injected_ids = {row["injected_eval_id"] for row in docs if row["injected_eval_id"]}
    detected = contamination.detect(items, docs)
    scored_ids = {eval_id for eval_id, row in detected.items() if row["flagged"]}
    all_rows, summary = contamination.score_compare(items, outputs, scored_ids, weights)
    RESULTS.mkdir(parents=True, exist_ok=True)
    evaldata.write_csv(
        RESULTS / "contamination.csv",
        [
            {
                "eval_id": item.eval_id,
                "leaked": "true" if item.eval_id in scored_ids else "false",
                "exact": "true" if detected[item.eval_id]["exact"] else "false",
                "near": "true" if detected[item.eval_id]["near"] else "false",
                "flagged": "true" if detected[item.eval_id]["flagged"] else "false",
                "pass_all": "true" if row["pass_all"] else "false",
                "overall": f"{float(row['overall']):.4f}",
            }
            for item, row in zip(items, all_rows, strict=True)
        ],
        ["eval_id", "leaked", "exact", "near", "flagged", "pass_all", "overall"],
    )
    print(contamination.format_summary(summary, detected, injected_ids))
    return 0


def cmd_ci(args: argparse.Namespace, config: dict[str, object]) -> int:
    items = _load_items()
    outputs = _load_outputs()
    weights = _weights(config)
    by_item: dict[str, dict[str, str]] = {}
    for row in outputs:
        by_item.setdefault(row["eval_id"], {})[row["system"]] = row["output"]
    v1_flags = [
        bool(metrics.metric_row(item, by_item[item.eval_id]["v1"], weights)["pass_all"])
        for item in items
    ]
    v2_flags = [
        bool(metrics.metric_row(item, by_item[item.eval_id]["v2"], weights)["pass_all"])
        for item in items
    ]
    b = sum(1 for first, second in zip(v1_flags, v2_flags, strict=True) if first and not second)
    c = sum(1 for first, second in zip(v1_flags, v2_flags, strict=True) if not first and second)
    diff, se, low, high = metrics.paired_diff_ci(b, c, len(items))
    settings = _as_dict(config["ci"], "ci")
    v1_rate = sum(v1_flags) / len(items)
    v2_rate = sum(v2_flags) / len(items)
    rows: list[dict[str, str]] = []
    for n in settings["n_subsample"]:
        size = int(n)
        if size > len(items):
            continue
        v1_low, v1_high = metrics.wilson_ci_p(v1_rate, size)
        v2_low, v2_high = metrics.wilson_ci_p(v2_rate, size)
        rows.append(
            {
                "n": str(size),
                "v1_rate": f"{v1_rate:.4f}",
                "v1_low": f"{v1_low:.4f}",
                "v1_high": f"{v1_high:.4f}",
                "v2_rate": f"{v2_rate:.4f}",
                "v2_low": f"{v2_low:.4f}",
                "v2_high": f"{v2_high:.4f}",
                "diff": f"{diff:.4f}",
                "diff_low": f"{low:.4f}",
                "diff_high": f"{high:.4f}",
            }
        )
    RESULTS.mkdir(parents=True, exist_ok=True)
    evaldata.write_csv(
        RESULTS / "ci.csv",
        rows,
        [
            "n",
            "v1_rate",
            "v1_low",
            "v1_high",
            "v2_rate",
            "v2_low",
            "v2_high",
            "diff",
            "diff_low",
            "diff_high",
        ],
    )
    print("n    v1 rate [95% CI]              v2 rate [95% CI]")
    for row in rows:
        print(
            f"{row['n']:<5}{float(row['v1_rate']):.3f} "
            f"[{float(row['v1_low']):.3f}, {float(row['v1_high']):.3f}]   "
            f"{float(row['v2_rate']):.3f} "
            f"[{float(row['v2_low']):.3f}, {float(row['v2_high']):.3f}]"
        )
    print(
        f"paired diff (v2-v1, n={len(items)}): {diff:+.3f}  "
        f"95% CI [{low:+.3f}, {high:+.3f}]  b={b} c={c}"
    )
    return 0


def cmd_regress(args: argparse.Namespace, config: dict[str, object]) -> int:
    items = _load_items()
    outputs = _load_outputs()
    weights = _weights(config)
    guardrails = _as_list(config["guardrails"], "guardrails")
    primary = _as_list(config["primary"], "primary")
    rows, summary = regression.compare(
        items,
        outputs,
        weights,
        guardrails=[str(name) for name in guardrails],
        primary=[str(name) for name in primary],
    )
    RESULTS.mkdir(parents=True, exist_ok=True)
    evaldata.write_csv(
        RESULTS / "regression.csv",
        [
            {
                "eval_id": row["eval_id"],
                **{
                    key: ("true" if value is True else "false" if value is False else str(value))
                    for key, value in row.items()
                    if key != "eval_id"
                },
            }
            for row in rows
        ],
        list(rows[0].keys()) if rows else ["eval_id"],
    )
    print(regression.format_report(summary))
    return 0


def cmd_all(args: argparse.Namespace, config: dict[str, object]) -> int:
    for handler in (cmd_data, cmd_eval, cmd_judge, cmd_contaminate, cmd_ci, cmd_regress):
        code = handler(args, config)
        if code:
            return code
    return 0


def cmd_report(args: argparse.Namespace, config: dict[str, object]) -> int:
    paths = [
        DATA / "summary.json",
        RESULTS / "eval.csv",
        RESULTS / "judge.csv",
        RESULTS / "contamination.csv",
        RESULTS / "ci.csv",
        RESULTS / "regression.csv",
    ]
    for path in paths:
        status = "present" if path.exists() else "missing"
        print(f"{path.relative_to(BASE)}: {status}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chapter 14 evaluation experiments")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="path to the evaluation config JSON",
    )
    common.add_argument(
        "--smoke",
        action="store_true",
        help="use small deterministic settings for CI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    commands = (
        ("data", cmd_data, "generate items, outputs, preferences and the training pool"),
        ("eval", cmd_eval, "compute the four checks and overall scores"),
        ("judge", cmd_judge, "run the stub judge and compare with human labels"),
        ("contaminate", cmd_contaminate, "inject and detect evaluation contamination"),
        ("ci", cmd_ci, "Wilson intervals and the paired difference"),
        ("regress", cmd_regress, "compare v1/v2 with the guardrail rule"),
        ("all", cmd_all, "run data, eval, judge, contaminate, ci and regress"),
        ("report", cmd_report, "report which artifacts exist"),
    )
    for name, handler, help_text in commands:
        subparsers.add_parser(name, parents=[common], help=help_text).set_defaults(handler=handler)
    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    config = load_config(args.config)
    if args.smoke:
        config = apply_smoke(config)
    return int(args.handler(args, config))


if __name__ == "__main__":
    sys.exit(main())
