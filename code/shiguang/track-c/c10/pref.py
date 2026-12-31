"""C10 偏好优化 toy 实验：DPO 与 GRPO 的机制演示（纯标准库）。

不是 transformer，不是真实模型效果：策略是对夹具显式给出的候选特征做 softmax 的小模型，
只用来演示 DPO 的 β/参考策略/偏好准确率与 GRPO 的组内相对优势/组大小/采样成本。
所有指标由夹具实算、同 seed 可复现；所有参数（beta、lr、steps、seed、group_size、kl_coef）
必须显式传入、无静默默认；配置非法/缺参抛 ValueError。
"""

from __future__ import annotations

import json
import math
import random
from typing import Any

MODEL_KIND_DPO = "toy_linear_pref_policy"
MODEL_KIND_GRPO = "toy_softmax_policy"
NOT_TRANSFORMER = True
DPO_REQUIRED = ("beta", "lr", "steps", "seed", "init_theta", "min_pref_accuracy_gain")
GRPO_REQUIRED = ("group_size", "kl_coef", "lr", "steps", "seed", "init_theta")


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def _logsumexp(values: list[float]) -> float:
    m = max(values)
    return m + math.log(sum(math.exp(v - m) for v in values))


def _dot(theta: list[float], feats: list[float]) -> float:
    return sum(a * b for a, b in zip(theta, feats))


def _check_number(value: Any, name: str, *, positive: bool = False, nonneg: bool = False) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} 必须为数值：{value}")
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"{name} 必须为有限数：{value}")
    if positive and v <= 0:
        raise ValueError(f"{name} 必须为正数：{value}")
    if nonneg and v < 0:
        raise ValueError(f"{name} 不能为负：{value}")
    return v


def _check_int(value: Any, name: str, *, minimum: int = 1) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < minimum:
        raise ValueError(f"{name} 必须为不小于 {minimum} 的整数：{value}")
    return value


def _check_theta(value: Any, dim: int, name: str = "init_theta") -> list[float]:
    if not isinstance(value, list) or len(value) != dim:
        raise ValueError(f"{name} 必须是长度为 {dim} 的数值列表")
    return [_check_number(v, name) for v in value]


def validate_dpo_config(cfg: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cfg, dict):
        raise ValueError("配置必须是对象")
    for key in DPO_REQUIRED:
        if key not in cfg:
            raise ValueError(f"配置缺少必填字段：{key}")
    beta = _check_number(cfg["beta"], "beta", positive=True)
    lr = _check_number(cfg["lr"], "lr", positive=True)
    steps = _check_int(cfg["steps"], "steps")
    seed = cfg["seed"]
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f"seed 必须为整数：{seed}")
    theta = _check_theta(cfg["init_theta"], 3)
    gain = _check_number(cfg["min_pref_accuracy_gain"], "min_pref_accuracy_gain", nonneg=True)
    return {
        "beta": beta,
        "lr": lr,
        "steps": steps,
        "seed": seed,
        "init_theta": theta,
        "min_pref_accuracy_gain": gain,
    }


def validate_grpo_config(cfg: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cfg, dict):
        raise ValueError("配置必须是对象")
    for key in GRPO_REQUIRED:
        if key not in cfg:
            raise ValueError(f"配置缺少必填字段：{key}")
    group_size = _check_int(cfg["group_size"], "group_size", minimum=2)
    kl_coef = _check_number(cfg["kl_coef"], "kl_coef", nonneg=True)
    lr = _check_number(cfg["lr"], "lr", positive=True)
    steps = _check_int(cfg["steps"], "steps")
    seed = cfg["seed"]
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f"seed 必须为整数：{seed}")
    theta = _check_theta(cfg["init_theta"], 3)
    return {
        "group_size": group_size,
        "kl_coef": kl_coef,
        "lr": lr,
        "steps": steps,
        "seed": seed,
        "init_theta": theta,
    }


def load_pairs(path) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            for key in ("pair_id", "prompt_id", "split", "prompt", "chosen", "rejected"):
                if key not in row:
                    raise ValueError(f"偏好对缺少字段：{key}")
            if row["split"] not in ("train", "val"):
                raise ValueError(f"偏好对 split 只能取 train/val：{row['split']}")
            for key in ("chosen", "rejected"):
                cand = row[key]
                if not isinstance(cand, dict) or "features" not in cand or "text" not in cand:
                    raise ValueError(f"偏好对 {key} 缺少 features/text：{row['pair_id']}")
            pairs.append(row)
    if not pairs:
        raise ValueError("偏好对为空")
    return pairs


