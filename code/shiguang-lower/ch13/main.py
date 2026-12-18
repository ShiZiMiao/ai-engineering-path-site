"""Command line entry point for the chapter 13 toy experiments."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import bandit
import dpo
import hacking
import reward_model
from preferences import generate_pairs, load_items, load_pairs, summarize, write_data

BASE = Path(__file__).resolve().parent
DEFAULT_CONFIG = BASE / "configs" / "toy.json"

LOGGER = logging.getLogger("ch13")


def load_config(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def apply_smoke(config: dict[str, object]) -> dict[str, object]:
    """Small deterministic settings for CI and quick checks."""
    smoke = json.loads(json.dumps(config))
    smoke["preferences"]["prompts"] = 30
    smoke["bandit"]["steps"] = 40
    smoke["bandit"]["repeats"] = 3
    smoke["reward"]["epochs"] = 150
    smoke["dpo"]["steps"] = 50
    smoke["hacking"]["n_list"] = [1, 2, 4]
    return smoke


def cmd_bandit(args: argparse.Namespace, config: dict[str, object]) -> int:
    settings = config["bandit"]
    assert isinstance(settings, dict)
    results = bandit.run_all(
        steps=int(settings["steps"]),
        epsilon=float(settings["epsilon"]),
        repeats=int(settings["repeats"]),
        seed=int(config["train_seed"]),
    )
    bandit.write_results(results, BASE / "results")
    print(bandit.format_table(results))
    return 0


def cmd_preferences(args: argparse.Namespace, config: dict[str, object]) -> int:
    settings = config["preferences"]
    assert isinstance(settings, dict)
    items, pairs = generate_pairs(
        count=int(settings["prompts"]),
        gen_seed=int(config["gen_seed"]),
        split_seed=int(config["split_seed"]),
        label_noise=float(settings["label_noise"]),
    )
    summary = summarize(
        items,
        pairs,
        gen_seed=int(config["gen_seed"]),
        split_seed=int(config["split_seed"]),
        train_seed=int(config["train_seed"]),
        label_noise=float(settings["label_noise"]),
    )
    write_data(BASE / "data", items, pairs, summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def _load_pairs_or_fail() -> list[dict[str, object]]:
    path = BASE / "data" / "pairs.jsonl"
    if not path.exists():
        LOGGER.error("missing %s; run `python main.py preferences` first", path)
        raise SystemExit(1)
    return load_pairs(path)


def cmd_reward(args: argparse.Namespace, config: dict[str, object]) -> int:
    pairs = _load_pairs_or_fail()
    settings = config["reward"]
    assert isinstance(settings, dict)
    weights, metrics = reward_model.train_reward(
        pairs,
        epochs=int(settings["epochs"]),
        learning_rate=float(settings["learning_rate"]),
        l2=float(settings["l2"]),
    )
    reward_model.save_model(
        BASE / "runs" / "reward" / "model.json",
        weights,
        metrics,
        settings,
    )
    print(reward_model.format_metrics(metrics))
    print()
    print(reward_model.format_weights(weights))
    return 0


def cmd_dpo(args: argparse.Namespace, config: dict[str, object]) -> int:
    settings = config["dpo"]
    assert isinstance(settings, dict)
    betas = tuple(float(value) for value in settings["betas"])
    results = dpo.run_sweep(
        betas=betas,
        steps=int(settings["steps"]),
        learning_rate=float(settings["learning_rate"]),
    )
    dpo.write_metrics(BASE / "runs" / "dpo" / "metrics.json", results)
    print(dpo.format_table(results))
    return 0


def cmd_hack(args: argparse.Namespace, config: dict[str, object]) -> int:
    pairs = _load_pairs_or_fail()
    items_path = BASE / "data" / "items.jsonl"
    if not items_path.exists():
        LOGGER.error("missing %s; run `python main.py preferences` first", items_path)
        return 1
    model_path = BASE / "runs" / "reward" / "model.json"
    if not model_path.exists():
        LOGGER.error("missing %s; run `python main.py reward` first", model_path)
        return 1
    weights, _ = reward_model.load_model(model_path)
    items = load_items(items_path)
    settings = config["hacking"]
    assert isinstance(settings, dict)
    rows = hacking.run_hacking(
        pairs,
        items,
        weights,
        n_list=tuple(int(value) for value in settings["n_list"]),
        stuffed_ratio=float(settings["stuffed_ratio"]),
        seed=int(config["train_seed"]),
    )
    hacking.write_results(BASE / "results" / "hacking.csv", rows)
    print(hacking.format_table(rows))
    return 0


def cmd_report(args: argparse.Namespace, config: dict[str, object]) -> int:
    paths = [
        BASE / "data" / "summary.json",
        BASE / "runs" / "reward" / "model.json",
        BASE / "runs" / "dpo" / "metrics.json",
        BASE / "results" / "hacking.csv",
        BASE / "results" / "bandit.csv",
    ]
    for path in paths:
        status = "present" if path.exists() else "missing"
        print(f"{path.relative_to(BASE)}: {status}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chapter 13 toy experiments")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="path to the toy config JSON",
    )
    common.add_argument(
        "--smoke",
        action="store_true",
        help="use small deterministic settings for CI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name, handler, help_text in (
        ("bandit", cmd_bandit, "run the epsilon-greedy bandit demo"),
        ("preferences", cmd_preferences, "generate the synthetic preference data"),
        ("reward", cmd_reward, "train the Bradley-Terry reward model"),
        ("dpo", cmd_dpo, "run the toy DPO sweep"),
        ("hack", cmd_hack, "run the best-of-N reward hacking demo"),
        ("report", cmd_report, "report which artifacts exist"),
    ):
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
