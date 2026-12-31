"""Command line entry point for the chapter 16 test-time experiments."""

from __future__ import annotations

import argparse
import csv
import json
import logging
from collections import defaultdict
from pathlib import Path

import budget
import tasks as taskmod
import voting
from reasoner import Reasoner
from verifier import NoisyVerifier, RuleVerifier, StepVerifier, best_of_n

BASE = Path(__file__).resolve().parent
CONFIG = BASE / "configs" / "reason.json"
COST = BASE / "configs" / "cost.example.json"
RESULTS = BASE / "results"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_rows(path: Path, rows: list[dict[str, object]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def parse_n(text: str) -> list[int]:
    values = [int(part) for part in text.replace(" ", "").split(",") if part]
    if not values or any(value <= 0 for value in values):
        raise argparse.ArgumentTypeError("需要一个逗号分隔的正整数列表，例如 1,2,4,8")
    return values


def make_reasoner(config: dict) -> Reasoner:
    return Reasoner(
        direct=config["direct"],
        step_prob=config["step_prob"],
        diversity=config["diversity"],
        seed=config["sample_seed"],
    )


def select_tasks(difficulty: str = "all") -> list[taskmod.Task]:
    items = taskmod.make_tasks(seed=1601)
    if difficulty == "all":
        return items
    return [task for task in items if task.difficulty == difficulty]


def cmd_data() -> None:
    items = taskmod.make_tasks(seed=1601)
    taskmod.write_tasks(items, BASE / "data" / "tasks.csv")
    taskmod.write_summary(items, BASE / "data" / "summary.json", seed=1601)
    print(f"tasks: {len(items)}")
    for difficulty in taskmod.DIFFICULTIES:
        print(f"  {difficulty}: {sum(1 for task in items if task.difficulty == difficulty)}")


def cmd_cot(outdir: Path = RESULTS) -> None:
    config = load_json(CONFIG)
    reasoner = make_reasoner(config)
    stats: dict[str, dict[str, float]] = defaultdict(
        lambda: {"n": 0, "direct": 0.0, "cot": 0.0, "direct_tokens": 0.0, "cot_tokens": 0.0}
    )
    rows: list[dict[str, object]] = []
    for task in taskmod.make_tasks(seed=1601):
        direct = reasoner.sample_direct(task)
        cot = reasoner.sample_cot(task)
        item = stats[task.difficulty]
        item["n"] += 1
        item["direct"] += int(direct.answer == task.answer_yuan)
        item["cot"] += int(cot.answer == task.answer_yuan)
        item["direct_tokens"] += direct.tokens
        item["cot_tokens"] += cot.tokens
    print("difficulty,n,direct,cot,direct_tokens,cot_tokens")
    for difficulty in taskmod.DIFFICULTIES:
        item = stats[difficulty]
        n = int(item["n"])
        row = {
            "difficulty": difficulty,
            "n": n,
            "direct": item["direct"] / n,
            "cot": item["cot"] / n,
            "direct_tokens": item["direct_tokens"] / n,
            "cot_tokens": item["cot_tokens"] / n,
        }
        rows.append(row)
        print(
            f"{difficulty},{n},{row['direct']:.3f},{row['cot']:.3f},"
            f"{row['direct_tokens']:.1f},{row['cot_tokens']:.1f}"
        )
    write_rows(
        outdir / "cot.csv",
        rows,
        ["difficulty", "n", "direct", "cot", "direct_tokens", "cot_tokens"],
    )


def _sc_row(
    difficulty: str, n: int, pass_count: int, maj_count: int, total: int
) -> dict[str, object]:
    return {
        "difficulty": difficulty,
        "n": n,
        "pass": pass_count / total,
        "maj": maj_count / total,
        "total": total,
    }


def cmd_sc(n_values: list[int], difficulty: str = "all", outdir: Path = RESULTS) -> None:
    config = load_json(CONFIG)
    reasoner = make_reasoner(config)
    items = select_tasks(difficulty)
    rows: list[dict[str, object]] = []
    print("difficulty,n,pass,maj,total")
    for n in n_values:
        pass_count = 0
        maj_count = 0
        for task in items:
            chains = reasoner.sample_many(task, n, mode="cot")
            pass_count += int(voting.pass_at_k(chains, task))
            maj_count += int(voting.maj_at_k(chains, task))
        row = _sc_row(difficulty, n, pass_count, maj_count, len(items))
        rows.append(row)
        print(f"{difficulty},{n},{row['pass']:.3f},{row['maj']:.3f},{row['total']}")
    write_rows(
        outdir / "sc.csv",
        rows,
        ["difficulty", "n", "pass", "maj", "total"],
    )


def cmd_verify(n: int, difficulty: str = "all", outdir: Path = RESULTS) -> None:
    config = load_json(CONFIG)
    reasoner = make_reasoner(config)
    items = select_tasks(difficulty)
    counts = {"pass": 0, "maj": 0, "rule": 0, "noisy": 0}
    step_bad = 0
    for index, task in enumerate(items):
        chains = reasoner.sample_many(task, n, mode="cot")
        counts["pass"] += int(voting.pass_at_k(chains, task))
        counts["maj"] += int(voting.maj_at_k(chains, task))
        rule_verifier = RuleVerifier(task)
        picked = best_of_n(chains, rule_verifier)
        picked_answer = voting.normalize_answer(picked.answer)
        counts["rule"] += int(picked_answer == task.answer_yuan)
        # Each task gets its own derived seed; reusing one stream would make
        # the "noise" correlated across tasks.
        noisy = NoisyVerifier(
            rule_verifier,
            sensitivity=config["noisy"]["sensitivity"],
            false_positive=config["noisy"]["false_positive"],
            seed=config["verifier_seed"] + index,
        )
        picked_noisy = best_of_n(chains, noisy)
        noisy_answer = voting.normalize_answer(picked_noisy.answer)
        counts["noisy"] += int(noisy_answer == task.answer_yuan)
        step = StepVerifier(task)
        step_bad += int(any(step.first_bad_step(chain) is not None for chain in chains))
    total = len(items)
    print("difficulty,strategy,value,total")
    for name in ("pass", "maj", "rule", "noisy"):
        print(f"{difficulty},{name},{counts[name] / total:.3f},{total}")
    print(f"{difficulty},step_bad_tasks_count,{step_bad},{total}")
    rows = [
        {
            "difficulty": difficulty,
            "strategy": name,
            "value": counts[name] / total,
            "total": total,
        }
        for name in ("pass", "maj", "rule", "noisy")
    ]
    rows.append(
        {
            "difficulty": difficulty,
            "strategy": "step_bad_tasks_rate",
            "value": step_bad / total,
            "total": total,
        }
    )
    write_rows(
        outdir / "verify.csv",
        rows,
        ["difficulty", "strategy", "value", "total"],
    )


def cmd_budget(outdir: Path = RESULTS) -> None:
    config = load_json(COST)
    items = taskmod.make_tasks(seed=1601)
    hard = next(task for task in items if task.difficulty == "hard")
    print("strategy,tokens_per_task_n8")
    for strategy in ("direct", "cot", "sc", "best_of_rule", "best_of_model", "long_cot"):
        print(f"{strategy},{budget.strategy_tokens(strategy, hard, n=8)}")
    workload = budget.Workload()
    for n in (1, 8):
        summary = budget.summarize(
            workload,
            n,
            config["price_in_per_1m"],
            config["price_out_per_1m"],
        )
        print(
            f"n={n}: one_eval_run={summary['one_eval_run']:.2f} yuan, "
            f"daily_total={summary['daily_total']:.2f} yuan"
        )
    rows = []
    for strategy in ("direct", "cot", "sc", "best_of_rule", "best_of_model", "long_cot"):
        rows.append(
            {
                "strategy": strategy,
                "tokens_per_task_n8": budget.strategy_tokens(strategy, hard, n=8),
            }
        )
    write_rows(outdir / "budget.csv", rows, ["strategy", "tokens_per_task_n8"])


def cmd_sweep(smoke: bool = False, difficulty: str = "all", outdir: Path = RESULTS) -> None:
    config = load_json(CONFIG)
    reasoner = make_reasoner(config)
    items = select_tasks(difficulty)
    n_values = [1, 4] if smoke else list(config["n_values"])
    direct_ok = 0
    cot_ok = 0
    cot_token_sum = 0
    for task in items:
        direct = reasoner.sample_direct(task)
        cot = reasoner.sample_cot(task)
        direct_ok += int(direct.answer == task.answer_yuan)
        cot_ok += int(cot.answer == task.answer_yuan)
        cot_token_sum += cot.tokens
    total = len(items)
    direct_rate = direct_ok / total
    cot_rate = cot_ok / total
    avg_cot_tokens = cot_token_sum / total
    rows: list[dict[str, object]] = []
    print("difficulty,n,direct,cot,sc,pass,tokens_cot,tokens_sc")
    for n in n_values:
        pass_count = 0
        maj_count = 0
        for task in items:
            chains = reasoner.sample_many(task, n, mode="cot")
            pass_count += int(voting.pass_at_k(chains, task))
            maj_count += int(voting.maj_at_k(chains, task))
        row = {
            "difficulty": difficulty,
            "n": n,
            "direct": direct_rate,
            "cot": cot_rate,
            "sc": maj_count / total,
            "pass": pass_count / total,
            "tokens_cot": avg_cot_tokens,
            "tokens_sc": avg_cot_tokens * n,
        }
        rows.append(row)
        print(
            f"{difficulty},{n},{direct_rate:.3f},{cot_rate:.3f},"
            f"{row['sc']:.3f},{row['pass']:.3f},"
            f"{avg_cot_tokens:.1f},{avg_cot_tokens * n:.1f}"
        )
    write_rows(
        outdir / "sweep.csv",
        rows,
        ["difficulty", "n", "direct", "cot", "sc", "pass", "tokens_cot", "tokens_sc"],
    )


def cmd_all(smoke: bool = False) -> None:
    outdir = RESULTS / "smoke" if smoke else RESULTS
    cmd_data()
    cmd_cot(outdir)
    cmd_sc([1, 4] if smoke else [1, 2, 4, 8, 16], outdir=outdir)
    cmd_verify(
        4 if smoke else 8,
        difficulty="all" if smoke else "hard",
        outdir=outdir,
    )
    cmd_budget(outdir)
    cmd_sweep(smoke=smoke, outdir=outdir)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("data")
    sub.add_parser("cot")
    sc = sub.add_parser("sc")
    sc.add_argument("--n", type=parse_n, default=[1, 2, 4, 8, 16])
    sc.add_argument(
        "--difficulty",
        choices=("all", "easy", "medium", "hard"),
        default="all",
    )
    verify = sub.add_parser("verify")
    verify.add_argument("--n", type=int, default=8)
    verify.add_argument(
        "--difficulty",
        choices=("all", "easy", "medium", "hard"),
        default="all",
    )
    sub.add_parser("budget")
    sweep = sub.add_parser("sweep")
    sweep.add_argument("--smoke", action="store_true")
    sweep.add_argument(
        "--difficulty",
        choices=("all", "easy", "medium", "hard"),
        default="all",
    )
    all_parser = sub.add_parser("all")
    all_parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    if args.command == "data":
        cmd_data()
    elif args.command == "cot":
        cmd_cot()
    elif args.command == "sc":
        cmd_sc(args.n, args.difficulty)
    elif args.command == "verify":
        cmd_verify(args.n, args.difficulty)
    elif args.command == "budget":
        cmd_budget()
    elif args.command == "sweep":
        cmd_sweep(smoke=args.smoke, difficulty=args.difficulty)
    elif args.command == "all":
        cmd_all(smoke=args.smoke)
    else:
        parser.error(f"unknown command: {args.command}")


if __name__ == "__main__":
    main()
