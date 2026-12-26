"""数据管道最小实现：清洗 → 去重 → 切分，并记录计数台账。

只用标准库。输入文件只读，所有输出写到调用方指定的路径。
本目录的 fixtures/ 全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import random
import re
from collections import Counter
from pathlib import Path
from typing import Any

Row = dict[str, str]
SPLIT_NAMES = ("train", "val", "test")
EMPTY_TOKENS = {"", "na", "null", "nan", "none"}


def load_contract(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _data_lines(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [line for line in lines if line.strip() and not line.lstrip().startswith("#")]


def read_rows(path: str | Path) -> tuple[list[Row], list[str]]:
    """读 CSV 或 JSONL；以 # 开头的行是夹具/说明注释，跳过。"""
    p = Path(path)
    if p.suffix.lower() == ".jsonl":
        rows: list[Row] = []
        fields: list[str] = []
        for line in _data_lines(p):
            obj = json.loads(line)
            row = {str(k): "" if v is None else str(v) for k, v in obj.items()}
            for key in row:
                if key not in fields:
                    fields.append(key)
            rows.append(row)
        return rows, fields
    text = "\n".join(_data_lines(p))
    reader = csv.DictReader(io.StringIO(text))
    fields = list(reader.fieldnames or [])
    rows = [{k: (v if v is not None else "") for k, v in row.items()} for row in reader]
    return rows, fields


