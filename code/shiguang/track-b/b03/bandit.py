"""b03 探索与利用 toy：ε-greedy 与 Thompson sampling（合成多臂）。

合成演示/测试夹具，不是数据集；不用于业务读数/不进入案例圣经。
ε-greedy 的直觉回链基础册第 49 章，这里不重推；Thompson sampling 用 Beta 后验。
"""

from __future__ import annotations

from typing import Any

import numpy as np

N_ARMS = 20
COLD_ARMS = 8
ROUNDS = 2000
EPSILON = 0.1
BANDIT_SEED = 5104


def _arm_probs(seed: int = BANDIT_SEED) -> np.ndarray:
    rng = np.random.default_rng(seed)
    probs = rng.uniform(0.02, 0.30, size=N_ARMS)
    # 冷启动臂：真实概率不差，但历史没有数据，必须被探索才被发现
    probs[N_ARMS - COLD_ARMS :] = rng.uniform(0.12, 0.30, size=COLD_ARMS)
    return probs


def run_bandit(strategy: str = "eps_greedy", seed: int = BANDIT_SEED, rounds: int = ROUNDS) -> dict[str, Any]:
    """运行 ε-greedy 或 Thompson sampling 的合成 toy；同一 seed 结果可复现。"""
    probs = _arm_probs(seed)
    rng = np.random.default_rng(seed + 1)
    best = float(probs.max())
    counts = np.zeros(N_ARMS, dtype=float)
    rewards = np.zeros(N_ARMS, dtype=float)

    if strategy == "thompson":
        alpha = np.ones(N_ARMS, dtype=float)
        beta = np.ones(N_ARMS, dtype=float)
    elif strategy != "eps_greedy":
        raise ValueError("strategy 只支持 eps_greedy 或 thompson")

    total_reward = 0
    regret = 0.0
    cold_impressions = 0
    non_best_rounds = 0
    for _ in range(rounds):
        means = np.divide(rewards, counts, out=np.zeros_like(rewards), where=counts > 0)
        empirical_best = int(np.argmax(means)) if counts.sum() > 0 else -1
        if strategy == "eps_greedy":
            if rng.random() < EPSILON or counts.sum() == 0:
                arm = int(rng.integers(0, N_ARMS))
            else:
                arm = empirical_best
        else:
            samples = rng.beta(alpha, beta)
            arm = int(np.argmax(samples))
        if empirical_best != -1 and arm != empirical_best:
            non_best_rounds += 1
        reward = int(rng.random() < probs[arm])
        counts[arm] += 1
        rewards[arm] += reward
        if strategy == "thompson":
            alpha[arm] += reward
            beta[arm] += 1 - reward
        total_reward += reward
        regret += best - float(probs[arm])
        if arm >= N_ARMS - COLD_ARMS:
            cold_impressions += 1

    return {
        "strategy": strategy,
        "rounds": rounds,
        "total_reward": total_reward,
        "cumulative_regret": round(regret, 4),
        "explore_ratio": round(non_best_rounds / rounds, 4),
        "cold_arm_impressions": cold_impressions,
        "cold_arm_impression_share": round(cold_impressions / rounds, 4),
    }


if __name__ == "__main__":
    for name in ("eps_greedy", "thompson"):
        print(run_bandit(name))
