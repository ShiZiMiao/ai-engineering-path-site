"""A four-armed bandit used to show exploration/exploitation and reward design."""

from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Arm:
    name: str
    p_click: float
    p_deal: float
    p_satisfied: float


ARMS: tuple[Arm, ...] = (
    Arm("A-标题党", p_click=0.22, p_deal=0.05, p_satisfied=0.04),
    Arm("B-稳成交", p_click=0.14, p_deal=0.20, p_satisfied=0.17),
    Arm("C-高成交高退货", p_click=0.18, p_deal=0.16, p_satisfied=0.08),
    Arm("D-平庸", p_click=0.10, p_deal=0.10, p_satisfied=0.09),
)

REWARDS = ("click", "deal", "satisfied")


def reward_probability(arm: Arm, reward: str) -> float:
    if reward == "click":
        return arm.p_click
    if reward == "deal":
        return arm.p_deal
    if reward == "satisfied":
        return arm.p_satisfied
    raise ValueError(f"unknown reward: {reward}")


def update_value(value: float, reward: float, count: int) -> float:
    """Incremental mean update."""
    return value + (reward - value) / count


def choose_arm(values: list[float], epsilon: float, rng: random.Random) -> int:
    if rng.random() < epsilon:
        return rng.randrange(len(values))
    best = max(values)
    candidates = [index for index, value in enumerate(values) if value == best]
    return rng.choice(candidates)


def best_expected_arm(reward: str) -> int:
    return max(range(len(ARMS)), key=lambda index: reward_probability(ARMS[index], reward))


def run_once(reward: str, steps: int, epsilon: float, seed: int) -> dict[str, object]:
    rng = random.Random(seed)
    values = [0.0 for _ in ARMS]
    counts = [0 for _ in ARMS]
    pulls = [0 for _ in ARMS]
    total_reward = 0.0
    for _ in range(steps):
        arm = choose_arm(values, epsilon, rng)
        pulls[arm] += 1
        counts[arm] += 1
        got = 1.0 if rng.random() < reward_probability(ARMS[arm], reward) else 0.0
        values[arm] = update_value(values[arm], got, counts[arm])
        total_reward += got
    best_p = max(reward_probability(arm, reward) for arm in ARMS)
    regret = sum(
        pulls[index] * (best_p - reward_probability(ARMS[index], reward))
        for index in range(len(ARMS))
    )
    return {
        "values": values,
        "pulls": pulls,
        "total_reward": total_reward,
        "regret": regret,
    }


def run(
    reward: str,
    steps: int,
    epsilon: float,
    repeats: int,
    seed: int,
) -> dict[str, object]:
    runs = [run_once(reward, steps, epsilon, seed + offset) for offset in range(repeats)]
    mean_values = [
        sum(float(run_result["values"][index]) for run_result in runs) / repeats
        for index in range(len(ARMS))
    ]
    mean_pulls = [
        sum(int(run_result["pulls"][index]) for run_result in runs) / repeats
        for index in range(len(ARMS))
    ]
    mean_reward = sum(float(run_result["total_reward"]) for run_result in runs) / repeats
    mean_regret = sum(float(run_result["regret"]) for run_result in runs) / repeats
    most_pulled = max(range(len(ARMS)), key=lambda index: mean_pulls[index])
    return {
        "reward": reward,
        "steps": steps,
        "epsilon": epsilon,
        "repeats": repeats,
        "mean_values": mean_values,
        "mean_pulls": mean_pulls,
        "mean_reward": mean_reward,
        "mean_regret": mean_regret,
        "most_pulled": most_pulled,
        "best_expected": best_expected_arm(reward),
    }


def run_all(
    steps: int,
    epsilon: float,
    repeats: int,
    seed: int,
) -> list[dict[str, object]]:
    return [run(reward, steps, epsilon, repeats, seed) for reward in REWARDS]


def write_results(results: list[dict[str, object]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    lines = [
        "reward,most_pulled_arm,most_pulled_name,mean_reward,mean_regret,"
        "best_expected_arm,pulls_A,pulls_B,pulls_C,pulls_D"
    ]
    for result in results:
        pulls = [float(value) for value in result["mean_pulls"]]
        most = int(result["most_pulled"])
        lines.append(
            "{},{},{},{:.4f},{:.4f},{},{:.2f},{:.2f},{:.2f},{:.2f}".format(
                result["reward"],
                most,
                ARMS[most].name,
                float(result["mean_reward"]),
                float(result["mean_regret"]),
                int(result["best_expected"]),
                pulls[0],
                pulls[1],
                pulls[2],
                pulls[3],
            )
        )
    (out_dir / "bandit.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out_dir / "bandit_summary.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def format_table(results: list[dict[str, object]]) -> str:
    lines = [
        "reward       most_pulled            mean_reward  mean_regret  best_expected",
        "-----------  ---------------------  -----------  -----------  -------------",
    ]
    for result in results:
        most = int(result["most_pulled"])
        lines.append(
            "{:<11}  {:<21}  {:>10.2f}  {:>10.4f}  {:>13}".format(
                str(result["reward"]),
                ARMS[most].name,
                float(result["mean_reward"]),
                float(result["mean_regret"]),
                ARMS[int(result["best_expected"])].name,
            )
        )
    return "\n".join(lines)
