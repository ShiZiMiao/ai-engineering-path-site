"""C13 toy 模型合并：同源（同基座/同架构/同 tokenizer）toy checkpoint 的 soup/SLERP/TIES（纯标准库，CPU-only 离线）。

这是 toy 线性 softmax 分类器上的构造实验，不是真实模型权重合并；
输出 estimated: true、model_kind: "toy_weight_merge"、not_real_model: true。
同源前提：候选的 base_id、architecture、tokenizer 必须与基座一致；不一致记入 failed（CLI 退 1），
不做异源对齐（异源合并与置换对齐只在正文边界与 L3 地图提及）。
所有参数显式传入；缺字段/类型错误抛 ValueError（CLI 退 2）；业务校验不通过写入 failed（CLI 退 1）。
"""

from __future__ import annotations

import math
import random
from typing import Any

from stats_util import accuracy, softmax

ASSUMPTIONS = [
    "toy 线性 softmax 分类器（K 类 × d 维权重 + 偏置），合成簇数据；基座与候选共享架构与 tokenizer 标识",
    "任务向量 tau = 微调权重 − 基座权重；同源前提（base_id/architecture/tokenizer 一致）直接校验",
    "model soup：候选权重等权平均；贪心 soup 从基座开始逐个尝试加入并用验证集决定是否保留",
    "每个候选使用自己的 seed 生成任务数据、用 task 字符串映射到偏重的类别；同 seed 可复现",
    "SLERP：在两个候选模型权重之间按系数 t 做逐元素球面插值（近似同向时退化为线性插值）",
    "TIES：按 |tau| 全局 top_k_pct trim、按 trim 后求和符号 elect sign、只合并同号 tau 后平均并加回基座",
    "验证集内选模型；指标是构造验证集准确率，不是真实模型能力；异源合并与置换对齐不在本章范围",
]
UNVERIFIED = [
    "真实模型合并后的能力、任务冲突与规模效应",
    "异源模型/不同初始化的置换对齐（Git Re-Basin 等只在边界与 L3 地图提及）",
]


def _check_pos_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive int")
    return value


def _check_pos_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or float(value) <= 0:
        raise ValueError(f"{name} must be a positive number")
    return float(value)


def _flatten(model: dict[str, Any]) -> list[float]:
    out: list[float] = []
    for row in model["w"]:
        out.extend(float(v) for v in row)
    out.extend(float(v) for v in model["b"])
    return out


def _unflatten(flat: list[float], k: int, d: int) -> dict[str, Any]:
    w = [[float(flat[c * d + t]) for t in range(d)] for c in range(k)]
    b = [float(flat[k * d + c]) for c in range(k)]
    return {"w": w, "b": b}


def _logits(model: dict[str, Any], x: list[float]) -> list[float]:
    d = len(model["w"][0])
    return [model["b"][c] + sum(model["w"][c][t] * x[t] for t in range(d)) for c in range(len(model["b"]))]


def _linear_accuracy(model: dict[str, Any], xs: list[list[float]], ys: list[int]) -> float:
    return accuracy([softmax(_logits(model, x)) for x in xs], ys)


def _train_linear(model: dict[str, Any], xs: list[list[float]], ys: list[int], steps: int, lr: float) -> None:
    """就地训练 toy 线性 softmax 分类器。"""
    k = len(model["b"])
    d = len(model["w"][0])
    n = len(xs)
    for _ in range(steps):
        grads = [[0.0] * d for _ in range(k)]
        gb = [0.0] * k
        for x, y in zip(xs, ys):
            p = softmax(_logits(model, x))
            for c in range(k):
                diff = p[c] - (1.0 if c == y else 0.0)
                gb[c] += diff
                for t in range(d):
                    grads[c][t] += diff * x[t]
        for c in range(k):
            model["b"][c] -= lr * gb[c] / n
            for t in range(d):
                model["w"][c][t] -= lr * grads[c][t] / n


def _sample_clusters(
    cfg: dict[str, Any], n: int, rng: random.Random, centers: list[list[float]], spread: float
) -> tuple[list[list[float]], list[int]]:
    k = cfg["num_classes"]
    xs: list[list[float]] = []
    ys: list[int] = []
    for i in range(n):
        y = i % k
        xs.append([centers[y][j] + rng.gauss(0.0, spread) for j in range(len(centers[0]))])
        ys.append(y)
    return xs, ys


