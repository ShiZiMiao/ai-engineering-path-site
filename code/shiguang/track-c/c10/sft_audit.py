"""C10 SFT 数据质检、混合占比与 toy 过拟合判读。

纯标准库、CPU-only、离线；不导入训练框架、不训练真实模型。
toy 模型是“记忆 + 字符 bigram”的教学模型（model_kind=toy_memorization_model、not_transformer=true），
只做机制演示，不是 transformer，不是真实模型效果；所有指标由夹具文本实算，不预置结果数字。
夹具是测试夹具，不是数据集；所有参数显式传入、无静默默认。
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from typing import Any

MODEL_KIND = "toy_memorization_model"
NOT_TRANSFORMER = True
TASKS = ("title_rewrite", "selling_points", "desc_compress", "tone_rewrite")
PREFIX = {
    "title_rewrite": "标题：",
    "selling_points": "卖点：",
    "desc_compress": "描述：",
    "tone_rewrite": "改写：",
}
SPLITS = ("train", "val", "test")
SCOPES = ("seen", "test_only")
REQUIRED_CONFIG_KEYS = (
    "min_text_len",
    "near_dup_threshold",
    "epochs",
    "sample_ratio",
    "seed",
    "mix_weights",
    "early_stop_gap",
)
PII_MARKERS = ("[PII]", "138****", "手机号")


def _check_records(records: Any) -> list[dict[str, Any]]:
    if not isinstance(records, list) or not records:
        raise ValueError("records 必须是非空列表")
    required = (
        "record_id",
        "item_id",
        "task_type",
        "template_id",
        "template_scope",
        "split",
        "instruction",
        "input",
        "response",
    )
    for rec in records:
        if not isinstance(rec, dict):
            raise ValueError("record 必须是对象")
        for key in required:
            if key not in rec:
                raise ValueError(f"record 缺少字段：{key}")
        if rec["task_type"] not in TASKS:
            raise ValueError(f"未知 task_type：{rec['task_type']}")
        if rec["split"] not in SPLITS:
            raise ValueError(f"未知 split：{rec['split']}")
        if rec["template_scope"] not in SCOPES:
            raise ValueError(f"未知 template_scope：{rec['template_scope']}")
    return records


def load_records(path) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            records.append(json.loads(line))
    return _check_records(records)


def validate_config(cfg: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(cfg, dict):
        raise ValueError("配置必须是对象")
    for key in REQUIRED_CONFIG_KEYS:
        if key not in cfg:
            raise ValueError(f"配置缺少必填字段：{key}")
    min_len = cfg["min_text_len"]
    if not isinstance(min_len, int) or isinstance(min_len, bool) or min_len <= 0:
        raise ValueError(f"min_text_len 必须为正整数：{min_len}")
    threshold = cfg["near_dup_threshold"]
    if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not (0.0 < threshold <= 1.0):
        raise ValueError(f"near_dup_threshold 必须在 (0,1] 内：{threshold}")
    epochs = cfg["epochs"]
    if not isinstance(epochs, int) or isinstance(epochs, bool) or epochs <= 0:
        raise ValueError(f"epochs 必须为正整数：{epochs}")
    ratio = cfg["sample_ratio"]
    if not isinstance(ratio, (int, float)) or isinstance(ratio, bool) or not (0.0 < ratio <= 1.0):
        raise ValueError(f"sample_ratio 必须在 (0,1] 内：{ratio}")
    seed = cfg["seed"]
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise ValueError(f"seed 必须为整数：{seed}")
    mix = cfg["mix_weights"]
    if not isinstance(mix, dict) or not mix:
        raise ValueError("mix_weights 必须是非空对象")
    mix_weights: dict[str, float] = {}
    for task, weight in mix.items():
        if task not in TASKS:
            raise ValueError(f"mix_weights 含未知 task_type：{task}")
        if not isinstance(weight, (int, float)) or isinstance(weight, bool) or not math.isfinite(weight) or weight <= 0:
            raise ValueError(f"mix_weights.{task} 必须为正数：{weight}")
        mix_weights[task] = float(weight)
    gap = cfg["early_stop_gap"]
    if not isinstance(gap, (int, float)) or isinstance(gap, bool) or not (0.0 < gap <= 1.0):
        raise ValueError(f"early_stop_gap 必须在 (0,1] 内：{gap}")
    return {
        "min_text_len": min_len,
        "near_dup_threshold": float(threshold),
        "epochs": epochs,
        "sample_ratio": float(ratio),
        "seed": seed,
        "mix_weights": mix_weights,
        "early_stop_gap": float(gap),
    }


def _bigrams(text: str) -> set[tuple[str, str]]:
    chars = [ch for ch in text if not ch.isspace()]
    return set(zip(chars, chars[1:]))


def _jaccard(a: set[tuple[str, str]], b: set[tuple[str, str]]) -> float:
    if not a and not b:
        return 1.0
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def audit_quality(records: list[dict[str, Any]], cfg: dict[str, Any]) -> dict[str, Any]:
    """返回质检 failed 列表与检查项；失败项标在 failed 中，不修改记录。"""
    failed: list[str] = []
    seen_exact: dict[tuple[str, str, str], str] = {}
    seen_bigrams: list[tuple[str, set[tuple[str, str]]]] = []
    seen_template_train: set[str] = set()
    item_splits: dict[str, set[str]] = {}
    min_len = cfg["min_text_len"]
    threshold = cfg["near_dup_threshold"]

    for rec in records:
        rid = rec["record_id"]
        text_fields = [rec["instruction"], rec["input"], rec["response"]]
        short = any(not isinstance(t, str) or len(t.strip()) < min_len for t in text_fields)
        if short:
            failed.append(f"empty_or_short:{rid}")
            continue
        key = (rec["instruction"], rec["input"], rec["response"])
        if key in seen_exact:
            failed.append(f"exact_duplicate:{rid}")
        else:
            seen_exact[key] = rid
        grams = _bigrams(rec["response"])
        if any(_jaccard(grams, g) >= threshold for _, g in seen_bigrams):
            failed.append(f"near_duplicate:{rid}")
        seen_bigrams.append((rid, grams))
        expected = PREFIX[rec["task_type"]]
        if not rec["response"].startswith(expected):
            failed.append(f"instruction_response_mismatch:{rid}")
        joined = rec["instruction"] + rec["input"] + rec["response"]
        if any(marker in joined for marker in PII_MARKERS):
            failed.append(f"pii_placeholder:{rid}")
        item_splits.setdefault(rec["item_id"], set()).add(rec["split"])
        if rec["template_scope"] == "test_only" and rec["split"] in ("train", "val"):
            failed.append(f"template_leak:{rid}")
        if rec["split"] == "train":
            seen_template_train.add(rec["template_id"])

    for item_id, splits in sorted(item_splits.items()):
        if len(splits) > 1:
            failed.append(f"split_leak:{item_id}")

    weight_sum = sum(cfg["mix_weights"].values())
    if abs(weight_sum - 1.0) > 1e-6:
        failed.append("mix_weights_not_normalized")

    return {
        "checks": [
            "empty_or_short",
            "exact_duplicate",
            "near_duplicate",
            "instruction_response_mismatch",
            "pii_placeholder",
            "template_leak",
            "split_leak",
            "mix_weights_not_normalized",
        ],
        "failed": sorted(set(failed)),
        "seen_template_ids_train": sorted(seen_template_train),
    }


def mixture_summary(records: list[dict[str, Any]], cfg: dict[str, Any]) -> dict[str, Any]:
    """按任务统计实际占比并与配置权重对照；按 test 模板见过/未见过统计。"""
    valid = [
        rec
        for rec in records
        if isinstance(rec.get("response"), str) and len(rec["response"].strip()) >= cfg["min_text_len"]
    ]
    task_counts = Counter(rec["task_type"] for rec in valid)
    total = sum(task_counts.values())
    actual = {task: round(task_counts.get(task, 0) / total, 4) if total else 0.0 for task in TASKS}
    configured = {task: round(cfg["mix_weights"].get(task, 0.0), 4) for task in TASKS}
    deviation = {task: round(abs(actual[task] - configured[task]), 4) for task in TASKS}
    test_seen = sum(1 for rec in valid if rec["split"] == "test" and rec["template_scope"] == "seen")
    test_unseen = sum(1 for rec in valid if rec["split"] == "test" and rec["template_scope"] == "test_only")
    template_counts = Counter(rec["template_id"] for rec in valid)
    return {
        "configured_weights": configured,
        "actual_shares": actual,
        "weight_deviation": deviation,
        "template_counts": dict(sorted(template_counts.items())),
        "test_template_split": {"seen": test_seen, "test_only": test_unseen},
    }


def _next_char(prev: str, bigrams: Counter[tuple[str, str]]) -> str:
    """给定前一个字符，按出现次数最多的后继续写（并列取字典序最小）；没有记录返回 <unk>。"""
    candidates = [(count, b) for (a, b), count in bigrams.items() if a == prev]
    if not candidates:
        return "<unk>"
    best_count = max(c for c, _ in candidates)
    return min(b for c, b in candidates if c == best_count)


def predict_with_bigrams(
    memory: dict[tuple[str, str], str],
    bigrams: Counter[tuple[str, str]],
    vocab: set[str],
    rec: dict[str, Any],
) -> tuple[str, bool]:
    """先查记忆；未命中时按字符 bigram 贪心续写（长度等于参考长度）。"""
    del vocab
    key = (rec["instruction"], rec["input"])
    if key in memory:
        return memory[key], True
    chars = [ch for ch in rec["response"] if not ch.isspace()]
    if not chars:
        return "", False
    out = [chars[0]]
    for _ in range(len(chars) - 1):
        out.append(_next_char(out[-1], bigrams))
    return "".join(out), False


def char_accuracy(pred: str, ref: str) -> float:
    ref_chars = [ch for ch in ref if not ch.isspace()]
    pred_chars = [ch for ch in pred if not ch.isspace()]
    if not ref_chars:
        return 0.0
    n = min(len(ref_chars), len(pred_chars))
    matched = sum(1 for i in range(n) if ref_chars[i] == pred_chars[i])
    return matched / len(ref_chars)


def run(records_path_or_list: Any, cfg: dict[str, Any]) -> dict[str, Any]:
    """质量审计 + 混合检查 + toy 记忆模型过拟合判读（带 epoch 轨迹）。"""
    params = validate_config(cfg)
    if isinstance(records_path_or_list, (str,)):
        records = load_records(records_path_or_list)
    elif isinstance(records_path_or_list, list):
        records = _check_records(records_path_or_list)
    else:
        records = load_records(records_path_or_list)

    quality = audit_quality(records, params)
    mixture = mixture_summary(records, params)

    train = [rec for rec in records if rec["split"] == "train"]
    val = [rec for rec in records if rec["split"] == "val"]
    test = [rec for rec in records if rec["split"] == "test"]
    if not train or not val or not test:
        raise ValueError("records 必须同时包含 train/val/test 三个切分")

    rng = random.Random(params["seed"])
    memory: dict[tuple[str, str], str] = {}
    bigrams: Counter[tuple[str, str]] = Counter()
    vocab: set[str] = set()

    def observe(rec: dict[str, Any]) -> None:
        key = (rec["instruction"], rec["input"])
        memory[key] = rec["response"]
        chars = [ch for ch in rec["response"] if not ch.isspace()]
        for ch in chars:
            vocab.add(ch)
        for a, b in zip(chars, chars[1:]):
            bigrams[(a, b)] += 1

    def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
        if not rows:
            return {"n": 0, "exact_match_rate": 0.0, "memorized_rate": 0.0, "avg_char_accuracy": 0.0}
        exact = 0
        memorized = 0
        acc_sum = 0.0
        for rec in rows:
            pred, seen = predict_with_bigrams(memory, bigrams, vocab, rec)
            if seen:
                memorized += 1
            if pred == rec["response"]:
                exact += 1
            acc_sum += char_accuracy(pred, rec["response"])
        n = len(rows)
        return {
            "n": n,
            "exact_match_rate": round(exact / n, 4),
            "memorized_rate": round(memorized / n, 4),
            "avg_char_accuracy": round(acc_sum / n, 4),
        }

    history: list[dict[str, Any]] = []
    per_epoch = max(1, int(round(len(train) * params["sample_ratio"])))
    for epoch in range(1, params["epochs"] + 1):
        for _ in range(per_epoch):
            observe(rng.choice(train))
        m_train = metrics(train)
        history.append(
            {
                "epoch": epoch,
                "train_exact_match_rate": m_train["exact_match_rate"],
                "train_memorized_rate": m_train["memorized_rate"],
            }
        )

    train_m = metrics(train)
    val_m = metrics(val)
    test_m = metrics(test)
    gap = round(train_m["exact_match_rate"] - val_m["exact_match_rate"], 4)

    def by_task(rows: list[dict[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for task in TASKS:
            subset = [r for r in rows if r["task_type"] == task]
            if subset:
                out[task] = metrics(subset)
        return out

    def by_scope(rows: list[dict[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for scope in SCOPES:
            subset = [r for r in rows if r["template_scope"] == scope]
            if subset:
                out[scope] = metrics(subset)
        return out

    failed = list(quality["failed"])
    overfit = {
        "train_exact_match_rate": train_m["exact_match_rate"],
        "val_exact_match_rate": val_m["exact_match_rate"],
        "gap": gap,
        "early_stop_gap": params["early_stop_gap"],
        "early_stop_triggered": gap > params["early_stop_gap"],
        "judgement": "train 记忆覆盖率高于 val/test 且 gap 超阈值：出现过拟合迹象，应早停或加数据"
        if gap > params["early_stop_gap"]
        else "gap 未超阈值：本 toy 设置下未触发早停（不代表真实模型不过拟合）",
    }
    return {
        "status": "fail" if failed else "ok",
        "failed": sorted(set(failed)),
        "warnings": [],
        "quality": quality,
        "mixture": mixture,
        "model_kind": MODEL_KIND,
        "not_transformer": NOT_TRANSFORMER,
        "model_note": "toy 记忆 + 字符 bigram 模型：只做机制演示，不是 transformer，不是真实模型效果",
        "config": params,
        "metrics": {
            "train": train_m,
            "val": val_m,
            "test": test_m,
            "gap_train_val": gap,
            "by_task": {"train": by_task(train), "val": by_task(val), "test": by_task(test)},
            "by_template_scope_test": by_scope(test),
        },
        "history": history,
        "overfit": overfit,
        "assumptions": [
            "质检规则：空/短（任一文本字段长度 < min_text_len）、精确重复、近重复（字符 bigram Jaccard ≥ near_dup_threshold）、"
            "指令-回答前缀错配、PII 占位标记、test_only 模板出现在 train/val、同一 item_id 跨切分、混合权重和不为 1",
            "混合占比按任务统计实际份额并与 mix_weights 对照；test 模板按 template_scope 分 seen 与 test_only 报告",
            "toy 模型每个 epoch 从 train 随机抽 sample_ratio×train 条（可重复）写入记忆并累计字符 bigram；"
            "预测时先查 (instruction,input) 记忆键，未命中按 bigram 贪心续写",
            "exact_match_rate = 预测与参考完全一致的占比；memorized_rate = 命中记忆的占比；avg_char_accuracy = 字符位置准确率",
            "gap_train_val = train_exact_match_rate − val_exact_match_rate；超过 early_stop_gap 判早停触发",
            "所有指标由夹具文本实算，同 seed 可复现；不预置任何结果数字",
        ],
        "unverified": [
            "未训练真实语言模型；toy 记忆模型不是 transformer，不代表真实 SFT 效果",
            "样本量很小（测试夹具），结论只说明机制，不支持真实数据质量或模型能力结论",
        ],
    }