def write_rows(rows: list[Row], fields: list[str], path: str | Path) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def normalize_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text or "")
    text = text.replace("\u3000", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_rows(rows: list[Row], contract: dict[str, Any]) -> tuple[list[Row], dict[str, int]]:
    text_col = contract.get("text_col")
    license_col = contract.get("license_col")
    allowed_licenses = contract.get("allowed_licenses")
    thresholds = contract.get("thresholds") or {}
    min_len = int(thresholds.get("min_text_len", 1))
    pii_markers = list(contract.get("drop_if_contains") or [])
    out: list[Row] = []
    dropped: Counter[str] = Counter()
    for raw in rows:
        row = {k: (v or "").strip() for k, v in raw.items()}
        if all(row.get(k, "") in EMPTY_TOKENS for k in row):
            dropped["empty_row"] += 1
            continue
        if license_col:
            if allowed_licenses is not None and row.get(license_col, "") not in allowed_licenses:
                dropped["license"] += 1
                continue
        if text_col:
            text = normalize_text(row.get(text_col, ""))
            row[text_col] = text
            if len(text) < min_len:
                dropped["short_text"] += 1
                continue
            if any(marker in text for marker in pii_markers):
                dropped["pii_marker"] += 1
                continue
        out.append(row)
    return out, dict(dropped)


def content_signature(row: Row, contract: dict[str, Any]) -> str:
    """用于去重/泄漏的内容签名；id 与 split 列不算内容。"""
    text_col = contract.get("text_col")
    if text_col and row.get(text_col, ""):
        return "text|" + normalize_text(row[text_col])
    exclude = {contract.get("id_col"), contract.get("split_col")}
    parts = [f"{k}={row.get(k, '')}" for k in sorted(row) if k not in exclude]
    return "row|" + "|".join(parts)


def exact_dedup(rows: list[Row], contract: dict[str, Any]) -> tuple[list[Row], int]:
    seen: set[str] = set()
    kept: list[Row] = []
    dropped = 0
    for row in rows:
        sig = content_signature(row, contract)
        if sig in seen:
            dropped += 1
            continue
        seen.add(sig)
        kept.append(row)
    return kept, dropped


def shingles(text: str, k: int = 5) -> set[str]:
    text = normalize_text(text)
    if not text:
        return set()
    if len(text) < k:
        return {text}
    return {text[i : i + k] for i in range(len(text) - k + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def near_dedup(rows: list[Row], contract: dict[str, Any]) -> tuple[list[Row], int, str | None]:
    """近重复去重；仅当 text_col 与 near_dup_threshold 都已配置时执行。"""
    text_col = contract.get("text_col")
    thresholds = contract.get("thresholds") or {}
    threshold = thresholds.get("near_dup_threshold")
    if not text_col or threshold is None:
        return rows, 0, "skip: text_col 或 near_dup_threshold 未配置"
    k = int(thresholds.get("shingle_k", 5))
    grams = [shingles(row.get(text_col, ""), k) for row in rows]
    kept_idx: list[int] = []
    dropped = 0
    for i, gram in enumerate(grams):
        if gram and any(jaccard(gram, grams[j]) >= float(threshold) for j in kept_idx):
            dropped += 1
            continue
        kept_idx.append(i)
    return [rows[i] for i in kept_idx], dropped, None


def _ratios(contract: dict[str, Any]) -> list[float]:
    split = contract.get("split") or {}
    ratios = split.get("ratios")
    if not ratios or len(ratios) != 3 or any(r < 0 for r in ratios) or sum(ratios) <= 0:
        raise ValueError("契约 split.ratios 必须是三个非负数（train/val/test）")
    total = float(sum(ratios))
    return [r / total for r in ratios]


def _seed(contract: dict[str, Any]) -> int:
    split = contract.get("split") or {}
    seed = split.get("seed")
    if seed is None:
        raise ValueError("契约 split.seed 缺失：切分必须由调用方给出 seed")
    return int(seed)


def _with_split(rows: list[Row], assign: list[str], contract: dict[str, Any]) -> list[Row]:
    split_col = contract.get("split_col") or "split"
    out: list[Row] = []
    for row, name in zip(rows, assign):
        new_row = dict(row)
        new_row[split_col] = name
        out.append(new_row)
    return out


def split_by_time(rows: list[Row], contract: dict[str, Any]) -> list[Row]:
    time_col = contract.get("time_col")
    if not time_col:
        raise ValueError("time_col 未配置，不能按时间切分")
    ratios = _ratios(contract)
    if any(not row.get(time_col) for row in rows):
        raise ValueError("存在空时间值，不能按时间切分")
    buckets: dict[str, list[int]] = {}
    for i, row in enumerate(rows):
        buckets.setdefault(row[time_col], []).append(i)
    n = len(rows)
    targets = [n * ratios[0], n * ratios[1]]
    assign: list[str] = [""] * n
    idx = 0
    counts = [0, 0]
    for t in sorted(buckets):
        members = buckets[t]
        if idx == 0 and counts[0] + len(members) > targets[0] and counts[0] > 0:
            idx = 1
        if idx == 1 and counts[1] + len(members) > targets[1] and counts[1] > 0:
            idx = 2
        for i in members:
            assign[i] = SPLIT_NAMES[idx]
        if idx < 2:
            counts[idx] += len(members)
    return _with_split(rows, assign, contract)


def split_by_group(rows: list[Row], contract: dict[str, Any]) -> list[Row]:
    group_col = contract.get("group_col")
    if not group_col:
        raise ValueError("group_col 未配置，不能按分组切分")
    seed = _seed(contract)
    ratios = _ratios(contract)
    members: dict[str, list[int]] = {}
    for i, row in enumerate(rows):
        key = row.get(group_col, "")
        if not key:
            raise ValueError("存在空分组值，不能按分组切分")
        members.setdefault(key, []).append(i)
    order = sorted(members, key=lambda g: hashlib.sha256(f"{seed}:{g}".encode()).hexdigest())
    n = len(rows)
    targets = [n * ratios[0], n * ratios[1]]
    assign: list[str] = [""] * n
    idx = 0
    counts = [0, 0]
    for group in order:
        size = len(members[group])
        if idx == 0 and counts[0] + size > targets[0] and counts[0] > 0:
            idx = 1
        if idx == 1 and counts[1] + size > targets[1] and counts[1] > 0:
            idx = 2
        for i in members[group]:
            assign[i] = SPLIT_NAMES[idx]
        if idx < 2:
            counts[idx] += size
    return _with_split(rows, assign, contract)


def split_by_random(rows: list[Row], contract: dict[str, Any]) -> list[Row]:
    seed = _seed(contract)
    ratios = _ratios(contract)
    order = list(range(len(rows)))
    random.Random(seed).shuffle(order)
    n = len(rows)
    n_train = int(n * ratios[0])
    n_val = int(n * ratios[1])
    assign: list[str] = [""] * n
    for pos, i in enumerate(order):
        if pos < n_train:
            assign[i] = "train"
        elif pos < n_train + n_val:
            assign[i] = "val"
        else:
            assign[i] = "test"
    return _with_split(rows, assign, contract)


def split_rows(rows: list[Row], contract: dict[str, Any]) -> list[Row]:
    by = (contract.get("split") or {}).get("by")
    if by not in ("time", "group", "random"):
        raise ValueError("契约 split.by 必须是 time / group / random（无默认切分）")
    _ratios(contract)
    _seed(contract)
    if by == "time":
        return split_by_time(rows, contract)
    if by == "group":
        return split_by_group(rows, contract)
    return split_by_random(rows, contract)


def run_pipeline(rows: list[Row], contract: dict[str, Any]) -> tuple[list[Row], dict[str, Any], list[str]]:
    """清洗 → 精确去重 → 近重复去重 → 切分；顺序固定，返回处理后的行与计数台账。"""
    extra_fields: list[str] = []
    ledger: dict[str, Any] = {"raw": len(rows)}
    cleaned, clean_dropped = clean_rows(rows, contract)
    ledger["clean"] = len(cleaned)
    dropped: dict[str, Any] = {"clean": clean_dropped}
    exact_kept, exact_dropped = exact_dedup(cleaned, contract)
    ledger["dedup_exact"] = len(exact_kept)
    dropped["exact_dedup"] = exact_dropped
    near_kept, near_dropped, near_note = near_dedup(exact_kept, contract)
    ledger["dedup_near"] = len(near_kept)
    dropped["near_dedup"] = near_dropped
    if near_note:
        ledger["near_dedup_note"] = near_note
    ledger["dropped"] = dropped
    split_out = split_rows(near_kept, contract)
    split_col = contract.get("split_col") or "split"
    if split_col not in (rows[0].keys() if rows else set()):
        extra_fields.append(split_col)
    counts = Counter(row.get(split_col, "") for row in split_out)
    ledger["split"] = {name: counts.get(name, 0) for name in SPLIT_NAMES}
    ledger["final"] = len(split_out)
    ledger["split_by"] = (contract.get("split") or {}).get("by")
    ledger["seed"] = (contract.get("split") or {}).get("seed")
    ledger["near_dup_threshold"] = (contract.get("thresholds") or {}).get("near_dup_threshold")
    return split_out, ledger, extra_fields
