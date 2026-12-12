"""读取商品 CSV，保留 5 个字段的原始记录。

data.py 只做读取和形状检查；价格解析与算法都在 main.py / algorithms.py。
"""

import csv
from pathlib import Path

FIELDS = ("item_id", "title", "price", "condition", "category")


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
