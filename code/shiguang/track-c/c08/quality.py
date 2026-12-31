"""C8 质量过滤与最小质量分类器（纯标准库）。

夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
阈值与训练 seed 必须显式传入，没有默认值。
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

FEATURES = (
    "char_len",
    "punct_ratio",
    "digit_ratio",
    "placeholder_flag",
    "repeated_char_ratio",
)

PLACEHOLDER_TOKENS = ("[手机号]", "[邮箱]", "[地址]", "[电话]")


def features_of(text: str) -> dict[str, float]:
    """规则特征：长度、标点占比、数字占比、占位符、单字符重复占比。"""
    n = max(len(text), 1)
    punct = sum(1 for ch in text if ch in "，。！？；：,.!?;:、")
    digits = sum(1 for ch in text if ch.isdigit())
    placeholder = 1.0 if any(tok in text for tok in PLACEHOLDER_TOKENS) else 0.0
    counts: dict[str, int] = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    repeated = sum(c for c in counts.values() if c > 1) / n
    return {
        "char_len": float(len(text)),
        "punct_ratio": punct / n,
        "digit_ratio": digits / n,
        "placeholder_flag": placeholder,
        "repeated_char_ratio": repeated,
    }


def rule_filter(text: str, min_len: int, max_punct_ratio: float) -> list[str]:
    """规则过滤，返回命中的规则名列表；空列表表示通过。"""
    hits: list[str] = []
    if len(text) < min_len:
        hits.append("too_short")
    f = features_of(text)
    if f["punct_ratio"] > max_punct_ratio:
        hits.append("too_much_punctuation")
    if f["placeholder_flag"] > 0:
        hits.append("has_placeholder")
    return hits


class NaiveBayesQuality:
    """二分类 Naive Bayes（good=1 / bad=0），只依赖标准库。

    用法：fit(train_items, seed) → predict_proba(features)；特征先离散为 0/1 桶。
    """

    def __init__(self) -> None:
        self.counts: dict[int, dict[str, int]] = {0: {}, 1: {}}
        self.totals: dict[int, int] = {0: 0, 1: 0}
        self.class_counts: dict[int, int] = {0: 0, 1: 0}

    @staticmethod
    def _bucket(name: str, value: float) -> str:
        if name == "char_len":
            return f"{name}>{value >= 20}"
        if name in ("punct_ratio", "digit_ratio", "repeated_char_ratio"):
            return f"{name}>{value >= 0.2}"
        return f"{name}>{value >= 0.5}"

    def fit(self, items: list[dict[str, Any]], seed: int) -> None:
        rng = random.Random(seed)
        shuffled = list(items)
        rng.shuffle(shuffled)
        for item in shuffled:
            label = int(item["label"])
            if label not in (0, 1):
                raise ValueError("label 必须是 0 或 1")
            feats = features_of(str(item["text"]))
            self.class_counts[label] += 1
            for name, value in feats.items():
                key = self._bucket(name, value)
                self.counts[label][key] = self.counts[label].get(key, 0) + 1
                self.totals[label] += 1

    def predict_proba(self, text: str) -> float:
        """质量分（0–1，越大越像合格文本）：sigmoid(各特征对数似然比的平均值)。

        取平均而不是把 5 个特征似然比相加，避免分数聚到 0/1 附近；这样阈值在 0.2/0.5/0.8
        这类常见区间扫描时还能看出保留集合的变化。它是分类器打分，不是校准过的概率。
        """
        feats = features_of(text)
        scores: dict[int, float] = {}
        for label in (0, 1):
            logp = math.log((self.class_counts[label] + 1) / (sum(self.class_counts.values()) + 2))
            for name, value in feats.items():
                key = self._bucket(name, value)
                count = self.counts[label].get(key, 0)
                logp += math.log((count + 1) / (self.totals[label] + 2))
            scores[label] = logp
        diff = (scores[1] - scores[0]) / len(FEATURES)
        return 1.0 / (1.0 + math.exp(-max(min(diff, 60.0), -60.0)))


def load_quality_docs(path: Path) -> list[dict[str, Any]]:
    """读取 quality_docs.jsonl：每行 {doc_id, text}；标签另由 labels 文件给出。"""
    items: list[dict[str, Any]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"quality_docs 第 {line_no} 行 JSON 解析失败：{exc}") from exc
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("doc_id"), str)
            or not isinstance(item.get("text"), str)
        ):
            raise ValueError(f"quality_docs 第 {line_no} 行缺 doc_id 或 text")
        items.append({"doc_id": item["doc_id"], "text": item["text"]})
    if not items:
        raise ValueError("quality_docs 为空")
    return items


def load_labels(path: Path, docs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """读取 quality_labels.json：{labels: {doc_id: 0|1}}，返回带 label 的文档列表。"""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("labels"), dict):
        raise ValueError("labels 夹具必须是含 labels 对象的 JSON")
    mapping = data["labels"]
    known = {doc["doc_id"] for doc in docs}
    missing = [doc["doc_id"] for doc in docs if doc["doc_id"] not in mapping]
    if missing:
        raise ValueError(f"labels 缺少文档标签：{missing[:3]}")
    unknown = [key for key in mapping if key not in known]
    if unknown:
        raise ValueError(f"labels 引用了未知 doc_id：{unknown[:3]}")
    result = []
    for doc in docs:
        label = mapping[doc["doc_id"]]
        if label not in (0, 1):
            raise ValueError(f"{doc['doc_id']} 的 label 必须是 0 或 1")
        result.append({**doc, "label": int(label)})
    return result


def heldout_split(
    items: list[dict[str, Any]], seed: int, ratio: float = 0.3
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """固定 seed 打乱后按比例切出 held-out：打乱后的前段作 held-out，其余作训练集。"""
    rng = random.Random(seed)
    shuffled = list(items)
    rng.shuffle(shuffled)
    cut = max(1, int(round(len(shuffled) * ratio)))
    held = shuffled[:cut]
    train = shuffled[cut:]
    return train, held


def run(
    docs_path: Path,
    labels_path: Path,
    threshold: float,
    seed: int,
    min_len: int,
    max_punct_ratio: float,
    heldout_ratio: float = 0.3,
) -> dict[str, Any]:
    """规则过滤 + 最小分类器：固定 seed 划分 held-out，阈值显式。

    返回 confusion / precision / recall / keep_rate 与 classifier 元数据。
    """
    if not 0.0 < threshold < 1.0:
        raise ValueError("threshold 必须在 (0, 1) 之间")
    if min_len < 1:
        raise ValueError("min_len 必须是正整数")
    if not 0.0 <= max_punct_ratio <= 1.0:
        raise ValueError("max_punct_ratio 必须在 [0, 1] 之间")
    if not 0.0 < heldout_ratio < 0.5:
        raise ValueError("heldout_ratio 必须在 (0, 0.5) 之间")

    docs = load_quality_docs(docs_path)
    items = load_labels(labels_path, docs)
    train, held = heldout_split(items, seed, heldout_ratio)
    model = NaiveBayesQuality()
    model.fit(train, seed)
    # 规则过滤先拦明显低质；分类器只在剩余文档上打分，输出保留/丢弃
    tp = fp = tn = fn = 0
    kept = dropped = 0
    for item in held:
        pred_keep = (
            1
            if (
                not rule_filter(item["text"], min_len, max_punct_ratio)
                and model.predict_proba(item["text"]) >= threshold
            )
            else 0
        )
        truth = item["label"]
        if pred_keep and truth:
            tp += 1
        elif pred_keep and not truth:
            fp += 1
        elif not pred_keep and truth:
            fn += 1
        else:
            tn += 1
        kept += pred_keep
        dropped += 1 - pred_keep
    total = len(held)
    # 无保留（tp+fp=0）时 precision 记 0.0：没有保留就没有“保留里合格的比例”，不写成 1
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    heldout_scores = [
        {"doc_id": item["doc_id"], "label": item["label"], "score": round(model.predict_proba(item["text"]), 6)}
        for item in held
    ]
    return {
        "docs": len(items),
        "train": len(train),
        "heldout": total,
        "classified_rule_then_model": "rule_filter -> NaiveBayes(threshold)",
        "threshold": threshold,
        "rule_params": {"min_len": min_len, "max_punct_ratio": max_punct_ratio},
        "classifier": {
            "type": "naive_bayes_binary",
            "features": FEATURES,
            "seed": seed,
            "heldout_ratio": heldout_ratio,
            "split_method": "random.Random(seed).shuffle then slice held-out first",
        },
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        "precision": round(precision, 6),
        "recall": round(recall, 6),
        "keep_rate": round(kept / total, 6),
        "kept": kept,
        "dropped": dropped,
        "keep_rate_denominator": f"heldout={total}",
        "heldout_scores": heldout_scores,
        "warnings": [
            "样本为构造测试夹具，指标仅验证函数与阈值行为，不代表真实语料质量",
            "规则特征和分类器可能对领域/模板有偏；上线前需分来源/领域复核",
        ],
        "skipped": [],
        "status": "ok",
    }
