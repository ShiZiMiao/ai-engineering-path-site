"""A17 发布助手教学集：60 条草案 DA0001–DA0060 与 60 张合成图 PA0001–PA0060。

数据是课程配套的合成教学数据：商品字段沿用 8 件教学商品，图片属性命名参考教学
图片集（类别/颜色/成色）；全部图片为运行时生成的小尺寸合成 PNG，不是真实商品照片。
切分按 draft 36/12/12（`split_seed=3022`），test 只评一次。

`risk_flags` 只用固定教学枚举：`low_quality_image`、`attr_mismatch`、`price_outlier`、
`suspicious_title`；`price_suggestion` 是整数元区间内的教学构造值，不实现定价公式、
不声称来自任何模型、不用于评测。两者是教学夹具枚举/构造值，不是平台规则。
"""

from __future__ import annotations

import json
import random
import struct
import zlib
from pathlib import Path
from typing import Any

GEN_SEED = 3021
SPLIT_SEED = 3022
LICENSE = "教学示例"
SOURCE = "synthetic"
DRAFT_COUNT = 60

DATA_DIR = Path(__file__).with_name("data")
DRAFTS_NAME = "drafts.jsonl"
SUMMARY_NAME = "summary.json"
IMAGES_NAME = "images"
DRAFTS_PATH = DATA_DIR / DRAFTS_NAME
SUMMARY_PATH = DATA_DIR / SUMMARY_NAME
IMAGES_DIR = DATA_DIR / IMAGES_NAME

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
FIELDS = (
    "draft_id",
    "item_id",
    "image_id",
    "attr_category",
    "attr_color",
    "attr_condition",
    "title_draft",
    "desc_draft",
    "price_suggestion",
    "risk_flags",
    "human_decision",
    "split",
)

# 固定教学枚举：不是平台风险规则，不写入案例圣经。
RISK_FLAG_ENUM = (
    "low_quality_image",
    "attr_mismatch",
    "price_outlier",
    "suspicious_title",
)
COLORS = ("红", "蓝", "灰")
CONDITIONS = ("九成新", "八成新")
COLOR_RGB = {"红": (200, 60, 60), "蓝": (60, 90, 200), "灰": (128, 128, 128)}

# 教学构造值域：整数元区间，只用于生成 `price_suggestion`，不是定价公式。
PRICE_RANGE_YUAN: dict[str, tuple[int, int]] = {
    "SP001": (240, 320),
    "SP002": (60, 100),
    "SP003": (360, 480),
    "SP004": (20, 35),
    "SP005": (35, 55),
    "SP006": (90, 140),
    "SP007": (80, 130),
    "SP008": (150, 220),
}

ITEMS: tuple[dict[str, str], ...] = (
    {"item_id": "SP001", "title": "机械键盘 87键 箱说齐全", "category": "数码"},
    {"item_id": "SP002", "title": "家用厨具 非管制刀具", "category": "生活用品"},
    {"item_id": "SP003", "title": "降噪耳机", "category": "数码"},
    {"item_id": "SP004", "title": "高等数学教材", "category": "图书"},
    {"item_id": "SP005", "title": "护眼台灯", "category": "生活用品"},
    {"item_id": "SP006", "title": "折叠书桌", "category": "家具"},
    {"item_id": "SP007", "title": "布艺沙发", "category": "家具"},
    {"item_id": "SP008", "title": "蓝牙耳机", "category": "数码"},
)