def _make_val(cfg: dict[str, Any]) -> tuple[list[list[float]], list[int], list[list[float]]]:
    """验证集与基座中心：验证集用于选模型与报指标，同一分布。"""
    k = cfg["num_classes"]
    d = cfg["num_features"]
    n_val = cfg["n_val"]
    seed = cfg["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an int")
    spread = cfg["cluster_spread"]
    rng = random.Random(seed + 71)
    centers = [[rng.uniform(-1.6, 1.6) for _ in range(d)] for _ in range(k)]
    xs, ys = _sample_clusters(cfg, n_val, rng, centers, spread)
    return xs, ys, centers


def _make_base(cfg: dict[str, Any], centers: list[list[float]]) -> dict[str, Any]:
    k = cfg["num_classes"]
    d = cfg["num_features"]
    rng = random.Random(cfg["seed"] + 131)
    xs, ys = _sample_clusters(cfg, cfg["n_base_train"], rng, centers, cfg["cluster_spread"])
    model = {"w": [[0.0] * d for _ in range(k)], "b": [0.0] * k}
    _train_linear(model, xs, ys, cfg["base_steps"], cfg["lr"])
    return model


def _make_candidate(
    cfg: dict[str, Any], base: dict[str, Any], centers: list[list[float]], cand: dict[str, Any]
) -> dict[str, Any]:
    """任务候选：用候选自己的 seed 与 task 生成任务数据，再在任务数据上微调基座副本。"""
    k = cfg["num_classes"]
    d = cfg["num_features"]
    shift = cfg["task_shift"]
    spread = cfg["cluster_spread"]
    rng = random.Random(int(cand["seed"]))
    task_centers = [[c + rng.uniform(-shift, shift) for c in center] for center in centers]
    preferred = sum(ord(ch) for ch in cand["task"]) % k
    xs: list[list[float]] = []
    ys: list[int] = []
    for i in range(cfg["n_train_per_task"]):
        y = preferred if (i % 3 == 0) else (i % k)
        xs.append([task_centers[y][j] + rng.gauss(0.0, spread) for j in range(d)])
        ys.append(y)
    model = {"w": [row[:] for row in base["w"]], "b": base["b"][:]}
    _train_linear(model, xs, ys, cfg["finetune_steps"], cfg["lr"])
    return model


def soup_uniform(models: list[dict[str, Any]], k: int, d: int) -> dict[str, Any]:
    """均匀 model soup：候选权重等权平均。"""
    flats = [_flatten(m) for m in models]
    n = len(flats)
    avg = [sum(f[i] for f in flats) / n for i in range(len(flats[0]))]
    return _unflatten(avg, k, d)


def soup_greedy(
    base: dict[str, Any],
    candidates: list[dict[str, Any]],
    xs: list[list[float]],
    ys: list[int],
    k: int,
    d: int,
) -> tuple[dict[str, Any], list[int]]:
    """贪心 model soup：从基座开始逐个尝试加候选，验证集不降才纳入。"""
    current_flat = _flatten(base)
    count = 1
    chosen: list[int] = []
    best_acc = _linear_accuracy(base, xs, ys)
    for idx, cand in enumerate(candidates):
        cand_flat = _flatten(cand)
        trial_flat = [(current_flat[i] * count + cand_flat[i]) / (count + 1) for i in range(len(current_flat))]
        trial = _unflatten(trial_flat, k, d)
        trial_acc = _linear_accuracy(trial, xs, ys)
        if trial_acc >= best_acc - 1e-12:
            current_flat = trial_flat
            count += 1
            chosen.append(idx)
            best_acc = trial_acc
    return _unflatten(current_flat, k, d), chosen


def slerp(a: dict[str, Any], b: dict[str, Any], t: float, k: int, d: int) -> dict[str, Any]:
    """按整个权重向量做球面线性插值：先算两向量夹角，再用同一组系数逐元素组合。

    两向量近似同向（cos > 0.9995）时退化为线性插值；零向量时退化为线性插值。
    """
    fa = _flatten(a)
    fb = _flatten(b)
    na = math.sqrt(sum(x * x for x in fa))
    nb = math.sqrt(sum(x * x for x in fb))
    if na < 1e-12 or nb < 1e-12:
        out = [(1.0 - t) * x + t * y for x, y in zip(fa, fb)]
        return _unflatten(out, k, d)
    cos_omega = max(-1.0, min(1.0, sum(x * y for x, y in zip(fa, fb)) / (na * nb)))
    if cos_omega > 0.9995:
        out = [(1.0 - t) * x + t * y for x, y in zip(fa, fb)]
        return _unflatten(out, k, d)
    omega = math.acos(cos_omega)
    sa = math.sin((1.0 - t) * omega) / math.sin(omega)
    sb = math.sin(t * omega) / math.sin(omega)
    out = [sa * x + sb * y for x, y in zip(fa, fb)]
    return _unflatten(out, k, d)


