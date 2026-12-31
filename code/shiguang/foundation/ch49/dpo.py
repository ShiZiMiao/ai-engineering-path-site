"""A four-action toy policy trained with the DPO loss.

This is a mechanism demo, not a language-model training script.  One response
is treated as one action; the real LLM case sums token log-probabilities.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

CANDIDATES = (
    "标题：机械键盘",
    "标题：九成新机械键盘",
    "标题：九成新机械键盘，青轴",
    "标题：九成新青轴机械键盘，箱说全",
)

# (chosen, rejected); the quality order is 3 > 2 > 1 > 0.
PAIRS = ((1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2))

THETA_REF = np.asarray([0.2, 0.0, -0.1, 0.1], dtype=float)


def log_softmax(theta: np.ndarray) -> np.ndarray:
    shifted = theta - np.max(theta)
    return shifted - np.log(np.sum(np.exp(shifted)))


def softmax(theta: np.ndarray) -> np.ndarray:
    return np.exp(log_softmax(theta))


def _sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_value = math.exp(value)
    return exp_value / (1.0 + exp_value)


def _one_hot(index: int, size: int) -> np.ndarray:
    result = np.zeros(size, dtype=float)
    result[index] = 1.0
    return result


def dpo_loss_and_grad(
    theta: np.ndarray,
    theta_ref: np.ndarray,
    pairs: tuple[tuple[int, int], ...],
    beta: float,
) -> tuple[float, np.ndarray]:
    logp = log_softmax(theta)
    logp_ref = log_softmax(theta_ref)
    total_loss = 0.0
    total_grad = np.zeros_like(theta)
    for chosen, rejected in pairs:
        margin = beta * ((logp[chosen] - logp_ref[chosen]) - (logp[rejected] - logp_ref[rejected]))
        total_loss += float(np.logaddexp(0.0, -margin))
        # For a single softmax over actions the pi terms cancel in the
        # difference, leaving beta * (e_chosen - e_rejected).
        total_grad += (
            -_sigmoid(-float(margin))
            * beta
            * (_one_hot(chosen, len(theta)) - _one_hot(rejected, len(theta)))
        )
    return total_loss / len(pairs), total_grad / len(pairs)


def kl_divergence(theta: np.ndarray, theta_ref: np.ndarray) -> float:
    logp = log_softmax(theta)
    logp_ref = log_softmax(theta_ref)
    probabilities = np.exp(logp)
    return float(np.sum(probabilities * (logp - logp_ref)))


def mean_margin(theta: np.ndarray, pairs: tuple[tuple[int, int], ...]) -> float:
    """Mean chosen-minus-rejected log-probability over the preference pairs."""
    logp = log_softmax(theta)
    values = [float(logp[chosen] - logp[rejected]) for chosen, rejected in pairs]
    return sum(values) / len(values)


def train_dpo(
    beta: float,
    steps: int,
    learning_rate: float,
) -> dict[str, object]:
    """Run the toy DPO loop.

    ``beta`` is the KL coefficient: a larger value means a stronger penalty on
    deviation from the reference, so the intended policy is more conservative.
    The toy uses fixed steps/learning rate; observed KL is an optimization
    artifact, not a definition test for ``beta``. No random seed is used.
    """
    theta = THETA_REF.copy()
    losses: list[float] = []
    for _ in range(steps):
        loss, grad = dpo_loss_and_grad(theta, THETA_REF, PAIRS, beta)
        theta -= learning_rate * grad
        losses.append(loss)
    return {
        "beta": beta,
        "steps": steps,
        "learning_rate": learning_rate,
        "initial_probs": softmax(THETA_REF).tolist(),
        "final_probs": softmax(theta).tolist(),
        "initial_kl": kl_divergence(THETA_REF, THETA_REF),
        "final_kl": kl_divergence(theta, THETA_REF),
        "initial_margin": mean_margin(THETA_REF, PAIRS),
        "final_margin": mean_margin(theta, PAIRS),
        "loss_first": losses[0],
        "loss_last": losses[-1],
        "final_theta": theta.tolist(),
    }


def run_sweep(
    betas: tuple[float, ...],
    steps: int,
    learning_rate: float,
) -> list[dict[str, object]]:
    return [train_dpo(beta, steps, learning_rate) for beta in betas]


def write_metrics(path: Path, results: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "candidates": list(CANDIDATES),
        "pairs": [list(pair) for pair in PAIRS],
        "theta_ref": THETA_REF.tolist(),
        "results": results,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def format_table(results: list[dict[str, object]]) -> str:
    lines = [
        "beta   loss_first  loss_last  kl_init  kl_final  margin_init  margin_final",
        "-----  ----------  ---------  -------  --------  -----------  ------------",
    ]
    for result in results:
        lines.append(
            "{:<5.2f}  {:>10.4f}  {:>9.4f}  {:>7.4f}  {:>8.4f}  {:>11.4f}  {:>12.4f}".format(
                float(result["beta"]),
                float(result["loss_first"]),
                float(result["loss_last"]),
                float(result["initial_kl"]),
                float(result["final_kl"]),
                float(result["initial_margin"]),
                float(result["final_margin"]),
            )
        )
    lines.append("")
    lines.append("probabilities (initial -> final):")
    for result in results:
        initial = [float(value) for value in result["initial_probs"]]
        final = [float(value) for value in result["final_probs"]]
        parts = "  ".join(
            f"p{index} {initial[index]:.4f}->{final[index]:.4f}" for index in range(len(initial))
        )
        lines.append(f"beta {float(result['beta']):.2f}: {parts}")
    return "\n".join(lines)
