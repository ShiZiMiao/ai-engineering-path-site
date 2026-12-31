"""C13 toy 蒸馏实验：toy softmax 分类器上的硬标签 vs KD（纯标准库，CPU-only 离线）。

这是 toy softmax 分类器的构造实验，不是真实语言模型、不是真实蒸馏效果；
输出 estimated: true、model_kind: "toy_softmax_classifier"、not_real_model: true。
所有参数（类别数、样本数、特征维数、教师/学生隐藏单元、seed、步数、学习率、temperature、alpha）显式传入；
缺字段/类型错误抛 ValueError（CLI 退 2）；业务校验不通过（T≤0、α 越界、学生容量>教师）写入 failed（CLI 退 1）。
"""

from __future__ import annotations

import math
import random
from typing import Any

from stats_util import accuracy, cross_entropy, softmax

ASSUMPTIONS = [
    "toy softmax 分类器（两层 MLP），输入为构造的合成簇数据，不是真实文本/图像/语言模型",
    "softmax 温度 T 与 KD 权重 alpha 由夹具显式给出；KD 损失 = alpha*T^2*CE(教师软分布, 学生软分布) + (1-alpha)*CE(硬标签, 学生硬分布)",
    "学生硬标签基线使用同一学生结构与同一步数/学习率，只把损失换成 CE(硬标签, 学生硬分布)",
    "准确率与损失只在构造的 held-out 测试集上按 argmax/交叉熵计算，不代表真实模型能力",
]
UNVERIFIED = [
    "真实 LLM 的蒸馏效果、容量规模与训练预算",
    "真实教师输出的质量、许可与噪声",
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
    """构造合成簇数据：每类一个簇中心，按类内方差采样高斯噪声。"""
    k = cfg["num_classes"]
    d = cfg["num_features"]
    n_train = _check_pos_int(cfg["n_train"], "n_train")
    n_test = _check_pos_int(cfg["n_test"], "n_test")
    seed = cfg["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an int")
    spread = _check_pos_float(cfg["cluster_spread"], "cluster_spread")
    rng = random.Random(seed)
    centers = [[rng.uniform(-2.0, 2.0) for _ in range(d)] for _ in range(k)]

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


class ToyMLP:
    """两层 toy MLP：输入 d → tanh 隐藏层 h → K 类 logits；纯标准库、参数显式 seed。"""

    def __init__(self, d: int, h: int, k: int, rng: random.Random) -> None:
        self.d = d
        self.h = h
        self.k = k
        scale1 = math.sqrt(1.0 / d)
        scale2 = math.sqrt(1.0 / h)
        self.w1 = [[rng.uniform(-scale1, scale1) for _ in range(d)] for _ in range(h)]
        self.b1 = [0.0] * h
        self.w2 = [[rng.uniform(-scale2, scale2) for _ in range(h)] for _ in range(k)]
        self.b2 = [0.0] * k
        self.hidden: list[list[float]] = []

    def forward(self, xs: list[list[float]]) -> list[list[float]]:
        """前向并缓存 hidden；返回 logits。"""
        self.hidden = []
        out: list[list[float]] = []
        for x in xs:
            hs = [math.tanh(self.b1[j] + sum(self.w1[j][t] * x[t] for t in range(self.d))) for j in range(self.h)]
            self.hidden.append(hs)
            out.append([self.b2[c] + sum(self.w2[c][j] * hs[j] for j in range(self.h)) for c in range(self.k)])
        return out

    def step(self, xs: list[list[float]], dz_all: list[list[float]], lr: float) -> None:
        """一步全批量梯度下降；dz_all 是 loss 对 logits 的梯度。"""
        n = len(xs)
        for i in range(n):
            hs = self.hidden[i]
            dz = dz_all[i]
            # 先用旧 w2 算隐层梯度，再更新参数
            dh = [0.0] * self.h
            for j in range(self.h):
                acc = 0.0
                for c in range(self.k):
                    acc += dz[c] * self.w2[c][j]
                dh[j] = acc * (1.0 - hs[j] * hs[j])
            for c in range(self.k):
                self.b2[c] -= lr * dz[c] / n
                for j in range(self.h):
                    self.w2[c][j] -= lr * dz[c] * hs[j] / n
            x = xs[i]
            for j in range(self.h):
                self.b1[j] -= lr * dh[j] / n
                for t in range(self.d):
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

    def eval_kd_loss(
        self,
        xs: list[list[float]],
        ys: list[int],
        teacher_logits: list[list[float]],
        temperature: float,
        alpha: float,
    ) -> float:
        """按定义计算 KD 损失：alpha*T^2*CE(教师软分布, 学生软分布) + (1-alpha)*CE(硬标签, 学生硬分布)。"""
        logits = self.forward(xs)
        losses = []
        for z_s, z_t, y in zip(logits, teacher_logits, ys):
            student_soft = softmax(z_s, temperature)
            teacher_soft = softmax(z_t, temperature)
            soft_term = cross_entropy(teacher_soft, student_soft)
            target = [1.0 if c == y else 0.0 for c in range(self.k)]
            hard_term = cross_entropy(target, softmax(z_s))
            losses.append(alpha * (temperature**2) * soft_term + (1.0 - alpha) * hard_term)
        return sum(losses) / len(losses)


def _train_teacher(xs: list[list[float]], ys: list[int], cfg: dict[str, Any]) -> ToyMLP:
    rng = random.Random(cfg["seed"] + 17)
    k = cfg["num_classes"]
    teacher = ToyMLP(len(xs[0]), cfg["teacher_hidden"], k, rng)
    steps = _check_pos_int(cfg["teacher_steps"], "teacher_steps")
    lr = _check_pos_float(cfg["teacher_lr"], "teacher_lr")
    for _ in range(steps):
        logits = teacher.forward(xs)
        dz = []
        for z, y in zip(logits, ys):
            p = softmax(z)
            dz.append([p[c] - (1.0 if c == y else 0.0) for c in range(k)])
        teacher.step(xs, dz, lr)
    return teacher


def _train_student(
    xs: list[list[float]],
    ys: list[int],
    teacher_logits: list[list[float]],
    cfg: dict[str, Any],
    use_kd: bool,
    temperature: float,
    alpha: float,
) -> ToyMLP:
    """学生训练：硬标签 CE 或 KD 损失（α·T²·CE 软 + (1−α)·CE 硬）；返回训练后学生。"""
    rng = random.Random(cfg["seed"] + 31)
    k = cfg["num_classes"]
    student = ToyMLP(len(xs[0]), cfg["student_hidden"], k, rng)
    steps = _check_pos_int(cfg["student_steps"], "student_steps")
    lr = _check_pos_float(cfg["student_lr"], "student_lr")
    a = float(alpha)
    for _ in range(steps):
        logits_s = student.forward(xs)
        dz = []
        for z_s, z_t, y in zip(logits_s, teacher_logits, ys):
            p_s = softmax(z_s)
            if use_kd and a > 0.0:
                q = softmax(z_s, temperature)
                p = softmax(z_t, temperature)
            row = []
            for c in range(k):
                hard = p_s[c] - (1.0 if c == y else 0.0)
                soft = temperature * (q[c] - p[c]) if (use_kd and a > 0.0) else 0.0
                row.append((1.0 - a) * hard + a * soft)
            dz.append(row)
        student.step(xs, dz, lr)
    return student


def _validate(cfg: dict[str, Any]) -> None:
    for key in (
        "num_classes",
        "num_features",
        "n_train",
        "n_test",
        "seed",
        "teacher_hidden",
        "student_hidden",
        "teacher_steps",
        "teacher_lr",
        "student_steps",
        "student_lr",
        "temperature",
        "alpha",
        "cluster_spread",
    ):
        if key not in cfg:
            raise ValueError(f"missing key: {key}")
    _check_pos_int(cfg["num_classes"], "num_classes")
    _check_pos_int(cfg["num_features"], "num_features")
    _check_pos_int(cfg["teacher_hidden"], "teacher_hidden")
    _check_pos_int(cfg["student_hidden"], "student_hidden")
    for key in ("temperature", "alpha"):
        if isinstance(cfg[key], bool) or not isinstance(cfg[key], (int, float)):
            raise ValueError(f"{key} must be a number")


def _fail_result(failed: list[str], temperature: float, alpha: float, class_count: int) -> dict[str, Any]:
    return {
        "status": "fail",
        "failed": failed,
        "warnings": [],
        "estimated": True,
        "model_kind": "toy_softmax_classifier",
        "not_real_model": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "teacher_accuracy": None,
        "student_hard_accuracy": None,
        "student_kd_accuracy": None,
        "kd_minus_hard": None,
        "student_hard_loss": None,
        "student_kd_loss": None,
        "temperature": temperature,
        "alpha": alpha,
        "teacher_soft_entropy": None,
        "class_count": class_count,
        "variants": [],
    }


def run(cfg: dict[str, Any]) -> dict[str, Any]:
    """入口：按显式配置跑硬标签 vs KD 对照；返回结构化结果。"""
    _validate(cfg)
    temperature = float(cfg["temperature"])
    alpha = float(cfg["alpha"])
    th = cfg["teacher_hidden"]
    sh = cfg["student_hidden"]
    failed: list[str] = []
    if temperature <= 0.0:
        failed.append(f"temperature_non_positive:{temperature:g}")
    if alpha < 0.0 or alpha > 1.0:
        failed.append(f"alpha_out_of_range:{alpha:g}")
    if sh > th:
        failed.append(f"student_capacity_gt_teacher:{sh}>{th}")
    for var in cfg.get("variants", []) or []:
        vt = var.get("temperature", temperature)
        va = var.get("alpha", alpha)
        if isinstance(vt, bool) or not isinstance(vt, (int, float)) or float(vt) <= 0:
            failed.append(f"invalid_variant_temperature:{var.get('name', '?')}")
        if isinstance(va, bool) or not isinstance(va, (int, float)) or float(va) < 0.0 or float(va) > 1.0:
            failed.append(f"invalid_variant_alpha:{var.get('name', '?')}")
    if failed:
        return _fail_result(failed, temperature, alpha, cfg["num_classes"])

    x_tr, y_tr, x_te, y_te = _make_dataset(cfg)
    teacher = _train_teacher(x_tr, y_tr, cfg)
    teacher_logits_tr = teacher.forward(x_tr)
    teacher_acc = teacher.accuracy(x_te, y_te)
    teacher_soft_entropy = 0.0
    for z in teacher_logits_tr:
        p = softmax(z)
        teacher_soft_entropy += -sum(q * math.log(max(q, 1e-12)) for q in p)
    teacher_soft_entropy /= len(teacher_logits_tr)

    hard_student = _train_student(x_tr, y_tr, teacher_logits_tr, cfg, False, 1.0, 0.0)
    kd_student = _train_student(x_tr, y_tr, teacher_logits_tr, cfg, True, temperature, alpha)
    hard_acc = hard_student.accuracy(x_te, y_te)
    kd_acc = kd_student.accuracy(x_te, y_te)
    teacher_logits_te = teacher.forward(x_te)

    variants = []
    for var in cfg.get("variants", []) or []:
        vt = float(var.get("temperature", temperature))
        va = float(var.get("alpha", alpha))
        v_student = _train_student(x_tr, y_tr, teacher_logits_tr, cfg, True, vt, va)
        variants.append(
            {
                "name": var.get("name", f"T{vt:g}_a{va:g}"),
                "temperature": vt,
                "alpha": va,
                "student_kd_accuracy": v_student.accuracy(x_te, y_te),
                "student_kd_loss": v_student.eval_kd_loss(x_te, y_te, teacher_logits_te, vt, va),
                "soft_entropy_at_T": _soft_entropy(teacher_logits_tr, vt),
            }
        )

    return {
        "status": "ok",
        "failed": [],
        "warnings": [],
        "estimated": True,
        "model_kind": "toy_softmax_classifier",
        "not_real_model": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "teacher_accuracy": teacher_acc,
        "student_hard_accuracy": hard_acc,
        "student_kd_accuracy": kd_acc,
        "kd_minus_hard": kd_acc - hard_acc,
        "student_hard_loss": hard_student.eval_loss(x_te, y_te),
        "student_kd_loss": kd_student.eval_kd_loss(x_te, y_te, teacher_logits_te, temperature, alpha),
        "temperature": temperature,
        "alpha": alpha,
        "teacher_soft_entropy": teacher_soft_entropy,
        "class_count": cfg["num_classes"],
        "variants": variants,
    }


def _soft_entropy(logits: list[list[float]], temperature: float) -> float:
    """教师 logits 在温度 T 下的平均熵（先除以 T 再 softmax）。"""
    total = 0.0
    for z in logits:
        p = softmax(z, temperature)
        total += -sum(q * math.log(max(q, 1e-12)) for q in p)
    return total / len(logits)