def load_prompts(path) -> list[dict[str, Any]]:
    prompts: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            for key in ("prompt_id", "split", "prompt", "candidates"):
                if key not in row:
                    raise ValueError(f"prompt 行缺少字段：{key}")
            cands = row["candidates"]
            if not isinstance(cands, list) or len(cands) < 2:
                raise ValueError(f"prompt {row['prompt_id']} 候选少于 2 个")
            for cand in cands:
                for key in ("candidate_id", "features", "reward"):
                    if key not in cand:
                        raise ValueError(f"prompt {row['prompt_id']} 候选缺少字段：{key}")
            prompts.append(row)
    if not prompts:
        raise ValueError("prompts 为空")
    return prompts


def _features(cand: dict[str, Any]) -> list[float]:
    feats = cand["features"]
    if not isinstance(feats, list) or len(feats) != 3:
        raise ValueError(f"候选 features 必须是长度 3 的列表：{cand.get('candidate_id')}")
    return [_check_number(v, "features", nonneg=True) for v in feats]


def _pref_metrics(theta: list[float], pairs: list[dict[str, Any]], beta: float) -> dict[str, Any]:
    if not pairs:
        return {"n": 0, "accuracy": 0.0, "margin": 0.0}
    correct = 0.0
    margin_sum = 0.0
    for pair in pairs:
        diff = [c - r for c, r in zip(_features(pair["chosen"]), _features(pair["rejected"]))]
        raw = _dot(theta, diff)
        if raw > 1e-12:
            correct += 1.0
        elif abs(raw) <= 1e-12:
            correct += 0.5  # 得分相同按 0.5 计（等价于二选一随机的期望准确率）
        margin_sum += beta * raw
    n = len(pairs)
    return {"n": n, "accuracy": round(correct / n, 4), "margin": round(margin_sum / n, 4)}


def run_dpo(pairs_path, cfg: dict[str, Any]) -> dict[str, Any]:
    """DPO toy：对候选特征打分，配对 logistic 损失 + 显式梯度更新。"""
    params = validate_dpo_config(cfg)
    pairs = load_pairs(pairs_path)
    train = [p for p in pairs if p["split"] == "train"]
    val = [p for p in pairs if p["split"] == "val"]
    if not train or not val:
        raise ValueError("偏好对必须同时包含 train 与 val")
    train_prompts = {p["prompt_id"] for p in train}
    val_prompts = {p["prompt_id"] for p in val}
    leaked = sorted(train_prompts & val_prompts)
    failed: list[str] = []
    if leaked:
        failed.append("prompt_split_leak")
    theta_ref = list(params["init_theta"])
    theta = list(params["init_theta"])
    beta = params["beta"]
    lr = params["lr"]
    history: list[float] = []
    for _ in range(params["steps"]):
        grad = [0.0, 0.0, 0.0]
        for pair in train:
            diff = [c - r for c, r in zip(_features(pair["chosen"]), _features(pair["rejected"]))]
            m = beta * (_dot(theta, diff) - _dot(theta_ref, diff))
            # loss = log(1 + exp(-m)); dL/dθ = -sigmoid(-m) * beta * diff
            scale = -_sigmoid(-m) * beta
            for j in range(3):
                grad[j] += scale * diff[j]
        for j in range(3):
            theta[j] -= lr * grad[j] / len(train)
        loss = _mean_dpo_loss(theta, theta_ref, train, beta)
        history.append(round(loss, 6))

    before_train = _pref_metrics(theta_ref, train, beta)
    after_train = _pref_metrics(theta, train, beta)
    before_val = _pref_metrics(theta_ref, val, beta)
    after_val = _pref_metrics(theta, val, beta)
    gain = round(after_val["accuracy"] - before_val["accuracy"], 4)
    if gain < params["min_pref_accuracy_gain"]:
        failed.append("val_accuracy_gain_below_min")
    kl_proxy = round(math.sqrt(sum((a - b) ** 2 for a, b in zip(theta, theta_ref))), 6)
    return {
        "status": "fail" if failed else "ok",
        "failed": failed,
        "warnings": [],
        "model_kind": MODEL_KIND_DPO,
        "not_transformer": NOT_TRANSFORMER,
        "model_note": "toy 线性特征策略：只做机制演示，不是 transformer，不是真实模型效果",
        "method": "dpo",
        "config": params,
        "beta": beta,
        "pairs": {"train": len(train), "val": len(val)},
        "before": {"train": before_train, "val": before_val, "kl_proxy": 0.0},
        "after": {"train": after_train, "val": after_val, "kl_proxy": kl_proxy},
        "delta": {
            "train_accuracy": round(after_train["accuracy"] - before_train["accuracy"], 4),
            "val_accuracy": gain,
            "val_margin": round(after_val["margin"] - before_val["margin"], 4),
        },
        "theta": [round(v, 6) for v in theta],
        "theta_ref": [round(v, 6) for v in theta_ref],
        "history": history,
        "assumptions": [
            "toy 策略：每个候选回答由夹具显式给出 3 维特征（长度/依据/格式），得分 = theta·features；"
            "同一 prompt 只有 chosen/rejected 两个候选时，池内 softmax 的归一化项在 logp(w)−logp(l) 中相消",
            "DPO 损失 = mean over train pairs of log(1 + exp(−β · (logp(w)−logp_ref(w) − logp(l)+logp_ref(l))))；"
            "theta_ref 固定为 init_theta（参考策略），m = β·(θ·diff − θ_ref·diff)；梯度 = −σ(−m)·β·(f_w − f_l) 的平均",
            "偏好准确率 = θ·(f_chosen − f_rejected) > 0 的偏好对占比（得分相同按 0.5 计）；"
            "margin = β·θ·(f_chosen − f_rejected) 的均值",
            "kl_proxy = ||θ − θ_ref||₂：只是策略偏离参考策略的参数距离代理，不是 token 级 KL",
            "所有参数（beta/lr/steps/seed/init_theta/min_pref_accuracy_gain）显式传入，无默认；同参数可复现",
        ],
        "unverified": [
            "未训练真实语言模型、未计算真实 token log-prob；toy 策略不是 transformer",
            "偏好准确率的数值只反映夹具特征与配置，不代表任何真实模型的对齐效果",
        ],
    }


