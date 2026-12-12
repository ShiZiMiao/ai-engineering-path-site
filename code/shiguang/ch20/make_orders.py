"""生成第 20 章的合成订单教学样本。

数据全部是构造的，seed=42；`orders.csv` 是同一组行的提交版。
生成脚本用于说明来源与复跑，不连接平台后台，也不包含真实个人信息。
"""

from __future__ import annotations

import csv
from pathlib import Path

SEED = 42
DATA_DIR = Path(__file__).resolve().parent

# 44 个订单；前 12 个订单各有两条明细，其余各一条，共 56 条唯一明细。
ORDER_PLANS: list[tuple[str, tuple[str, ...]]] = [
    ("O0001", ("SP001", "SP002")),
    ("O0002", ("SP003", "SP004")),
    ("O0003", ("SP005", "SP006")),
    ("O0004", ("SP007", "SP008")),
    ("O0005", ("SP001", "SP003")),
    ("O0006", ("SP002", "SP004")),
    ("O0007", ("SP005", "SP007")),
    ("O0008", ("SP006", "SP008")),
    ("O0009", ("SP001", "SP005")),
    ("O0010", ("SP002", "SP006")),
    ("O0011", ("SP003", "SP007")),
    ("O0012", ("SP004", "SP008")),
    ("O0013", ("SP001",)),
    ("O0014", ("SP002",)),
    ("O0015", ("SP003",)),
    ("O0016", ("SP004",)),
    ("O0017", ("SP005",)),
    ("O0018", ("SP006",)),
    ("O0019", ("SP007",)),
    ("O0020", ("SP008",)),
    ("O0021", ("SP001",)),
    ("O0022", ("SP002",)),
    ("O0023", ("SP003",)),
    ("O0024", ("SP004",)),
    ("O0025", ("SP005",)),
    ("O0026", ("SP006",)),
    ("O0027", ("SP007",)),
    ("O0028", ("SP008",)),
    ("O0029", ("SP001",)),
    ("O0030", ("SP002",)),
    ("O0031", ("SP099",)),
    ("O0032", ("SP099",)),
    ("O0033", ("SP003",)),
    ("O0034", ("SP004",)),
    ("O0035", ("SP005",)),
    ("O0036", ("SP006",)),
    ("O0037", ("SP007",)),
    ("O0038", ("SP008",)),
    ("O0039", ("SP001",)),
    ("O0040", ("SP002",)),
    ("O0041", ("SP003",)),
    ("O0042", ("SP004",)),
    ("O0043", ("SP005",)),
    ("O0044", ("SP006",)),
]

BASE_PRICE: dict[str, int] = {
    "SP001": 280,
    "SP002": 75,
    "SP003": 420,
    "SP004": 20,
    "SP005": 40,
    "SP006": 110,
    "SP007": 200,
    "SP008": 180,
    "SP099": 50,
}

# 用 seed 做一个跨 Python 版本可复跑的简单数量选择：每 8 行出现一次 2。
QUANTITY_CYCLE = (1, 1, 1, 1, 2, 1, 1, 1)

MISSING_PRICE = {("O0005", "SP003"), ("O0018", "SP006"), ("O0025", "SP005")}
MISSING_QUANTITY = {("O0010", "SP002"), ("O0028", "SP008")}
PRICE_TEXT = {("O0004", "SP008"): "¥180", ("O0009", "SP005"): "¥40"}
QUANTITY_TEXT = {("O0011", "SP003"): "2件"}
ITEM_TEXT = {
    ("O0003", "SP006"): " SP006",
    ("O0015", "SP003"): "sp003",
    ("O0020", "SP008"): "SP008 ",
}
ORDER_TEXT = {("O0016", "SP004"): " O0016"}
STATUS_TEXT = {
    "O0003": "已完成 ",
    "O0007": " 已完成",
    "O0015": "已完成 ",
    "O0033": "已取消 ",
    "O0039": "退款中 ",
}


def quantity_for(index: int) -> int:
    """按 seed 选择基础数量；固定公式，不依赖 random 的内部实现。"""
    return QUANTITY_CYCLE[(index + SEED) % len(QUANTITY_CYCLE)]


def status_for(order_id: str) -> str | None:
    number = int(order_id[1:])
    if number <= 32:
        return "已完成"
    if number <= 38:
        return "已取消"
    if number <= 42:
        return "退款中"
    return None


def build_rows() -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    index_by_key: dict[tuple[str, str], int] = {}

    for order_id, items in ORDER_PLANS:
        for item_id in items:
            index_by_key[(order_id, item_id)] = len(rows)
            rows.append(
                {
                    "order_id": order_id,
                    "item_id": item_id,
                    "quantity": quantity_for(len(rows)),
                    "unit_price": BASE_PRICE[item_id],
                    "status": status_for(order_id),
                }
            )

    for key, index in index_by_key.items():
        order_id, item_id = key
        if key in MISSING_PRICE:
            rows[index]["unit_price"] = None
        if key in MISSING_QUANTITY:
            rows[index]["quantity"] = None
        if key in PRICE_TEXT:
            rows[index]["unit_price"] = PRICE_TEXT[key]
        if key in QUANTITY_TEXT:
            rows[index]["quantity"] = QUANTITY_TEXT[key]
        if key in ITEM_TEXT:
            rows[index]["item_id"] = ITEM_TEXT[key]
        if key in ORDER_TEXT:
            rows[index]["order_id"] = ORDER_TEXT[key]
        if order_id in STATUS_TEXT:
            rows[index]["status"] = STATUS_TEXT[order_id]

    # 4 条重复：2 条完全重复，2 条只差键的空格/大小写，规范化后重复。
    rows.append(dict(rows[index_by_key[("O0001", "SP001")]]))
    rows.append(dict(rows[index_by_key[("O0013", "SP001")]]))
    near_item = dict(rows[index_by_key[("O0002", "SP004")]])
    near_item["item_id"] = " SP004"
    rows.append(near_item)
    near_order = dict(rows[index_by_key[("O0014", "SP002")]])
    near_order["order_id"] = " O0014"
    rows.append(near_order)

    return rows


def write_csv(rows: list[dict[str, object]], path: Path) -> None:
    fieldnames = ["order_id", "item_id", "quantity", "unit_price", "status"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "" if row[key] is None else row[key] for key in fieldnames})


def main() -> None:
    rows = build_rows()
    write_csv(rows, DATA_DIR / "orders.csv")
    print(f"wrote {DATA_DIR / 'orders.csv'} rows={len(rows)} seed={SEED}")


if __name__ == "__main__":
    main()
