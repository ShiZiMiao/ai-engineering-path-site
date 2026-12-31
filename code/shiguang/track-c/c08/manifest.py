"""C8 数据清单（manifest）字段口径与校验器（纯标准库）。

只定义字段口径与校验：不读取、不生成、不修改任何已登记的继续预训练与对齐实验包清单；
夹具是测试夹具，不是数据集；不用于业务读数；不进入案例圣经。
子检查统一输出 {"id", "status": "pass"/"fail"/"skip", "reason", "detail"}；skip 必带非空 reason。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CORE_FIELDS = (
    "source_id",
    "license",
    "content_hash",
    "split",
)
EXTENDED_FIELDS = (
    "snapshot",
    "manifest_sha256",
    "pipeline_version",
    "shards",
    "counts",
    "seed",
    "lineage",
    "synthetic",
)
ALL_FIELDS = CORE_FIELDS + EXTENDED_FIELDS
VALID_SPLITS = {"train", "val", "test"}
HEX = set("0123456789abcdef")


def load_fixture(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("manifest 夹具必须是 JSON 对象")
    return data


def is_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(ch in HEX for ch in value)


def validate_manifest(data: dict[str, Any]) -> dict[str, Any]:
    """按字段口径校验 manifest，返回 checks / failed / unverified / status。

    checks 每项为 {"id", "status": "pass"/"fail"/"skip", "reason", "detail"}；
    本章校验不产生 skip，reason 恒为空串。
    """
    checks: list[dict[str, Any]] = []
    failed: list[str] = []

    def add(check_id: str, passed: bool, detail: str) -> None:
        checks.append(
            {
                "id": check_id,
                "status": "pass" if passed else "fail",
                "reason": "" if passed else detail,
                "detail": detail,
            }
        )
        if not passed:
            failed.append(check_id)

    missing = [field for field in ALL_FIELDS if field not in data]
    add("required_fields", not missing, f"缺少字段：{missing}" if missing else "全部字段齐全")

    for field in ("source_id", "snapshot", "pipeline_version"):
        value = data.get(field)
        add(f"{field}_non_empty", isinstance(value, str) and bool(value.strip()), f"{field} 须为非空字符串")

    license_value = data.get("license", "")
    ok_license = (
        isinstance(license_value, str) and bool(license_value.strip()) and "unknown" not in license_value.lower()
    )
    add(
        "license_not_unknown",
        ok_license,
        "license 须非空且不能含 unknown（许可不明应整源排除，不进入清单）",
    )

    add("content_hash_sha256", is_sha256(data.get("content_hash")), "content_hash 须为 64 位小写十六进制")
    add("manifest_sha256_sha256", is_sha256(data.get("manifest_sha256")), "manifest_sha256 须为 64 位小写十六进制")

    shards = data.get("shards", [])
    ok_shards = isinstance(shards, list) and bool(shards) and all(isinstance(s, str) and s for s in shards)
    add("shards_present", ok_shards, "shards 须为非空字符串列表")

    counts = data.get("counts", {})
    ok_counts = (
        isinstance(counts, dict)
        and "final" in counts
        and all(
            isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool) and v >= 0 for k, v in counts.items()
        )
    )
    add("counts_valid", ok_counts, "counts 须含 final，且各项为非负整数")
    split = data.get("split", {})
    ok_split = (
        isinstance(split, dict)
        and set(split.keys()) == VALID_SPLITS
        and all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in split.values())
    )
    add("split_valid", ok_split, "split 必须恰有 train/val/test 三键，值为非负整数")
    if ok_counts and ok_split:
        add(
            "counts_conserved",
            sum(split.values()) == counts["final"],
            f"split 之和 {sum(split.values())} 应等于 counts.final {counts['final']}",
        )
    else:
        add("counts_conserved", False, "counts 或 split 非法，无法核对计数守恒")

    lineage = data.get("lineage", [])
    ok_lineage = (
        isinstance(lineage, list)
        and bool(lineage)
        and all(
            isinstance(row, dict) and isinstance(row.get("from"), str) and isinstance(row.get("to"), str)
            for row in lineage
        )
    )
    add("lineage_present", ok_lineage, "lineage 至少一条 {from, to} 字符串溯源记录")

    add("seed_int", isinstance(data.get("seed"), int) and not isinstance(data.get("seed"), bool), "seed 须为整数")
    add("synthetic_flag", isinstance(data.get("synthetic"), bool), "synthetic 须为布尔值")

    return {
        "fixture": data.get("name", ""),
        "checks": checks,
        "failed": failed,
        "unverified": [
            "本章只校验字段口径；不读取、不生成、不修改已登记实验包的 manifest.json",
            "哈希校验只检查 64 位小写十六进制格式，不与内容或数据比对，不代表真实大规模语料已审计",
        ],
        "status": "fail" if failed else "ok",
    }
