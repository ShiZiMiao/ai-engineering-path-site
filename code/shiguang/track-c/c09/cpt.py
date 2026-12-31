"""C9 继续预训练（CPT）机制演示：纯标准库 toy 计数模型（bigram + 显式衰减）。

本模块不是 transformer、不是真实模型效果：它只用一个字符级 bigram 计数模型演示
“只喂领域数据会让通用探针 loss 变差，混入通用回放可以缓解”的因果链。
所有 before/after/delta/forgetting_delta 都由夹具文本实算得出，不预置结果数字。
回放比例、步数、衰减、seed 全部显式给出、无静默默认；非法/缺参抛 ValueError。
"""

from __future__ import annotations

import json
import math
import random
from typing import Any

MODEL_KIND = "toy_counting_model"
NOT_TRANSFORMER = True
REQUIRED_CONFIG_KEYS = ("replay_ratio", "steps", "decay", "seed")
ROLES = ("general", "target_train", "target_heldout", "probe_heldout")


def load_corpus(path) -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            doc = json.loads(line)
            for key in ("doc_id", "role", "text"):
                if key not in doc:
                    raise ValueError(f"语料行缺少字段：{key}")
            if doc["role"] not in ROLES:
                raise ValueError(f"未知 role：{doc['role']}")
            docs.append(doc)
    counts = {role: sum(1 for d in docs if d["role"] == role) for role in ROLES}
    for role, n in counts.items():
        if n == 0:
            raise ValueError(f"语料缺少 role={role} 的文档")
    train_texts = {d["text"] for d in docs if d["role"] in ("general", "target_train")}
    heldout_texts = {d["text"] for d in docs if d["role"] in ("target_heldout", "probe_heldout")}
    overlap = train_texts & heldout_texts
    if overlap:
        raise ValueError(f"训练/回放文本与 held-out 文本重叠（{len(overlap)} 条）：held-out 必须独立于训练与回放")
    return docs


def validate_config(cfg: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cfg, dict):
        raise ValueError("配置必须是对象")
    for key in REQUIRED_CONFIG_KEYS:
        if key not in cfg:
            raise ValueError(f"配置缺少必填字段：{key}")
    replay = cfg["replay_ratio"]
    if not isinstance(replay, (int, float)) or isinstance(replay, bool) or not (0.0 <= replay < 1.0):
        raise ValueError(f"replay_ratio 必须在 [0,1) 内：{replay}")
    steps = cfg["steps"]
    if not isinstance(steps, int) or isinstance(steps, bool) or steps <= 0:
        raise ValueError(f"steps 必须为正整数：{steps}")
    decay = cfg["decay"]
    if not isinstance(decay, (int, float)) or isinstance(decay, bool) or not (0.0 < decay <= 1.0):
        raise ValueError(f"decay 必须在 (0,1] 内：{decay}")
    seed = cfg["seed"]
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f"seed 必须为整数：{seed}")
    return {"replay_ratio": float(replay), "steps": steps, "decay": float(decay), "seed": seed}


def _tokens(text: str) -> list[str]:
    return [ch for ch in text if not ch.isspace()]


class BigramCounter:
    """字符级 bigram 计数模型；Laplace 平滑，只用于演示机制。"""

    def __init__(self) -> None:
        self.bigrams: dict[tuple[str, str], float] = {}
        self.unigrams: dict[str, float] = {}
        self.vocab: set[str] = set()

    def add_text(self, text: str, weight: float = 1.0) -> None:
        toks = _tokens(text)
        for ch in toks:
            self.unigrams[ch] = self.unigrams.get(ch, 0.0) + weight
            self.vocab.add(ch)
        for a, b in zip(toks, toks[1:]):
            self.bigrams[(a, b)] = self.bigrams.get((a, b), 0.0) + weight

    def decay(self, factor: float) -> None:
        for key in list(self.bigrams):
            self.bigrams[key] *= factor
        for key in list(self.unigrams):
            self.unigrams[key] *= factor

    def loss(self, text: str) -> float:
        toks = _tokens(text)
        pairs = list(zip(toks, toks[1:]))
        if not pairs:
            raise ValueError("评估文本至少需要两个字符")
        v = max(len(self.vocab), 1)
        total = 0.0
        for a, b in pairs:
            denom = self.unigrams.get(a, 0.0)
            numer = self.bigrams.get((a, b), 0.0)
            nll = -math.log((numer + 1.0) / (denom + v))
            total += nll
        return total / len(pairs)


def run(corpus_path, cfg: dict[str, Any]) -> dict[str, Any]:
    params = validate_config(cfg)
    docs = load_corpus(corpus_path)
    by_role = {role: [d for d in docs if d["role"] == role] for role in ROLES}

    model = BigramCounter()
    for doc in by_role["general"]:
        model.add_text(doc["text"])

    before_target = _mean_loss(model, by_role["target_heldout"])
    before_probe = _mean_loss(model, by_role["probe_heldout"])

    rng = random.Random(params["seed"])
    general_pool = by_role["general"]
    target_pool = by_role["target_train"]
    for _ in range(params["steps"]):
        model.decay(params["decay"])
        if rng.random() < params["replay_ratio"]:
            doc = rng.choice(general_pool)
        else:
            doc = rng.choice(target_pool)
        model.add_text(doc["text"])

    after_target = _mean_loss(model, by_role["target_heldout"])
    after_probe = _mean_loss(model, by_role["probe_heldout"])

    target_delta = after_target - before_target
    probe_delta = after_probe - before_probe
    return {
        "model_kind": MODEL_KIND,
        "not_transformer": NOT_TRANSFORMER,
        "model_note": "toy_counting_model：字符级 bigram 计数 + 显式衰减；只做机制演示，不是 transformer，不是真实模型效果",
        "config": params,
        "corpus_docs": {role: len(by_role[role]) for role in ROLES},
        "before": {"target_loss": round(before_target, 4), "probe_loss": round(before_probe, 4)},
        "after": {"target_loss": round(after_target, 4), "probe_loss": round(after_probe, 4)},
        "delta": {"target": round(target_delta, 4), "probe": round(probe_delta, 4)},
        "forgetting_delta": round(probe_delta, 4),
        "target_improved": target_delta < 0,
        "probe_degraded": probe_delta > 0,
        "assumptions": [
            "字符级 bigram 计数 + Laplace 平滑（+1），评估指标是平均负对数似然（toy loss，不是真实语言模型困惑度）",
            "基座在 general 角色文本上训练一次；CPT 每步先对所有计数乘 decay，再按 replay_ratio 抽一条 general 文档或一条 target_train 文档加入",
            "回放比例 replay_ratio 是抽到 general 文档的概率；seed 固定抽样序列，同参数可复现",
            "forgetting_delta = after.probe_loss − before.probe_loss；正值表示通用探针 loss 变差（机制意义上的遗忘）",
        ],
        "unverified": [
            "未训练任何真实 transformer 或语言模型；无 GPU、无外部模型、无 API",
            "loss 数值只反映夹具文本与 toy 计数机制，不代表真实 CPT 效果或任何真实语料",
        ],
        "status": "ok",
    }


def _mean_loss(model: BigramCounter, docs: list[dict[str, Any]]) -> float:
    losses = [model.loss(d["text"]) for d in docs]
    return sum(losses) / len(losses)
