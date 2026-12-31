"""C1 数据测试：schema、许可/PII、split 不重叠、跨 split 精确/近重复、
污染检查、计数守恒。

输入是只读 P2 语料派生行（dict）；不修改源数据、不写业务读数。
状态只有 pass / fail / skip：没有外部评测集时污染检查返回 skip 并写明原因，
不能伪装成 pass。
"""

from __future__ import annotations

import hashlib
import math
import re
from typing import Any

REQUIRED_FIELDS = (
    "doc_id",
    "source",
    "license",
    "category",
    "condition",
    "selling_points",
    "title",
    "description",
    "raw_text",
)
ALLOWED_LICENSES = ("synthetic-a", "synthetic-b")
PII_MARKERS = ("[手机号]", "[微信号]", "身份证", "银行卡", "个人电话")
DEFAULT_NEAR_THRESHOLD = 0.9
DEFAULT_SHINGLE_K = 5
DEFAULT_CONTAMINATION_THRESHOLD = 0.7


def _status(ok: bool, reasons: list[str] | None = None) -> dict[str, Any]:
    return {"status": "pass" if ok else "fail", "reasons": reasons or []}


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _shingles(text: str, k: int = DEFAULT_SHINGLE_K) -> set[str]:
    compact = re.sub(r"\s+", "", text or "")
    if not compact:
        return set()
    if len(compact) < k:
        return {compact}
    return {compact[i : i + k] for i in range(len(compact) - k + 1)}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def check_schema(rows: list[dict[str, Any]]) -> dict[str, Any]:
    missing: list[str] = []
    empty_ids: list[int] = []
    for index, row in enumerate(rows):
        for field in REQUIRED_FIELDS:
            if field not in row or row[field] is None:
                missing.append(f"row {index} 缺字段 {field}")
        if not str(row.get("doc_id", "")).strip():
            empty_ids.append(index)
    reasons = missing[:5] + ([f"空 doc_id: {len(empty_ids)} 行"] if empty_ids else [])
    return _status(not missing and not empty_ids, reasons)


def check_license(rows: list[dict[str, Any]]) -> dict[str, Any]:
    bad = sorted({str(row.get("license", "")) for row in rows} - set(ALLOWED_LICENSES))
    count = sum(1 for row in rows if row.get("license") not in ALLOWED_LICENSES)
    reasons = [f"非白名单许可 {bad}，共 {count} 行"] if bad else []
    return _status(not bad, reasons)


def check_pii(rows: list[dict[str, Any]]) -> dict[str, Any]:
    fields = ("raw_text", "selling_points", "title", "description")
    hits = 0
    for row in rows:
        text = " ".join(str(row.get(field, "")) for field in fields)
        if any(marker in text for marker in PII_MARKERS):
            hits += 1
    reasons = [f"文本字段出现 PII 占位符，共 {hits} 行"] if hits else []
    return _status(hits == 0, reasons)