def _mean_dpo_loss(theta: list[float], theta_ref: list[float], pairs: list[dict[str, Any]], beta: float) -> float:
    total = 0.0
    for pair in pairs:
        diff = [c - r for c, r in zip(_features(pair["chosen"]), _features(pair["rejected"]))]
        m = beta * (_dot(theta, diff) - _dot(theta_ref, diff))
        total += math.log1p(math.exp(-m)) if m >= 0 else -m + math.log1p(math.exp(m))
    return total / len(pairs)


def _softmax(scores: list[float]) -> list[float]:
    z = _logsumexp(scores)
    return [math.exp(s - z) for s in scores]


def _policy_stats(
    theta: list[float], theta_ref: list[float], prompt: dict[str, Any]
) -> tuple[list[float], float, float, float]:
    """返回 (softmax 权重, 期望奖励, 熵, 对参考策略 theta_ref 的 KL)。"""
    feats = [_features(c) for c in prompt["candidates"]]
    probs = _softmax([_dot(theta, f) for f in feats])
    ref_probs = _softmax([_dot(theta_ref, f) for f in feats])
    rewards = [float(c["reward"]) for c in prompt["candidates"]]
    exp_reward = sum(p * r for p, r in zip(probs, rewards))
    entropy = -sum(p * math.log(p) for p in probs if p > 0)
    kl = sum(p * math.log(p / q) for p, q in zip(probs, ref_probs) if p > 0)
    return probs, exp_reward, entropy, kl


def _kl_grad(theta: list[float], theta_ref: list[float], prompt: dict[str, Any]) -> list[float]:
    """dKL(π_θ||π_ref)/dθ = Σ p_i (f_i − f̄) · log(p_i / q_i)，q 为参考策略概率。"""
    feats = [_features(c) for c in prompt["candidates"]]
    probs = _softmax([_dot(theta, f) for f in feats])
    ref_probs = _softmax([_dot(theta_ref, f) for f in feats])
    fbar = [sum(p * f[j] for p, f in zip(probs, feats)) for j in range(3)]
    grad = [0.0, 0.0, 0.0]
    for p, q, f in zip(probs, ref_probs, feats):
        if p <= 0:
            continue
        w = p * math.log(p / q)
        for j in range(3):
            grad[j] += w * (f[j] - fbar[j])
    return grad


