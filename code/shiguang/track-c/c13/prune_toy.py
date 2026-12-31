"""C13 toy 剪枝实验：toy 隐藏层权重上的非结构化/结构化剪枝与剪后微调（纯标准库，CPU-only 离线）。

这是 toy 权重上的构造实验，不是真实模型剪枝，不产生真实精度或加速结论；
输出 estimated: true、model_kind: "toy_weights"、not_real_model: true、sparsity_not_equal_speedup: true。
所有参数显式传入；缺字段/类型错误抛 ValueError（CLI 退 2）；
业务校验不通过（sparsity 越界、结构化行数不能整除）写入 failed（CLI 退 1）。
"""

from __future__ import annotations

import math
import random
from typing import Any

from stats_util import accuracy, cross_entropy, softmax

ASSUMPTIONS = [
    "toy 两层 MLP（tanh 隐层 + softmax 输出），w1（hidden × features）是被剪的层；合成簇数据，不是真实模型/文本",
    "重要性评分只用权重绝对值（toy 只用幅度；真实剪枝可用梯度/激活/二阶信息）",
    "非结构化剪枝置零单个权重；结构化剪枝按行 L2 范数从最小开始整行置零（隐层单元裁剪），同时置零该单元 b1 与 w2 列",
    "剪后微调只在原结构上更新权重，结构化剪枝的置零行与 b1/w2 列固定为 0；本章 toy 不实际减少前向维度，也不测速度；稀疏度不等于加速",
    "toy_metric 是构造测试集上的 argmax 准确率，不是真实模型精度",
]
UNVERIFIED = [
    "真实硬件/推理引擎上的稀疏加速效果（本章不做真机或加速结论）",
    "真实模型的结构化剪枝后的能力与恢复训练预算",
]