def _png_chunk(chunk_type: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + chunk_type + payload + struct.pack(">I", crc)


def make_png(width: int, height: int, rgb: tuple[int, int, int], comment: str) -> bytes:
    """生成极小合成 PNG；带一条 tEXt 注释，用于演示服务端元数据清理。"""
    rows: list[bytes] = []
    for y in range(height):
        row = bytearray([0])
        for x in range(width):
            boost = 0 if (x + y) % 8 == 0 else 12
            r, g, b = (min(255, c + boost) for c in rgb)
            row.extend((r, g, b))
        rows.append(bytes(row))
    raw = b"".join(rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    text = b"Comment\x00" + comment.encode("utf-8")
    return (
        PNG_SIGNATURE
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"tEXt", text)
        + _png_chunk(b"IDAT", zlib.compress(raw))
        + _png_chunk(b"IEND", b"")
    )


def _split_assignments(count: int, seed: int) -> list[str]:
    indices = list(range(count))
    random.Random(seed).shuffle(indices)
    split = ["train"] * count
    for idx in indices[36:48]:
        split[idx] = "dev"
    for idx in indices[48:]:
        split[idx] = "test"
    return split


def generate(out_dir: Path | str | None = None) -> dict[str, Any]:
    """生成教学草案与合成图到 out_dir（默认本目录 data/）；返回 summary。"""
    target = Path(out_dir) if out_dir is not None else DATA_DIR
    images_dir = target / IMAGES_NAME
    target.mkdir(parents=True, exist_ok=True)
    images_dir.mkdir(parents=True, exist_ok=True)

    rng = random.Random(GEN_SEED)
    splits = _split_assignments(DRAFT_COUNT, SPLIT_SEED)
    drafts: list[dict[str, Any]] = []
    flag_counts = {flag: 0 for flag in RISK_FLAG_ENUM}
    decision_counts = {"accept": 0, "edit": 0, "reject": 0}

    for i in range(DRAFT_COUNT):
        item = ITEMS[i % len(ITEMS)]
        draft_id = f"DA{i + 1:04d}"
        image_id = f"PA{i + 1:04d}"
        color = COLORS[i % len(COLORS)]
        condition = CONDITIONS[(i // len(COLORS)) % len(CONDITIONS)]

        # 风险标记：构造分布（空/单标记/双标记），只用固定教学枚举。
        roll = rng.random()
        flags: list[str] = []
        if roll >= 0.55:
            flags.append(RISK_FLAG_ENUM[i % len(RISK_FLAG_ENUM)])
            if roll >= 0.9:
                flags.append(RISK_FLAG_ENUM[(i + 1) % len(RISK_FLAG_ENUM)])
        for flag in flags:
            flag_counts[flag] += 1

        # 人工决策：教学构造的 gold（accept/edit/reject），不是真实卖家行为。
        if not flags:
            decision = "edit" if i % 9 == 0 else "accept"
        elif i % 6 == 0:
            decision = "reject"
        elif i % 6 == 3:
            decision = "accept"
        else:
            decision = "edit"
        decision_counts[decision] += 1

        low, high = PRICE_RANGE_YUAN[item["item_id"]]
        price_suggestion = rng.randint(low, high)

        drafts.append(
            {
                "draft_id": draft_id,
                "item_id": item["item_id"],
                "image_id": image_id,
                "attr_category": item["category"],
                "attr_color": color,
                "attr_condition": condition,
                "title_draft": f"{item['title']}（{color}·{condition}）",
                "desc_draft": (
                    f"教学构造描述：{item['category']}类二手商品，颜色{color}，成色{condition}；"
                    "非真实商品信息，以实物为准。"
                ),
                "price_suggestion": price_suggestion,
                "risk_flags": flags,
                "human_decision": decision,
                "split": splits[i],
            }
        )

        image_bytes = make_png(16, 16, COLOR_RGB[color], f"synthetic teaching image {image_id}")
        (images_dir / f"{image_id}.png").write_bytes(image_bytes)

    drafts_path = target / DRAFTS_NAME
    drafts_path.write_text(
        "\n".join(json.dumps(d, ensure_ascii=False, sort_keys=True) for d in drafts) + "\n",
        encoding="utf-8",
    )

    summary = {
        "gen_seed": GEN_SEED,
        "split_seed": SPLIT_SEED,
        "draft_count": DRAFT_COUNT,
        "image_count": DRAFT_COUNT,
        "draft_split": {
            "train": sum(1 for d in drafts if d["split"] == "train"),
            "dev": sum(1 for d in drafts if d["split"] == "dev"),
            "test": sum(1 for d in drafts if d["split"] == "test"),
        },
        "risk_flags": flag_counts,
        "risk_flag_enum": list(RISK_FLAG_ENUM),
        "human_decision": decision_counts,
        "price_suggestion_type": "int_yuan_construct",
        "license": LICENSE,
        "source": SOURCE,
        "fields": list(FIELDS),
        "example_notice": "教学夹具枚举/构造值，不是平台规则、不用于评测；不是平台真实发布或图片数据",
    }
    (target / SUMMARY_NAME).write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(generate(), ensure_ascii=False, indent=2))
