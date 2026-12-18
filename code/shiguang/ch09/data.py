"""读取第 4 章以来的 8 行商品表，并提供本章两张教学构造表。

data.py 只做读取和形状检查；价格解析、建树、建图都在 main.py / structures.py。
VIEWS 与 PRICE_CHANGES 是教学构造，不是平台真实数据。
"""

import csv
from pathlib import Path

FIELDS = ("item_id", "title", "price", "condition", "category")

# 13 条教学构造浏览记录；U1-U7 是虚拟编号，不含个人信息。
VIEWS = [
    ("U1", "SP001"),
    ("U1", "SP002"),
    ("U2", "SP002"),
    ("U2", "SP003"),
    ("U3", "SP003"),
    ("U3", "SP004"),
    ("U4", "SP001"),
    ("U4", "SP004"),
    ("U5", "SP005"),
    ("U5", "SP006"),
    ("U6", "SP006"),
    ("U6", "SP007"),
    ("U7", "SP008"),
]

# 连续 7 天的价格变化，教学构造；不是平台时间序列。
PRICE_CHANGES = [12, -5, 8, -3, 15, -20, 6]


def load_rows(path):
    rows = []
    skipped = []
    with Path(path).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for line_no, raw in enumerate(reader, start=2):
            missing = []
            for field in FIELDS:
                if not (raw.get(field) or "").strip():
                    missing.append(field)
            if missing:
                item_id = (raw.get("item_id") or "?").strip()
                skipped.append(
                    {
                        "row": line_no,
                        "item_id": item_id,
                        "reason": "缺字段：" + ",".join(missing),
                    }
                )
                continue
            rows.append({field: raw[field].strip() for field in FIELDS})
    return rows, skipped