def ties(
    base: dict[str, Any],
    candidates: list[dict[str, Any]],
    top_k_pct: float,
    k: int,
    d: int,
) -> tuple[dict[str, Any], float, float]:
    """TIES 三步：trim top_k_pct → elect sign → 只合并同号 tau 后平均加回基座。

    返回 (合并模型, 被 trim 元素比例, 候选间符号冲突率)。
    """
    base_flat = _flatten(base)
    taus = [[c_flat - b for c_flat, b in zip(_flatten(cand), base_flat)] for cand in candidates]
    total = len(base_flat)
    keep = max(1, int(math.ceil(total * top_k_pct)))
    trimmed: list[list[float]] = []
    trimmed_ratio_sum = 0.0
    for tau in taus:
        order = sorted(range(total), key=lambda i: (-abs(tau[i]), i))
        kept = set(order[:keep])
        trimmed.append([tau[i] if i in kept else 0.0 for i in range(total)])
        trimmed_ratio_sum += 1.0 - len(kept) / total
    elected = []
    for i in range(total):
        s = sum(tau[i] for tau in trimmed)
        elected.append(0 if abs(s) < 1e-12 else (1 if s > 0 else -1))
    merged = []
    for i in range(total):
        same = [tau[i] for tau in trimmed if elected[i] != 0 and tau[i] * elected[i] > 0]
        merged.append(0.0 if (elected[i] == 0 or not same) else sum(same) / len(same))
    out = [base_flat[i] + merged[i] for i in range(total)]
    sign_conflict = 0
    for i in range(total):
        if any(tau[i] > 0 for tau in taus) and any(tau[i] < 0 for tau in taus):
            sign_conflict += 1
    return (
        _unflatten(out, k, d),
        trimmed_ratio_sum / len(taus),
        sign_conflict / total,
    )


def _validate(cfg: dict[str, Any]) -> None:
    for key in (
        "num_classes",
        "num_features",
        "n_val",
        "n_base_train",
        "n_train_per_task",
        "seed",
        "cluster_spread",
        "task_shift",
        "base_steps",
        "finetune_steps",
        "lr",
        "top_k_pct",
        "slerp_t",
        "base_id",
        "architecture",
        "tokenizer",
        "candidates",
    ):
        if key not in cfg:
            raise ValueError(f"missing key: {key}")
    _check_pos_int(cfg["num_classes"], "num_classes")
    _check_pos_int(cfg["num_features"], "num_features")
    _check_pos_int(cfg["n_val"], "n_val")
    _check_pos_int(cfg["n_base_train"], "n_base_train")
    _check_pos_int(cfg["n_train_per_task"], "n_train_per_task")
    _check_pos_float(cfg["cluster_spread"], "cluster_spread")
    _check_pos_float(cfg["task_shift"], "task_shift")
    _check_pos_int(cfg["base_steps"], "base_steps")
    _check_pos_int(cfg["finetune_steps"], "finetune_steps")
    _check_pos_float(cfg["lr"], "lr")
    for key in ("top_k_pct", "slerp_t"):
        if isinstance(cfg[key], bool) or not isinstance(cfg[key], (int, float)):
            raise ValueError(f"{key} must be a number")
    for key in ("base_id", "architecture", "tokenizer"):
        if not isinstance(cfg[key], str) or not cfg[key]:
            raise ValueError(f"{key} must be a non-empty string")
    cands = cfg["candidates"]
    if not isinstance(cands, list):
        raise ValueError("candidates must be a list")
    for cand in cands:
        if not isinstance(cand, dict):
            raise ValueError("candidate must be an object")
        for key in ("candidate_id", "base_id", "architecture", "tokenizer", "seed", "task"):
            if key not in cand:
                raise ValueError(f"candidate missing key: {key}")
        if not isinstance(cand["candidate_id"], str) or not cand["candidate_id"]:
            raise ValueError("candidate_id must be a non-empty string")
        for key in ("base_id", "architecture", "tokenizer", "task"):
            if not isinstance(cand[key], str):
                raise ValueError(f"candidate {key} must be a string")
        if isinstance(cand["seed"], bool) or not isinstance(cand["seed"], int):
            raise ValueError(f"candidate seed must be an int: {cand['candidate_id']}")
        if not cand["task"]:
            raise ValueError(f"candidate task must be non-empty: {cand['candidate_id']}")


