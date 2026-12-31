"""C8 大规模去污染（纯标准库；不训练模型，不编造去污染前后分数）。

夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
pre_post_eval 固定输出 {"status": "skip", "reason": "..."}，reason 必填；
skip 不等于通过，ok_with_skip 不等于通过且退出码 1。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dedup import jaccard, lsh_candidates, minhash_signature, normalize, shingles

SENTINEL_PREFIX = "c08-canary-"
ALLOWED_METHODS = (
    "exact",
    "ngram",
    "minhash",
    "canary",
    "time_split",
    "source_quarantine",
)


def load_config(path: Path) -> dict[str, Any]:
    """读取去污染配置：benchmark_version / benchmark_sha256 / threshold / shingle_n / methods。

    methods 只允许 ALLOWED_METHODS 里的名字；出现未知方法直接报错（退 2），不静默忽略。
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("去污染配置必须是 JSON 对象")
    for key in ("benchmark_version", "benchmark_sha256", "threshold", "shingle_n", "methods"):
        if key not in data:
            raise ValueError(f"去污染配置缺少字段：{key}")
    if not isinstance(data["threshold"], (int, float)) or not 0.0 < float(data["threshold"]) <= 1.0:
        raise ValueError("threshold 必须在 (0, 1] 之间")
    if not isinstance(data["shingle_n"], int) or isinstance(data["shingle_n"], bool) or data["shingle_n"] <= 0:
        raise ValueError("shingle_n 必须是正整数")
    methods = data["methods"]
    if not isinstance(methods, list) or not methods:
        raise ValueError("methods 必须是非空列表")
    unknown = [m for m in methods if m not in ALLOWED_METHODS]
    if unknown:
        raise ValueError(f"未知的去污染方法：{unknown}；允许的 methods 为 {list(ALLOWED_METHODS)}")
    if "minhash" in methods:
        mh = data.get("minhash")
        if not isinstance(mh, dict):
            raise ValueError("启用 minhash 时，配置必须给出 minhash 对象（num_hashes/bands/rows/seed/threshold）")
        for key in ("num_hashes", "bands", "rows", "seed"):
            if not isinstance(mh.get(key), int) or isinstance(mh.get(key), bool) or mh[key] <= 0:
                raise ValueError(f"minhash.{key} 必须是正整数")
        if mh["bands"] * mh["rows"] != mh["num_hashes"]:
            raise ValueError("minhash.bands * minhash.rows 必须等于 minhash.num_hashes")
        if not isinstance(mh.get("threshold"), (int, float)) or not 0.0 < float(mh["threshold"]) <= 1.0:
            raise ValueError("minhash.threshold 必须在 (0, 1] 之间")
    if "time_split" in methods:
        ts = data.get("time_split")
        if (
            not isinstance(ts, dict)
            or not isinstance(ts.get("time_field"), str)
            or not isinstance(ts.get("eval_after"), str)
            or not ts.get("time_field")
            or not ts.get("eval_after")
        ):
            raise ValueError("time_split 必须给出 {time_field, eval_after} 两个非空字符串")
    if "source_quarantine" in methods:
        sq = data.get("source_quarantine")
        if not isinstance(sq, list) or not all(isinstance(x, str) and x for x in sq):
            raise ValueError("source_quarantine 必须是字符串列表")
    return data


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path.name} 第 {line_no} 行 JSON 解析失败：{exc}") from exc
        if not isinstance(item, dict):
            raise ValueError(f"{path.name} 第 {line_no} 行必须是对象")
        items.append(item)
    if not items:
        raise ValueError(f"{path} 为空")
    return items


def load_benchmark(path: Path) -> dict[str, Any]:
    """读取评测集登记表：benchmark_version / benchmark_sha256 / items（每项含 id、text）。"""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("benchmark 夹具必须是 JSON 对象")
    for key in ("benchmark_version", "benchmark_sha256", "items"):
        if key not in data:
            raise ValueError(f"benchmark 夹具缺少字段：{key}")
    if not isinstance(data["items"], list) or not data["items"]:
        raise ValueError("benchmark items 必须是非空列表")
    for index, item in enumerate(data["items"]):
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not isinstance(item.get("text"), str):
            raise ValueError(f"benchmark items[{index}] 必须有字符串字段 id 与 text")
    return data


def exact_hit(text: str, benchmark_text: str) -> bool:
    """规范化后互为子串即判精确命中（包含率 = 1.0）。"""
    return normalize(text) in normalize(benchmark_text) or normalize(benchmark_text) in normalize(text)