def check_split_disjoint(splits: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    seen: dict[str, str] = {}
    dup: list[str] = []
    for name, rows in splits.items():
        for row in rows:
            doc_id = str(row.get("doc_id", ""))
            if doc_id in seen:
                dup.append(f"{doc_id}({seen[doc_id]}↔{name})")
            else:
                seen[doc_id] = name
    reasons = [f"跨 split 重复 doc_id 共 {len(dup)} 个，例如 {dup[:3]}"] if dup else []
    return _status(not dup, reasons)


def check_exact_split_overlap(splits: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    hashes: dict[str, set[str]] = {}
    for name, rows in splits.items():
        hashes[name] = {text_hash(str(row.get("raw_text", ""))) for row in rows}
    names = list(hashes)
    overlap: list[str] = []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            common = hashes[a] & hashes[b]
            if common:
                overlap.append(f"{a}∩{b}={len(common)}")
    reasons = [f"跨 split 精确重复：{', '.join(overlap)}"] if overlap else []
    return _status(not overlap, reasons)


def _prefix_len(size: int, threshold: float) -> int:
    """前缀过滤长度：Jaccard≥threshold 的两条文本，有序拼音前缀必有交集。"""
    return max(1, size - math.ceil(threshold * size) + 1)


def _near_hits_between(
    a_rows: list[dict[str, Any]],
    b_rows: list[dict[str, Any]],
    threshold: float,
    k: int,
    freq: dict[str, int],
) -> list[str]:
    """用前缀过滤找候选对，再按字符 k-gram Jaccard≥threshold 判跨 split 近重复。

    两侧使用同一全局排序键 (词频, token)，保证前缀过滤不漏召回。
    """
    b_grams: list[set[str]] = [_shingles(str(row.get("raw_text", "")), k) for row in b_rows]
    index: dict[str, list[int]] = {}
    for j, grams in enumerate(b_grams):
        if not grams:
            continue
        ordered = sorted(grams, key=lambda token: (freq.get(token, 0), token))
        for token in ordered[: _prefix_len(len(ordered), threshold)]:
            index.setdefault(token, []).append(j)
    hits: list[str] = []
    for row in a_rows:
        grams = _shingles(str(row.get("raw_text", "")), k)
        if not grams:
            continue
        ordered = sorted(grams, key=lambda token: (freq.get(token, 0), token))
        candidates: set[int] = set()
        for token in ordered[: _prefix_len(len(ordered), threshold)]:
            candidates.update(index.get(token, ()))
        for j in candidates:
            if _jaccard(grams, b_grams[j]) >= threshold:
                hits.append(f"{row.get('doc_id', '?')}~{b_rows[j].get('doc_id', '?')}")
                break
    return hits


def check_near_split_overlap(
    splits: dict[str, list[dict[str, Any]]],
    threshold: float = DEFAULT_NEAR_THRESHOLD,
    k: int = DEFAULT_SHINGLE_K,
) -> dict[str, Any]:
    """跨 split 近重复（字符 k-gram Jaccard≥threshold）；命中即 fail。"""
    names = list(splits)
    all_grams = [
        _shingles(str(row.get("raw_text", "")), k) for name in names for row in splits[name]
    ]
    freq: dict[str, int] = {}
    for grams in all_grams:
        for token in grams:
            freq[token] = freq.get(token, 0) + 1
    total = 0
    samples: list[str] = []
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            hits = _near_hits_between(splits[a], splits[b], threshold, k, freq)
            total += len(hits)
            samples.extend(hits[:3])
    reasons = (
        [f"跨 split 近重复（Jaccard≥{threshold}）命中 {total} 条，例如 {samples[:3]}"]
        if total
        else []
    )
    return _status(total == 0, reasons)


def check_contamination(
    splits: dict[str, list[dict[str, Any]]],
    eval_texts: list[str] | None = None,
    k: int = DEFAULT_SHINGLE_K,
    threshold: float = DEFAULT_CONTAMINATION_THRESHOLD,
) -> dict[str, Any]:
    """评测污染检查：评测文本是否进入训练语料；无外部评测集时 skip 并写明原因。"""
    if not eval_texts:
        return {
            "status": "skip",
            "reasons": [],
            "skipped": ["无外部评测集（未提供 eval_texts），跳过污染检查"],
        }
    rows = [row for name in ("train", "val", "test") for row in splits.get(name, [])]
    train_texts = [str(row.get("raw_text", "")) for row in rows]
    train_grams = {text: _shingles(text, k) for text in train_texts}
    hits: list[str] = []
    for eval_text in (str(text) for text in eval_texts):
        if not eval_text.strip():
            continue
        if eval_text in train_texts:
            hits.append(eval_text[:24])
            continue
        eval_grams = _shingles(eval_text, k)
        if not eval_grams:
            continue
        for text in train_texts:
            containment = len(eval_grams & train_grams[text]) / len(eval_grams)
            if containment >= threshold:
                hits.append(eval_text[:24])
                break
    reasons = [f"评测文本命中训练语料 {len(hits)} 条，例如 {hits[:3]}"] if hits else []
    return _status(not hits, reasons)


def check_counts(stats: dict[str, Any]) -> dict[str, Any]:
    required = (
        "raw",
        "license_dropped",
        "clean_dropped",
        "exact_dropped",
        "near_dropped",
        "final",
        "train",
        "val",
        "test",
    )
    missing = [key for key in required if key not in stats]
    if missing:
        return _status(False, [f"stats 缺字段 {missing}"])
    expected = (
        stats["raw"]
        - stats["license_dropped"]
        - stats["clean_dropped"]
        - stats["exact_dropped"]
        - stats["near_dropped"]
    )
    reasons: list[str] = []
    if expected != stats["final"]:
        reasons.append(f"台账不守恒：raw 减去各掉量={expected}，final={stats['final']}")
    total = stats["train"] + stats["val"] + stats["test"]
    if total != stats["final"]:
        reasons.append(f"split 合计 {total} != final {stats['final']}")
    return _status(not reasons, reasons)


def check_ngram_overlap(stats: dict[str, Any]) -> dict[str, Any]:
    """n-gram 重叠只报告不判 fail：模板/常见短语会造成非零重叠，需在数据卡写明。"""
    tv = stats.get("ngram_overlap_train_val")
    tt = stats.get("ngram_overlap_train_test")
    if tv is None and tt is None:
        return {"status": "skip", "reasons": ["stats 未提供 n-gram 重叠读数"]}
    note = f"train-val={tv}, train-test={tt}（模板重叠属常见；需抽样复核并写入数据卡）"
    return {"status": "pass", "reasons": [], "note": note}


def run_checks(
    splits: dict[str, list[dict[str, Any]]],
    stats: dict[str, Any],
    eval_texts: list[str] | None = None,
    near_threshold: float = DEFAULT_NEAR_THRESHOLD,
) -> dict[str, Any]:
    rows = [row for name in ("train", "val", "test") for row in splits.get(name, [])]
    results = {
        "schema": check_schema(rows),
        "license": check_license(rows),
        "pii": check_pii(rows),
        "split_disjoint": check_split_disjoint(splits),
        "exact_split_overlap": check_exact_split_overlap(splits),
        "near_split_overlap": check_near_split_overlap(splits, threshold=near_threshold),
        "contamination": check_contamination(splits, eval_texts=eval_texts),
        "counts": check_counts(stats),
        "ngram_overlap": check_ngram_overlap(stats),
    }
    skipped = [
        f"{name}: {(item.get('skipped') or item.get('reasons') or ['skip'])[0]}"
        for name, item in results.items()
        if item["status"] == "skip"
    ]
    ok = all(item["status"] != "fail" for item in results.values())
    return {"ok": ok, "skipped": skipped, "checks": results}