def _fail_result(cfg: dict[str, Any], failed: list[str], lineage_ok: bool) -> dict[str, Any]:
    return {
        "status": "fail",
        "failed": failed,
        "warnings": [],
        "estimated": True,
        "model_kind": "toy_weight_merge",
        "not_real_model": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "base_id": cfg["base_id"],
        "architecture": cfg["architecture"],
        "tokenizer": cfg["tokenizer"],
        "lineage_ok": lineage_ok,
        "base_accuracy": None,
        "candidate_accuracies": [],
        "methods": None,
        "sign_conflict_rate": None,
        "ties_trim_ratio": None,
    }


def run(cfg: dict[str, Any]) -> dict[str, Any]:
    _validate(cfg)
    failed: list[str] = []
    # 业务校验：top_k_pct ∈ (0,1]、slerp_t ∈ [0,1]、候选非空且同源
    cands = cfg["candidates"]
    if not cands:
        failed.append("candidates_empty")
    if float(cfg["top_k_pct"]) <= 0.0 or float(cfg["top_k_pct"]) > 1.0:
        failed.append(f"top_k_pct_out_of_range:{float(cfg['top_k_pct']):g}")
    if float(cfg["slerp_t"]) < 0.0 or float(cfg["slerp_t"]) > 1.0:
        failed.append(f"slerp_t_out_of_range:{float(cfg['slerp_t']):g}")
    lineage_ok = True
    for cand in cands:
        if cand["base_id"] != cfg["base_id"]:
            failed.append(f"lineage_base_mismatch:{cand['candidate_id']}")
            lineage_ok = False
        if cand["architecture"] != cfg["architecture"]:
            failed.append(f"lineage_architecture_mismatch:{cand['candidate_id']}")
            lineage_ok = False
        if cand["tokenizer"] != cfg["tokenizer"]:
            failed.append(f"lineage_tokenizer_mismatch:{cand['candidate_id']}")
            lineage_ok = False
    if len(cands) < 2:
        failed.append("at_least_two_candidates_required_for_slerp")
    if failed:
        return _fail_result(cfg, failed, lineage_ok)

    k = cfg["num_classes"]
    d = cfg["num_features"]
    xs, ys, centers = _make_val(cfg)
    base = _make_base(cfg, centers)
    base_acc = _linear_accuracy(base, xs, ys)
    candidates = [_make_candidate(cfg, base, centers, cand) for cand in cands]
    candidate_accs = [_linear_accuracy(c, xs, ys) for c in candidates]

    soup_u = soup_uniform(candidates, k, d)
    soup_g, chosen = soup_greedy(base, candidates, xs, ys, k, d)
    sl = slerp(candidates[0], candidates[1], float(cfg["slerp_t"]), k, d)
    ties_model, trim_ratio, conflict = ties(base, candidates, float(cfg["top_k_pct"]), k, d)
    methods = {
        "soup_uniform": {
            "accuracy": _linear_accuracy(soup_u, xs, ys),
            "input_count": len(candidates),
        },
        "soup_greedy": {
            "accuracy": _linear_accuracy(soup_g, xs, ys),
            "chosen_candidates": chosen,
            "input_count": len(chosen) + 1,
        },
        "slerp": {
            "accuracy": _linear_accuracy(sl, xs, ys),
            "t": float(cfg["slerp_t"]),
            "pair": [0, 1],
        },
        "ties": {
            "accuracy": _linear_accuracy(ties_model, xs, ys),
            "top_k_pct": float(cfg["top_k_pct"]),
            "trim_ratio": trim_ratio,
            "sign_conflict_rate": conflict,
        },
    }
    return {
        "status": "ok",
        "failed": [],
        "warnings": [],
        "estimated": True,
        "model_kind": "toy_weight_merge",
        "not_real_model": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "base_id": cfg["base_id"],
        "architecture": cfg["architecture"],
        "tokenizer": cfg["tokenizer"],
        "lineage_ok": lineage_ok,
        "base_accuracy": base_acc,
        "candidate_accuracies": candidate_accs,
        "methods": methods,
        "sign_conflict_rate": conflict,
        "ties_trim_ratio": trim_ratio,
    }