def containment(doc_text: str, item_text: str, n: int) -> float:
    """评测项字符 n-gram 被文档覆盖的比例（与基础册第 50 章同口径）。"""
    item_grams = shingles(item_text, n)
    doc_grams = shingles(doc_text, n)
    if not item_grams:
        return 1.0
    return len(item_grams & doc_grams) / len(item_grams)


def _minhash_hits(
    docs: list[dict[str, Any]],
    benchmark_items: list[dict[str, Any]],
    n: int,
    mh_cfg: dict[str, Any],
) -> list[dict[str, Any]]:
    """复用 dedup 的 MinHash/LSH：对文档与评测项一起建签名、找候选对，再按 Jaccard 验证。"""
    grams: dict[str, set[str]] = {}
    signatures: dict[str, tuple[int, ...]] = {}
    num_hashes = int(mh_cfg["num_hashes"])
    seed = int(mh_cfg["seed"])
    for doc in docs:
        key = f"doc:{doc.get('doc_id', '')}"
        gram_set = shingles(str(doc.get("text", "")), n)
        grams[key] = gram_set
        signatures[key] = minhash_signature(gram_set, num_hashes, seed)
    for item in benchmark_items:
        key = f"item:{item['id']}"
        gram_set = shingles(item["text"], n)
        grams[key] = gram_set
        signatures[key] = minhash_signature(gram_set, num_hashes, seed)
    candidates = lsh_candidates(signatures, int(mh_cfg["bands"]), int(mh_cfg["rows"]))
    hits: list[dict[str, Any]] = []
    threshold = float(mh_cfg["threshold"])
    for left, right in sorted(candidates):
        if left.startswith("doc:") and right.startswith("item:"):
            doc_key, item_key = left, right
        elif right.startswith("doc:") and left.startswith("item:"):
            doc_key, item_key = right, left
        else:
            continue
        score = jaccard(grams[doc_key], grams[item_key])
        if score >= threshold:
            hits.append(
                {
                    "doc_id": doc_key[len("doc:") :],
                    "benchmark_id": item_key[len("item:") :],
                    "jaccard": round(score, 6),
                }
            )
    return hits


