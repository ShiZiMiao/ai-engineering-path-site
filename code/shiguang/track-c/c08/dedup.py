"""C8 精确去重与 MinHash + LSH 近重复去重（纯标准库）。

夹具输入是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
所有阈值、k、band、row 与 seed 都必须显式传入，没有默认值。
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

MERSENNE = (1 << 61) - 1


def normalize(text: str) -> str:
    """规范化为比较前的统一文本：去首尾空白、压缩连续空白、替换全角标点。"""
    table = str.maketrans("，。！？；：（）【】“”‘’", ",.!?;:()[]\"\"''")
    return re.sub(r"\s+", " ", text.translate(table)).strip()


def exact_hash(text: str) -> str:
    """对规范化文本做 SHA-256，返回十六进制摘要。"""
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


def shingles(text: str, k: int) -> set[str]:
    """字符 k-gram 集合；文本过短时退化为去首尾空白的原文片段。"""
    if k <= 0:
        raise ValueError("k 必须是正整数")
    text = normalize(text)
    if len(text) < k:
        return {text}
    return {text[i : i + k] for i in range(len(text) - k + 1)}


def jaccard(left: set[str], right: set[str]) -> float:
    """Jaccard 相似度 = 交集 / 并集；两个空集合返回 1.0。"""
    if not left and not right:
        return 1.0
    return len(left & right) / len(left | right)


def _perm(seed: int) -> tuple[int, int]:
    """由 seed 生成一个 (a, b) 线性哈希参数：h(x)=a*x+b mod p。"""
    h = hashlib.sha256(f"c08-minhash-{seed}".encode("utf-8")).digest()
    a = int.from_bytes(h[:8], "big") % (MERSENNE - 1) + 1
    b = int.from_bytes(h[8:16], "big") % MERSENNE
    return a, b


def minhash_signature(shingle_set: set[str], num_hashes: int, seed: int) -> tuple[int, ...]:
    """对 shingle 集合做 MinHash，返回长度 num_hashes 的整数签名。"""
    if num_hashes <= 0:
        raise ValueError("num_hashes 必须是正整数")
    if not shingle_set:
        return tuple(MERSENNE for _ in range(num_hashes))
    values = [int(hashlib.sha256(gram.encode("utf-8")).hexdigest()[:16], 16) for gram in shingle_set]
    sig: list[int] = []
    for i in range(num_hashes):
        a, b = _perm(seed + i)
        sig.append(min((a * v + b) % MERSENNE for v in values))
    return tuple(sig)


def lsh_candidates(signature: dict[str, tuple[int, ...]], bands: int, rows: int) -> set[tuple[str, str]]:
    """把一个签名按 bands × rows 切桶；同桶内的任意两条文档成为候选对。"""
    if bands <= 0 or rows <= 0:
        raise ValueError("bands 与 rows 必须是正整数")
    if signature:
        first_len = len(next(iter(signature.values())))
        if bands * rows != first_len:
            raise ValueError("bands * rows 必须等于签名长度")
    buckets: dict[tuple[int, tuple[int, ...]], list[str]] = {}
    for doc_id, sig in signature.items():
        for band in range(bands):
            key = (band, sig[band * rows : (band + 1) * rows])
            buckets.setdefault(key, []).append(doc_id)
    pairs: set[tuple[str, str]] = set()
    for ids in buckets.values():
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                pairs.add((ids[i], ids[j]) if ids[i] < ids[j] else (ids[j], ids[i]))
    return pairs


def load_docs(path: Path) -> list[dict[str, Any]]:
    """读取 docs.jsonl：每行一条 {doc_id, text}；结构错误抛 ValueError。"""
    docs: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"docs 第 {line_no} 行 JSON 解析失败：{exc}") from exc
        if not isinstance(item, dict):
            raise ValueError(f"docs 第 {line_no} 行必须是对象")
        doc_id, text = item.get("doc_id"), item.get("text")
        if not isinstance(doc_id, str) or not doc_id:
            raise ValueError(f"docs 第 {line_no} 行缺 doc_id")
        if not isinstance(text, str) or not text:
            raise ValueError(f"docs 第 {line_no} 行缺 text")
        if doc_id in seen:
            raise ValueError(f"docs 第 {line_no} 行 doc_id 重复：{doc_id}")
        seen.add(doc_id)
        docs.append({"doc_id": doc_id, "text": text})
    if not docs:
        raise ValueError("docs 夹具为空")
    return docs


def load_pairs(path: Path) -> list[tuple[str, str, int]]:
    """读取 pairs_labels.json：pairs 列表项含 a、b 与 label（1=近重复，0=非近重复）。"""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("pairs"), list):
        raise ValueError("pairs 夹具必须是含 pairs 列表的对象")
    pairs: list[tuple[str, str, int]] = []
    for index, item in enumerate(data["pairs"]):
        if not isinstance(item, dict) or not isinstance(item.get("a"), str) or not isinstance(item.get("b"), str):
            raise ValueError(f"pairs[{index}] 必须有字符串字段 a 与 b")
        label = item.get("label", 1)
        if label not in (0, 1):
            raise ValueError(f"pairs[{index}] 的 label 必须是 0 或 1")
        a, b = item["a"], item["b"]
        pairs.append(((a, b) if a <= b else (b, a)) + (int(label),))
    return pairs


def evaluate_pairs(labeled: list[tuple[str, str, int]], predicted: set[tuple[str, str]]) -> dict[str, Any]:
    """在人工标注的配对夹具上比较预测候选与标注：recall / precision。"""
    positives = {(a, b) for a, b, label in labeled if label == 1}
    negatives = {(a, b) for a, b, label in labeled if label == 0}
    tp = len(predicted & positives)
    fp = len(predicted - positives)
    recall = tp / len(positives) if positives else 0.0
    precision = tp / len(predicted) if predicted else 0.0
    return {
        "labeled_positives": len(positives),
        "labeled_negatives": len(negatives),
        "predicted_pairs": len(predicted),
        "true_positive": tp,
        "false_positive": fp,
        "true_positive_in_negatives": len(predicted & negatives),
        "recall": round(recall, 6),
        "precision": round(precision, 6),
    }


def run(
    docs_path: Path,
    pairs_path: Path,
    threshold: float,
    k: int,
    bands: int,
    rows: int,
    seed: int,
) -> dict[str, Any]:
    """主流程：规范化 → 精确去重 → MinHash/LSH 候选 → Jaccard 验证 → 读标注指标。

    - 精确去重：规范化后哈希相同只留首条（与 C1 口径一致）。
    - 近重复：只比较 LSH 候选对；Jaccard >= threshold 的候选对判为近重复，
      按文档顺序贪心去重：丢弃编号靠后的文档，保留靠前的。
    """
    if not 0.0 < threshold <= 1.0:
        raise ValueError("threshold 必须在 (0, 1] 之间")
    if k <= 0 or bands <= 0 or rows <= 0:
        raise ValueError("k、bands、rows 必须是正整数")
    docs = load_docs(docs_path)
    labeled = load_pairs(pairs_path)
    known = {doc["doc_id"] for doc in docs}
    bad_pairs = [pair[:2] for pair in labeled if pair[0] not in known or pair[1] not in known]
    if bad_pairs:
        raise ValueError(f"标注配对引用了未知 doc_id：{bad_pairs[:3]}")

    by_hash: dict[str, str] = {}
    exact_map: dict[str, list[str]] = {}
    kept: list[dict[str, Any]] = []
    dropped_exact: list[dict[str, str]] = []
    for doc in docs:
        digest = exact_hash(doc["text"])
        if digest in by_hash:
            dropped_exact.append({"doc_id": doc["doc_id"], "duplicate_of": by_hash[digest]})
            exact_map[by_hash[digest]].append(doc["doc_id"])
        else:
            by_hash[digest] = doc["doc_id"]
            exact_map[doc["doc_id"]] = []
            kept.append(doc)

    grams: dict[str, set[str]] = {}
    signatures: dict[str, tuple[int, ...]] = {}
    for doc in kept:
        gram_set = shingles(doc["text"], k)
        grams[doc["doc_id"]] = gram_set
        signatures[doc["doc_id"]] = minhash_signature(gram_set, bands * rows, seed)

    candidates = lsh_candidates(signatures, bands, rows)
    predicted: set[tuple[str, str]] = set()
    near_pairs: list[dict[str, Any]] = []
    for a, b in sorted(candidates):
        score = jaccard(grams[a], grams[b])
        if score >= threshold:
            predicted.add((a, b))
            near_pairs.append({"a": a, "b": b, "jaccard": round(score, 6)})

    # 按文档顺序贪心去掉近重复里的后一条
    dropped_near: set[str] = set()
    for a, b in sorted(predicted):
        if a not in dropped_near and b not in dropped_near:
            dropped_near.add(b)

    metrics = evaluate_pairs(labeled, predicted)
    all_pairs = len(kept) * (len(kept) - 1) // 2
    return {
        "docs": len(docs),
        "kept_after_exact": len(kept),
        "exact_dropped": len(dropped_exact),
        "exact_duplicates": exact_map,
        "kept": len(kept) - len(dropped_near),
        "near_dropped": len(dropped_near),
        "near_dropped_ids": sorted(dropped_near),
        "candidate_pairs": len(candidates),
        "total_pairs": all_pairs,
        "threshold": threshold,
        "lsh_params": {"k": k, "bands": bands, "rows": rows, "num_hashes": bands * rows, "seed": seed},
        "near_duplicate_pairs": near_pairs,
        "labeled_metrics": metrics,
        "skipped": [],
        "status": "ok",
    }