def _check_pos_int(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive int")
    return value


def _check_pos_float(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or float(value) <= 0:
        raise ValueError(f"{name} must be a positive number")
    return float(value)


def _make_dataset(cfg: dict[str, Any]) -> tuple[list[list[float]], list[int], list[list[float]], list[int]]:
    k = cfg["num_classes"]
    d = cfg["num_features"]
    n_train = _check_pos_int(cfg["n_train"], "n_train")
    n_test = _check_pos_int(cfg["n_test"], "n_test")
    seed = cfg["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an int")
    spread = _check_pos_float(cfg["cluster_spread"], "cluster_spread")
    rng = random.Random(seed)
    centers = [[rng.uniform(-1.8, 1.8) for _ in range(d)] for _ in range(k)]

    def sample(n: int) -> tuple[list[list[float]], list[int]]:
        xs: list[list[float]] = []
        ys: list[int] = []
        for i in range(n):
            y = i % k
            xs.append([centers[y][j] + rng.gauss(0.0, spread) for j in range(d)])
            ys.append(y)
        return xs, ys

    x_tr, y_tr = sample(n_train)
    x_te, y_te = sample(n_test)
    return x_tr, y_tr, x_te, y_te


class PrunableMLP:
    """toy 两层 MLP，w1 为待剪层；mask 控制 w1 中哪些位置被固定为 0。"""

    def __init__(self, d: int, h: int, k: int, rng: random.Random) -> None:
        self.d = d
        self.h = h
        self.k = k
        s1 = math.sqrt(1.0 / d)
        s2 = math.sqrt(1.0 / h)
        self.w1 = [[rng.uniform(-s1, s1) for _ in range(d)] for _ in range(h)]
        self.b1 = [0.0] * h
        self.w2 = [[rng.uniform(-s2, s2) for _ in range(h)] for _ in range(k)]
        self.b2 = [0.0] * k
        self.hidden: list[list[float]] = []

    def forward(self, xs: list[list[float]]) -> list[list[float]]:
        self.hidden = []
        out: list[list[float]] = []
        for x in xs:
            hs = [math.tanh(self.b1[j] + sum(self.w1[j][t] * x[t] for t in range(self.d))) for j in range(self.h)]
            self.hidden.append(hs)
            out.append([self.b2[c] + sum(self.w2[c][j] * hs[j] for j in range(self.h)) for c in range(self.k)])
        return out

    def train_steps(
        self,
        xs: list[list[float]],
        ys: list[int],
        steps: int,
        lr: float,
        mask: list[list[bool]] | None = None,
        frozen_hidden: set[int] | None = None,
    ) -> None:
        """全批量梯度下降；mask[j][t] 为 False 时 w1[j][t] 固定；frozen_hidden 中的隐层单元整行固定（不更新 b1 与 w2 列）。"""
        n = len(xs)
        for _ in range(steps):
            logits = self.forward(xs)
            for i in range(n):
                hs = self.hidden[i]
                p = softmax(logits[i])
                dz = [p[c] - (1.0 if ys[i] == c else 0.0) for c in range(self.k)]
                dh = [0.0] * self.h
                for j in range(self.h):
                    acc = 0.0
                    for c in range(self.k):
                        acc += dz[c] * self.w2[c][j]
                    dh[j] = acc * (1.0 - hs[j] * hs[j])
                for c in range(self.k):
                    self.b2[c] -= lr * dz[c] / n
                    for j in range(self.h):
                        if frozen_hidden is not None and j in frozen_hidden:
                            continue
                        self.w2[c][j] -= lr * dz[c] * hs[j] / n
                x = xs[i]
                for j in range(self.h):
                    if frozen_hidden is not None and j in frozen_hidden:
                        continue
                    self.b1[j] -= lr * dh[j] / n
                    for t in range(self.d):
                        if mask is not None and not mask[j][t]:
                            continue
                        self.w1[j][t] -= lr * dh[j] * x[t] / n

    def accuracy(self, xs: list[list[float]], ys: list[int]) -> float:
        logits = self.forward(xs)
        return accuracy([softmax(z) for z in logits], ys)

    def eval_loss(self, xs: list[list[float]], ys: list[int]) -> float:
        logits = self.forward(xs)
        losses = []
        for z, y in zip(logits, ys):
            target = [1.0 if c == y else 0.0 for c in range(self.k)]
            losses.append(cross_entropy(target, softmax(z)))
        return sum(losses) / len(losses)


def _base_mask(h: int, d: int) -> list[list[bool]]:
    return [[True] * d for _ in range(h)]


def _prune_unstructured(model: PrunableMLP, sparsity: float) -> tuple[list[list[bool]], int, int]:
    """按 |w| 从小到大置零共 round(total × sparsity) 个权重。"""
    flat = [(abs(model.w1[j][t]), j, t) for j in range(model.h) for t in range(model.d)]
    total = model.h * model.d
    count = int(round(total * sparsity))
    flat.sort(key=lambda item: (item[0], item[1], item[2]))
    mask = _base_mask(model.h, model.d)
    for _, j, t in flat[:count]:
        mask[j][t] = False
        model.w1[j][t] = 0.0
    return mask, total - count, count


def _prune_structured(model: PrunableMLP, sparsity: float) -> tuple[list[list[bool]], int, int, set[int]]:
    """按行 L2 范数从小到大整行置零 round(h × sparsity) 行；同时置零该隐层的 b1 与 w2 列，冻结不参与微调。"""
    rows = model.h
    rows_to_prune = int(round(rows * sparsity))
    norms = [(math.sqrt(sum(v * v for v in model.w1[j])), j) for j in range(rows)]
    norms.sort(key=lambda item: (item[0], item[1]))
    mask = _base_mask(model.h, model.d)
    frozen: set[int] = set()
    for _, j in norms[:rows_to_prune]:
        mask[j] = [False] * model.d
        model.w1[j] = [0.0] * model.d
        model.b1[j] = 0.0
        for c in range(model.k):
            model.w2[c][j] = 0.0
        if j not in frozen:
            frozen.add(j)
    return mask, (rows - rows_to_prune) * model.d, rows_to_prune * model.d, frozen


def _validate(cfg: dict[str, Any]) -> tuple[str, float]:
    for key in (
        "num_classes",
        "num_features",
        "hidden_units",
        "n_train",
        "n_test",
        "seed",
        "steps",
        "finetune_steps",
        "lr",
        "scheme",
        "sparsity",
        "cluster_spread",
    ):
        if key not in cfg:
            raise ValueError(f"missing key: {key}")
    _check_pos_int(cfg["num_classes"], "num_classes")
    _check_pos_int(cfg["num_features"], "num_features")
    _check_pos_int(cfg["hidden_units"], "hidden_units")
    _check_pos_int(cfg["n_train"], "n_train")
    _check_pos_int(cfg["n_test"], "n_test")
    _check_pos_float(cfg["lr"], "lr")
    scheme = cfg["scheme"]
    if not isinstance(scheme, str):
        raise ValueError("scheme must be a string")
    if scheme not in ("unstructured", "structured"):
        raise ValueError("scheme must be 'unstructured' or 'structured'")
    sp = cfg["sparsity"]
    if isinstance(sp, bool) or not isinstance(sp, (int, float)):
        raise ValueError("sparsity must be a number")
    return scheme, float(sp)


def _run_once(cfg: dict[str, Any], scheme: str, sparsity: float, mask_kind: str) -> dict[str, Any]:
    d = cfg["num_features"]
    h = cfg["hidden_units"]
    k = cfg["num_classes"]
    x_tr, y_tr, x_te, y_te = _make_dataset(cfg)
    rng = random.Random(cfg["seed"] + 53)
    model = PrunableMLP(d, h, k, rng)
    model.train_steps(x_tr, y_tr, cfg["steps"], cfg["lr"])
    metric_before = model.accuracy(x_te, y_te)
    if mask_kind == "unstructured":
        mask, remaining, pruned = _prune_unstructured(model, sparsity)
        frozen: set[int] | None = None
    else:
        mask, remaining, pruned, frozen = _prune_structured(model, sparsity)
    metric_after_prune = model.accuracy(x_te, y_te)
    model.train_steps(x_tr, y_tr, cfg["finetune_steps"], cfg["lr"], mask=mask, frozen_hidden=frozen)
    metric_after_finetune = model.accuracy(x_te, y_te)
    keeps_zero = all(model.w1[j][t] == 0.0 for j in range(h) for t in range(d) if not mask[j][t])
    if mask_kind == "structured" and frozen:
        keeps_zero = keeps_zero and all(
            model.b1[j] == 0.0 and all(model.w2[c][j] == 0.0 for c in range(k)) for j in frozen
        )
    return {
        "scheme": scheme,
        "sparsity": sparsity,
        "pruned_count": pruned,
        "remaining_params": remaining,
        "total_w1_params": h * d,
        "remaining_ratio": remaining / (h * d),
        "toy_metric_before": metric_before,
        "toy_metric_after_prune": metric_after_prune,
        "toy_metric_after_finetune": metric_after_finetune,
        "finetune_keeps_pruned_zero": keeps_zero,
    }


def _fail_result(failed: list[str], scheme: str, sparsity: float) -> dict[str, Any]:
    return {
        "status": "fail",
        "failed": failed,
        "warnings": [],
        "estimated": True,
        "model_kind": "toy_weights",
        "not_real_model": True,
        "sparsity_not_equal_speedup": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "scheme": scheme,
        "sparsity": sparsity,
        "pruned_count": None,
        "remaining_params": None,
        "total_w1_params": None,
        "remaining_ratio": None,
        "toy_metric_before": None,
        "toy_metric_after_prune": None,
        "toy_metric_after_finetune": None,
        "finetune_keeps_pruned_zero": None,
        "variants": [],
    }


def _scheme_error(name: str, scheme: str, sparsity: float, h: int) -> str | None:
    if scheme not in ("unstructured", "structured"):
        return f"invalid_scheme:{name}:{scheme}"
    if sparsity < 0.0 or sparsity >= 1.0:
        return f"sparsity_out_of_range:{name}:{sparsity:g}"
    if scheme == "structured":
        raw = h * sparsity
        if abs(raw - round(raw)) > 1e-9:
            return f"structured_rows_not_integral:{name}:{h}*{sparsity:g}={raw:g}"
    return None


def run(cfg: dict[str, Any]) -> dict[str, Any]:
    scheme, sparsity = _validate(cfg)
    h = cfg["hidden_units"]
    failed: list[str] = []
    err = _scheme_error("main", scheme, sparsity, h)
    if err:
        failed.append(err)
    variants_spec = cfg.get("variants", []) or []
    for var in variants_spec:
        if not isinstance(var, dict):
            raise ValueError("variant must be an object")
        vs_name = var.get("name", "?")
        vs_scheme = var.get("scheme", scheme)
        vs_sp = var.get("sparsity", sparsity)
        if not isinstance(vs_scheme, str):
            raise ValueError(f"variant scheme must be string: {vs_name}")
        if isinstance(vs_sp, bool) or not isinstance(vs_sp, (int, float)):
            raise ValueError(f"variant sparsity must be number: {vs_name}")
        err = _scheme_error(str(vs_name), vs_scheme, float(vs_sp), h)
        if err:
            failed.append(err)
    if failed:
        return _fail_result(failed, scheme, sparsity)

    main_res = _run_once(cfg, scheme, sparsity, scheme)
    if not main_res["finetune_keeps_pruned_zero"]:
        failed.append("pruned_weights_not_kept_zero_after_finetune")
    variants = []
    for var in variants_spec:
        vs_name = var.get("name", "?")
        vs_scheme = var.get("scheme", scheme)
        vs_sp = float(var.get("sparsity", sparsity))
        res = _run_once(cfg, vs_scheme, vs_sp, vs_scheme)
        variants.append({"name": vs_name, **res})
    status = "fail" if failed else "ok"
    return {
        "status": status,
        "failed": failed,
        "warnings": [],
        "estimated": True,
        "model_kind": "toy_weights",
        "not_real_model": True,
        "sparsity_not_equal_speedup": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        **{k: main_res[k] for k in main_res},
        "variants": variants,
    }