def run_grpo(prompts_path, cfg: dict[str, Any]) -> dict[str, Any]:
    """GRPO toy：每个 prompt 采 G 条候选，按组内均值/标准差算优势并更新策略。"""
    params = validate_grpo_config(cfg)
    prompts = load_prompts(prompts_path)
    train = [p for p in prompts if p["split"] == "train"]
    eval_set = [p for p in prompts if p["split"] == "eval"]
    if not train or not eval_set:
        raise ValueError("prompts 必须同时包含 train 与 eval")
    theta_ref = list(params["init_theta"])
    theta = list(params["init_theta"])
    group_size = params["group_size"]
    kl_coef = params["kl_coef"]
    lr = params["lr"]
    rng = random.Random(params["seed"])

    def evaluate(vec: list[float]) -> dict[str, float]:
        rewards: list[float] = []
        entropies: list[float] = []
        kls: list[float] = []
        for prompt in eval_set:
            _, r, e, kl = _policy_stats(vec, theta_ref, prompt)
            rewards.append(r)
            entropies.append(e)
            kls.append(kl)
        n = len(eval_set)
        return {
            "mean_reward": round(sum(rewards) / n, 4),
            "entropy": round(sum(entropies) / n, 4),
            "kl_to_ref": round(sum(kls) / n, 4),
        }

    before = evaluate(theta)
    last_advantages: list[dict[str, Any]] = []
    sample_prompt = train[0]
    rewards_vec: list[float] = []
    for step in range(params["steps"]):
        prompt = train[step % len(train)]
        cands = prompt["candidates"]
        feats = [_features(c) for c in cands]
        probs = _softmax([_dot(theta, f) for f in feats])
        picked = rng.choices(range(len(cands)), weights=probs, k=group_size)
        rewards = [float(cands[i]["reward"]) for i in picked]
        group_mean = sum(rewards) / group_size
        var = sum((r - group_mean) ** 2 for r in rewards) / group_size
        std = math.sqrt(var)
        if std > 1e-12:
            advantages = [(r - group_mean) / std for r in rewards]
        else:
            advantages = [0.0] * group_size
        fbar = [sum(p * f[j] for p, f in zip(probs, feats)) for j in range(3)]
        grad = [0.0, 0.0, 0.0]
        for idx, adv in zip(picked, advantages):
            for j in range(3):
                grad[j] += adv * (feats[idx][j] - fbar[j]) / group_size
        kl_grad = _kl_grad(theta, theta_ref, prompt)
        for j in range(3):
            theta[j] += lr * (grad[j] - kl_coef * kl_grad[j])
        if step == 0:
            rewards_vec = rewards
            last_advantages = [
                {"candidate_index": idx, "reward": r, "advantage": round(a, 4)}
                for idx, r, a in zip(picked, rewards, advantages)
            ]

    after = evaluate(theta)
    returned = {
        "status": "ok",
        "failed": [],
        "warnings": [],
        "model_kind": MODEL_KIND_GRPO,
        "not_transformer": NOT_TRANSFORMER,
        "model_note": "toy 候选 softmax 策略：只做机制演示，不是 transformer，不是真实模型效果",
        "method": "grpo",
        "config": params,
        "group_size": group_size,
        "prompts": {"train": len(train), "eval": len(eval_set)},
        "before": before,
        "after": after,
        "delta": {
            "mean_reward": round(after["mean_reward"] - before["mean_reward"], 4),
            "entropy": round(after["entropy"] - before["entropy"], 4),
            "kl_to_ref": round(after["kl_to_ref"] - before["kl_to_ref"], 4),
        },
        "group_example": {
            "prompt_id": sample_prompt["prompt_id"],
            "group_size": group_size,
            "rewards": rewards_vec,
            "advantages": last_advantages,
            "advantage_sum": round(sum(a["advantage"] for a in last_advantages), 4),
        },
        "theta": [round(v, 6) for v in theta],
        "theta_ref": [round(v, 6) for v in theta_ref],
        "assumptions": [
            "toy 策略：每个候选回答由夹具显式给出 3 维特征与显式 reward；同一 prompt 内对候选做 softmax，"
            "概率 p_i ∝ exp(θ·f_i)",
            "每个 step 取一个 train prompt，按当前策略有放回采样 group_size 条候选（同组可重复）；"
            "组内优势 = (reward − 组均值) / 组标准差（组标准差为 0 时优势全为 0）",
            "更新：θ += lr · (mean(优势 · (f_i − f̄)) − kl_coef · dKL(π||π_ref)/dθ)；参考策略 π_ref 由 init_theta 给出"
            "（θ_ref 与 init_theta 相同），不是固定均匀分布",
            "before/after 在 eval prompts 上用期望奖励 Σ p_i r_i、策略熵与对参考策略的 KL 报告（确定性，不依赖采样）",
            "group_size≥2、kl_coef≥0、lr>0、steps≥1、seed/init_theta 全部显式传入，无默认；同参数可复现",
        ],
        "unverified": [
            "未训练真实语言模型、未调用外部模型或奖励模型；toy 策略不是 transformer",
            "reward 由夹具显式给出（构造值），不代表真实任务奖励或真实 GRPO 效果",
        ],
    }
    return returned