def run(
    docs_path: Path,
    benchmark_path: Path | None,
    config_path: Path | None,
) -> dict[str, Any]:
    """级联去污染：精确子串 → n-gram 包含率 → MinHash/LSH 近似候选 → canary，
    并按配置做时间切分与来源隔离；缺 benchmark/配置时 skip 并写原因；pre_post_eval 固定 skip。
    """
    docs = load_jsonl(docs_path)
    skipped: list[dict[str, str]] = []
    pre_post_eval = {
        "status": "skip",
        "reason": "本章不训练模型，无法在语料上重训前后对比评测分数；本字段只占位，skip 不等于通过",
    }

    if benchmark_path is None or not benchmark_path.exists():
        skipped.append({"check": "benchmark", "reason": "未提供 --benchmark 评测集登记夹具，无法做去污染检测"})
        return {
            "docs": len(docs),
            "benchmark_version": None,
            "method": [],
            "threshold": None,
            "exact_hits": [],
            "near_hits": [],
            "minhash_hits": [],
            "canary_hits": [],
            "time_split_hits": [],
            "source_quarantine_hits": [],
            "extra_hits_need_review": [],
            "pre_post_eval": pre_post_eval,
            "residual_risks": [
                "未做去污染检测：无法确认训练语料里有没有混进评测题",
                "精确匹配漏改写与翻译；n-gram 对短文本要按长度调阈值且会误报；MinHash/LSH 召回受 bands/rows/num_hashes 影响；canary 只对逐字记忆有效",
            ],
            "skipped": skipped,
            "status": "skip",
        }

    if config_path is None or not config_path.exists():
        raise ValueError("缺少 --config 去污染阈值配置（阈值无默认，必须显式给出）")

    benchmark = load_benchmark(benchmark_path)
    config = load_config(config_path)
    if config["benchmark_version"] != benchmark["benchmark_version"]:
        raise ValueError(
            "去污染配置的 benchmark_version 与 benchmark 夹具不一致："
            f"{config['benchmark_version']} != {benchmark['benchmark_version']}"
        )
    if config["benchmark_sha256"] != benchmark["benchmark_sha256"]:
        raise ValueError("去污染配置的 benchmark_sha256 与 benchmark 夹具不一致（评测集版本漂移）")

    threshold = float(config["threshold"])
    n = int(config["shingle_n"])
    methods = list(config["methods"])

    exact_hits: list[dict[str, str]] = []
    near_hits: list[dict[str, Any]] = []
    canary_hits: list[dict[str, str]] = []
    time_split_hits: list[dict[str, str]] = []
    source_hits: list[dict[str, str]] = []
    benchmark_ids = {item["id"] for item in benchmark["items"]}
    matched_items: set[str] = set()

    for doc in docs:
        doc_id = str(doc.get("doc_id", ""))
        text = str(doc.get("text", ""))
        if "exact" in methods:
            for item in benchmark["items"]:
                if exact_hit(text, item["text"]):
                    exact_hits.append({"doc_id": doc_id, "benchmark_id": item["id"]})
                    matched_items.add(item["id"])
        if "ngram" in methods:
            for item in benchmark["items"]:
                if exact_hit(text, item["text"]):
                    continue  # 逐字命中归 exact_hits；near_hits 只记非逐字的改写命中
                score = containment(text, item["text"], n)
                if score >= threshold:
                    near_hits.append({"doc_id": doc_id, "benchmark_id": item["id"], "containment": round(score, 6)})
                    matched_items.add(item["id"])
        if "canary" in methods and SENTINEL_PREFIX in text:
            canary_hits.append({"doc_id": doc_id, "sentinel": "found"})
        if "time_split" in methods:
            field = config["time_split"]["time_field"]
            value = doc.get(field)
            if isinstance(value, str) and value and value >= config["time_split"]["eval_after"]:
                time_split_hits.append(
                    {"doc_id": doc_id, field: value, "eval_after": config["time_split"]["eval_after"]}
                )
        if "source_quarantine" in methods:
            source = str(doc.get("source", ""))
            if source and source in config["source_quarantine"]:
                source_hits.append({"doc_id": doc_id, "source": source})

    minhash_hits: list[dict[str, Any]] = []
    if "minhash" in methods:
        minhash_hits = _minhash_hits(docs, benchmark["items"], n, config["minhash"])
        for hit in minhash_hits:
            matched_items.add(hit["benchmark_id"])

    # 额外命中：同一文档命中多个“不同”评测项（按 benchmark_id 去重；同一项被 exact 与 ngram 同时命中不算多个）
    items_by_doc: dict[str, set[str]] = {}
    for hit in exact_hits + near_hits + minhash_hits:
        items_by_doc.setdefault(hit["doc_id"], set()).add(hit["benchmark_id"])
    extra_hits: list[dict[str, Any]] = []
    for doc_id, ids in sorted(items_by_doc.items()):
        if len(ids) > 1:
            extra_hits.append(
                {
                    "doc_id": doc_id,
                    "benchmark_ids": sorted(ids),
                    "count": len(ids),
                    "reason": "同一文档命中多个不同评测项，需人工复核",
                }
            )

    # 命中但不在登记表内的 benchmark id 不应出现；登记表里从未命中的项也要报告
    unmatched = sorted(benchmark_ids - matched_items)
    any_hits = exact_hits or near_hits or minhash_hits or canary_hits or time_split_hits or source_hits
    status = "fail" if any_hits else "ok"
    return {
        "docs": len(docs),
        "benchmark_version": benchmark["benchmark_version"],
        "method": methods,
        "threshold": threshold,
        "shingle_n": n,
        "exact_hits": exact_hits,
        "near_hits": near_hits,
        "minhash_hits": minhash_hits,
        "canary_hits": canary_hits,
        "time_split_hits": time_split_hits,
        "source_quarantine_hits": source_hits,
        "extra_hits_need_review": extra_hits,
        "benchmark_unmatched_items": unmatched,
        "pre_post_eval": pre_post_eval,
        "residual_risks": [
            "精确匹配漏改写与翻译（改写靠 n-gram 包含率与 MinHash/LSH 近似候选抓，仍可能漏）",
            "n-gram 对短文本要按长度调阈值且会误报；MinHash/LSH 召回受 bands/rows/num_hashes 影响，漏召回的改写仍会漏掉",
            "canary 仅对逐字记忆的哨兵样本有效，不是全覆盖",
            "时间切分挡不住评测窗口内同期混入；来源隔离只按来源名标记，来源标错会漏",
            "本章不训练模型：去污染前后评测分数为 skip，不能声称去污染已修复分数",
            "检测命中不等于模型一定背过：可能是模板或常见短语重叠，需人工复核",
        ],
        "skipped": skipped,
        "status": status,
    }
