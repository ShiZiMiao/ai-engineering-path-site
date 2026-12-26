"""数据测试三类：schema / 分布 / 泄漏。

状态只有 pass / fail / skip；契约里角色为 null 或阈值缺失时，对应检查输出 skip 并写明原因，
不静默通过。本模块只读输入，不修改数据。
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from typing import Any

from pipeline import Row, content_signature, jaccard, normalize_text, shingles

STATUSES = ("pass", "fail", "skip")
SPLIT_COL_DEFAULT = "split"


def _result(status: str, reasons: list[str], skipped: list[str] | None = None) -> dict[str, Any]:
    out: dict[str, Any] = {"status": status, "reasons": reasons}
    if skipped:
        out["skipped"] = skipped
    return out


def _parse_number(value: str) -> bool:
    try:
        float(value.replace(",", "").replace("¥", "").replace("元", "").strip())
        return True
    except (ValueError, AttributeError):
        return False


def _parse_time(value: str) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def _aggregate(items: list[tuple[str, list[str]]]) -> dict[str, Any]:
    """items: (status, reasons)。任一 fail → fail；有 pass → pass（附带 skip 说明）；全 skip → skip。"""
    fails = [r for s, rs in items if s == "fail" for r in rs]
    skips = [r for s, rs in items if s == "skip" for r in rs]
    passes = [s for s, _ in items if s == "pass"]
    if fails:
        return _result("fail", fails, skips)
    if passes:
        return _result("pass", [], skips)
    return _result("skip", [], skips or ["没有可执行的检查"])


def check_schema(rows: list[Row], contract: dict[str, Any]) -> dict[str, Any]:
    required = list(contract.get("required_cols") or [])
    if not rows:
        return _result("skip", [], ["没有数据行，跳过 schema 检查"])
    if not required:
        return _result("skip", [], ["契约没有 required_cols，跳过 schema 检查"])
    items: list[tuple[str, list[str]]] = []
    present = set(rows[0].keys())
    missing = [c for c in required if c not in present]
    items.append(("fail" if missing else "pass", [f"缺少必需列：{', '.join(missing)}"] if missing else []))

    id_col = contract.get("id_col")
    if not id_col:
        items.append(("skip", ["契约 id_col 为 null，跳过唯一性检查"]))
    else:
        ids = [row.get(id_col, "") for row in rows]
        empty = sum(1 for v in ids if not v.strip())
        dup = [k for k, v in Counter(ids).items() if v > 1]
        reasons = []
        if empty:
            reasons.append(f"{id_col} 有 {empty} 个空值")
        if dup:
            reasons.append(f"{id_col} 有 {len(dup)} 个重复键，如 {', '.join(sorted(dup)[:3])}")
        items.append(("fail" if reasons else "pass", reasons))

    dtypes = contract.get("dtypes") or {}
    if not dtypes:
        items.append(("skip", ["契约没有 dtypes，跳过类型解析检查"]))
    else:
        bad: list[str] = []
        for col, kind in dtypes.items():
            if col not in present:
                continue
            if kind == "int":
                offenders = [r.get(col, "") for r in rows if not r.get(col, "").strip().isdigit()]
            elif kind == "float":
                offenders = [r.get(col, "") for r in rows if not _parse_number(r.get(col, ""))]
            else:
                offenders = []
            if offenders:
                bad.append(f"{col} 应为 {kind}，有 {len(offenders)} 行无法解析")
        items.append(("fail" if bad else "pass", bad))

    allowed = contract.get("allowed_values") or {}
    if not allowed:
        items.append(("skip", ["契约没有 allowed_values，跳过取值检查"]))
    else:
        bad = []
        for col, values in allowed.items():
            if col not in present:
                continue
            seen = {r.get(col, "") for r in rows}
            extra = sorted(seen - set(values))
            if extra:
                bad.append(f"{col} 出现契约外取值：{', '.join(extra[:5])}")
        items.append(("fail" if bad else "pass", bad))

    split_col = contract.get("split_col")
    if not split_col:
        items.append(("skip", ["契约 split_col 为 null，跳过 split 取值检查"]))
    elif split_col not in present:
        items.append(("fail", [f"缺少 split 列 {split_col}"]))
    else:
        seen = {r.get(split_col, "") for r in rows}
        bad = sorted(seen - {"train", "val", "test"})
        items.append(("fail" if bad else "pass", [f"split 取值非法：{', '.join(bad)}"] if bad else []))

    time_col = contract.get("time_col")
    if not time_col:
        items.append(("skip", ["契约 time_col 为 null，跳过时间解析检查"]))
    else:
        unparsed = sum(1 for r in rows if _parse_time(r.get(time_col, "")) is None)
        items.append(
            (
                "fail" if unparsed else "pass",
                [f"{time_col} 有 {unparsed} 行无法解析为日期"] if unparsed else [],
            )
        )
    return _aggregate(items)


def check_distribution(rows: list[Row], contract: dict[str, Any]) -> dict[str, Any]:
    thresholds = contract.get("thresholds") or {}
    if not rows:
        return _result("skip", [], ["没有数据行，跳过分布检查"])
    items: list[tuple[str, list[str]]] = []

    max_missing = thresholds.get("max_missing_rate")
    if max_missing is None:
        items.append(("skip", ["契约 thresholds.max_missing_rate 缺失，跳过缺失率检查"]))
    else:
        bad = []
        for col in rows[0].keys():
            rate = sum(1 for r in rows if not str(r.get(col, "")).strip()) / len(rows)
            if rate > float(max_missing):
                bad.append(f"{col} 缺失率 {rate:.2%} 超过阈值 {float(max_missing):.2%}")
        items.append(("fail" if bad else "pass", bad))

    min_rows = thresholds.get("min_rows_per_split")
    split_col = contract.get("split_col")
    if min_rows is None:
        items.append(("skip", ["契约 thresholds.min_rows_per_split 缺失，跳过各 split 行数检查"]))
    elif not split_col:
        items.append(("skip", ["契约 split_col 为 null，跳过各 split 行数检查"]))
    else:
        counts = Counter(r.get(split_col, "") for r in rows)
        bad = [
            f"{name} 仅 {counts.get(name, 0)} 行，低于 {int(min_rows)}"
            for name in ("train", "val", "test")
            if counts.get(name, 0) < int(min_rows)
        ]
        items.append(("fail" if bad else "pass", bad))

    label_col = contract.get("label_col")
    allowed_labels = contract.get("allowed_labels")
    max_share = thresholds.get("max_label_share")
    if not label_col:
        items.append(("skip", ["契约 label_col 为 null，跳过标签分布检查"]))
    elif allowed_labels is None and max_share is None:
        items.append(("skip", ["契约没有 allowed_labels / max_label_share，跳过标签分布检查"]))
    else:
        reasons = []
        labels = [r.get(label_col, "") for r in rows]
        if allowed_labels is not None:
            extra = sorted(set(labels) - set(allowed_labels))
            if extra:
                reasons.append(f"{label_col} 出现契约外标签：{', '.join(extra[:5])}")
        if max_share is not None:
            share = Counter(labels)
            top_label, top_n = share.most_common(1)[0]
            if top_n / len(rows) > float(max_share):
                reasons.append(f"{label_col} 单类 {top_label} 占比 {top_n / len(rows):.2%} 超过 {float(max_share):.2%}")
        items.append(("fail" if reasons else "pass", reasons))
    return _aggregate(items)


def check_leakage(rows: list[Row], contract: dict[str, Any]) -> dict[str, Any]:
    if not rows:
        return _result("skip", [], ["没有数据行，跳过泄漏检查"])
    split_col = contract.get("split_col")
    thresholds = contract.get("thresholds") or {}
    items: list[tuple[str, list[str]]] = []
    if not split_col:
        return _result("skip", [], ["契约 split_col 为 null，无法按 split 检查泄漏"])
    if split_col not in rows[0]:
        return _result("skip", [], [f"数据没有 {split_col} 列，跳过跨 split 泄漏检查"])
    by_split: dict[str, list[Row]] = {}
    for row in rows:
        by_split.setdefault(row.get(split_col, ""), []).append(row)
    splits_present = [s for s in ("train", "val", "test") if s in by_split]
    if len(splits_present) < 2:
        return _result("skip", [], ["只有一个 split，跳过跨 split 泄漏检查"])

    # 1) 跨 split 精确重复
    seen: dict[str, set[str]] = {}
    for name in splits_present:
        seen[name] = {content_signature(r, contract) for r in by_split[name]}
    cross = 0
    pairs = []
    for i, a in enumerate(splits_present):
        for b in splits_present[i + 1 :]:
            n = len(seen[a] & seen[b])
            if n:
                cross += n
                pairs.append(f"{a}-{b}:{n}")
    items.append(
        ("fail" if cross else "pass", [f"跨 split 精确重复 {cross} 条（{'，'.join(pairs)}）"] if cross else [])
    )

    # 2) 跨 split 近重复
    text_col = contract.get("text_col")
    threshold = thresholds.get("near_dup_threshold")
    if not text_col:
        items.append(("skip", ["契约 text_col 为 null，跳过跨 split 近重复检查"]))
    elif threshold is None:
        items.append(("skip", ["契约 thresholds.near_dup_threshold 缺失，跳过跨 split 近重复检查"]))
    else:
        k = int(thresholds.get("shingle_k", 5))
        grams = {name: [shingles(r.get(text_col, ""), k) for r in by_split[name]] for name in splits_present}
        hits = 0
        for i, a in enumerate(splits_present):
            for b in splits_present[i + 1 :]:
                for ga in grams[a]:
                    if not ga:
                        continue
                    if any(jaccard(ga, gb) >= float(threshold) for gb in grams[b]):
                        hits += 1
                        break
        items.append(
            ("fail" if hits else "pass", [f"跨 split 近重复（Jaccard≥{threshold}）命中 {hits} 条"] if hits else [])
        )

    # 3) 分组重叠
    group_col = contract.get("group_col")
    if not group_col:
        items.append(("skip", ["契约 group_col 为 null，跳过分组重叠检查"]))
    elif group_col not in rows[0]:
        items.append(("skip", [f"数据没有 {group_col} 列，跳过分组重叠检查"]))
    else:
        groups = {name: {r.get(group_col, "") for r in by_split[name]} for name in splits_present}
        overlap = 0
        for i, a in enumerate(splits_present):
            for b in splits_present[i + 1 :]:
                overlap += len(groups[a] & groups[b])
        items.append(("fail" if overlap else "pass", [f"跨 split 分组重叠 {overlap} 个"] if overlap else []))

    # 4) 时间顺序/边界
    time_col = contract.get("time_col")
    if not time_col:
        items.append(("skip", ["契约 time_col 为 null，跳过时间顺序检查（无日期列不能假装时间切分）"]))
    elif time_col not in rows[0]:
        items.append(("skip", [f"数据没有 {time_col} 列，跳过时间顺序检查"]))
    else:
        bounds: dict[str, tuple[datetime, datetime]] = {}
        ok = True
        for name in splits_present:
            times = [_parse_time(r.get(time_col, "")) for r in by_split[name]]
            times = [t for t in times if t is not None]
            if not times:
                ok = False
                break
            bounds[name] = (min(times), max(times))
        if not ok:
            items.append(("skip", [f"{time_col} 无法解析为日期，跳过时间顺序检查"]))
        else:
            reasons = []
            if "train" in bounds and "val" in bounds and bounds["train"][1] > bounds["val"][0]:
                reasons.append("train 最晚时间晚于 val 最早时间")
            if "val" in bounds and "test" in bounds and bounds["val"][1] > bounds["test"][0]:
                reasons.append("val 最晚时间晚于 test 最早时间")
            if "train" in bounds and "test" in bounds and bounds["train"][1] > bounds["test"][0]:
                reasons.append("train 最晚时间晚于 test 最早时间")
            items.append(("fail" if reasons else "pass", reasons))

    # 5) 禁止特征/标签泄漏
    forbidden = list(contract.get("forbidden_features") or [])
    if not forbidden:
        items.append(("skip", ["契约没有 forbidden_features，跳过特征/标签泄漏检查"]))
    else:
        present_cols = set(rows[0].keys())
        present_bad = [c for c in forbidden if c in present_cols]
        items.append(
            (
                "fail" if present_bad else "pass",
                [f"出现禁止进入特征的列：{', '.join(present_bad)}"] if present_bad else [],
            )
        )
    return _aggregate(items)


def run_checks(rows: list[Row], contract: dict[str, Any]) -> dict[str, Any]:
    results = {
        "schema": check_schema(rows, contract),
        "distribution": check_distribution(rows, contract),
        "leakage": check_leakage(rows, contract),
    }
    results["rows"] = len(rows)
    results["contract_roles"] = {
        key: contract.get(key) for key in ("id_col", "time_col", "group_col", "text_col", "label_col", "split_col")
    }
    results["ok"] = all(results[name]["status"] != "fail" for name in ("schema", "distribution", "leakage"))
    return results


def has_failure(report: dict[str, Any]) -> bool:
    return any(report[name]["status"] == "fail" for name in ("schema", "distribution", "leakage"))


__all__ = [
    "check_distribution",
    "check_leakage",
    "check_schema",
    "has_failure",
    "normalize_text",
    "run_checks",
]
