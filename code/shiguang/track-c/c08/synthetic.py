"""C8 合成数据验证清单（纯标准库）。

夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
不调用外部模型，只检查构造记录是否带齐标记、来源、许可、去重、多样性与去污染证据。
子检查统一输出 {"id", "status": "pass"/"fail"/"skip", "reason", "detail"}；skip 必带非空 reason。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from dedup import exact_hash, jaccard, normalize, shingles

REQUIRED_FIELDS = ("generator", "generator_version", "license", "prompt_source")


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


def _diversity(records: list[dict[str, Any]], n: int = 5) -> dict[str, Any]:
    texts = [str(r.get("text", "")) for r in records]
    unique_ratio = len({normalize(t) for t in texts}) / max(len(texts), 1)
    grams = [shingles(t, n) for t in texts]
    near_pairs = 0
    for i in range(len(grams)):
        for j in range(i + 1, len(grams)):
            if jaccard(grams[i], grams[j]) >= 0.8:
                near_pairs += 1
    return {
        "unique_text_ratio": round(unique_ratio, 6),
        "near_pair_count": near_pairs,
        "total_pairs": len(texts) * (len(texts) - 1) // 2,
    }


def run(records_path: Path, real_path: Path, decontam_path: Path | None = None) -> dict[str, Any]:
    """逐项检查合成记录：标记、溯源字段、许可、与真实去重、内部去重、多样性、去污染证据。"""
    records = load_jsonl(records_path)
    reals = load_jsonl(real_path)
    real_hashes = {exact_hash(str(d.get("text", ""))) for d in reals}
    synthetic_hashes: dict[str, str] = {}
    checks: dict[str, dict[str, Any]] = {}

    failed: list[str] = []
    skipped: list[dict[str, str]] = []

    def add(check_id: str, ok: bool | None, detail: str, reason: str = "") -> None:
        if ok is None:
            checks[check_id] = {"id": check_id, "status": "skip", "reason": reason, "detail": detail}
            skipped.append({"check": check_id, "reason": reason})
        elif ok:
            checks[check_id] = {"id": check_id, "status": "pass", "reason": "", "detail": detail}
        else:
            checks[check_id] = {"id": check_id, "status": "fail", "reason": "", "detail": detail}
            failed.append(check_id)

    # 1) synthetic 标记
    bad = [str(r.get("id", "")) for r in records if r.get("synthetic") is not True]
    add("marked_synthetic", not bad, "每条记录必须显式 synthetic=true" + (f"；问题 id：{bad[:3]}" if bad else ""))

    # 2) 溯源字段
    bad = [
        str(r.get("id", ""))
        for r in records
        if any(not isinstance(r.get(field), str) or not r.get(field) for field in REQUIRED_FIELDS)
    ]
    add("provenance_fields", not bad, f"必填 {list(REQUIRED_FIELDS)}" + (f"；问题 id：{bad[:3]}" if bad else ""))

    # 3) 许可记录（不得为空，且不能写 unknown 当已授权）
    bad = [
        str(r.get("id", ""))
        for r in records
        if not isinstance(r.get("license"), str)
        or not r.get("license").strip()
        or "unknown" in r.get("license", "").lower()
    ]
    add(
        "license_recorded",
        not bad,
        "license 必须非空且不能是 unknown/许可不明；问题 id：" + ", ".join(bad[:3] if bad else ["无"]),
    )

    # 4) 与真实语料去重（精确哈希或字符 5-gram Jaccard >= 0.8 均视为重复）
    real_grams = [shingles(str(d.get("text", "")), 5) for d in reals]
    overlapping: list[str] = []
    for r in records:
        digest = exact_hash(str(r.get("text", "")))
        if digest in real_hashes:
            overlapping.append(str(r.get("id", "")))
            continue
        grams = shingles(str(r.get("text", "")), 5)
        if any(jaccard(grams, other) >= 0.8 for other in real_grams):
            overlapping.append(str(r.get("id", "")))
    add(
        "dedup_vs_real",
        not overlapping,
        "与真实夹具不得精确重复或近重复（5-gram Jaccard >= 0.8）；重复 id："
        + ", ".join(overlapping[:3] if overlapping else ["无"]),
    )

    # 5) 合成记录内部去重
    duplicate_ids: list[str] = []
    for r in records:
        doc_id = str(r.get("id", ""))
        digest = exact_hash(str(r.get("text", "")))
        if digest in synthetic_hashes:
            duplicate_ids.append(doc_id)
        else:
            synthetic_hashes[digest] = doc_id
    add(
        "dedup_within",
        not duplicate_ids,
        "合成记录之间不得精确重复；重复 id：" + ", ".join(duplicate_ids[:3] if duplicate_ids else ["无"]),
    )

    # 6) 多样性（唯一率 >= 0.9 且无近重复对）
    diversity = _diversity(records)
    diversity_ok = diversity["unique_text_ratio"] >= 0.9 and diversity["near_pair_count"] == 0
    add("diversity", diversity_ok, json.dumps(diversity, ensure_ascii=False))

    # 7) 去污染证据：可由配置给出；缺则 skip 并写原因
    if decontam_path is None or not decontam_path.exists():
        add(
            "decontam_evidence",
            None,
            "未提供去污染配置/结果（--decontam 缺省），此项 skip 不算通过",
            reason="missing --decontam fixture",
        )
    else:
        cfg = json.loads(decontam_path.read_text(encoding="utf-8"))
        has_benchmark = bool(cfg.get("benchmark_version")) and bool(cfg.get("benchmark_sha256"))
        has_methods = isinstance(cfg.get("methods"), list) and bool(cfg["methods"])
        ok = has_benchmark and has_methods
        add("decontam_evidence", ok, "配置需含 benchmark_version、benchmark_sha256 与 methods 列表")

    status = "fail" if failed else ("ok_with_skip" if skipped else "ok")
    return {
        "records": len(records),
        "real_docs": len(reals),
        "diversity": diversity,
        "checks": checks,
        "failed": failed,
        "skipped": skipped,
        "status": status,
    }
