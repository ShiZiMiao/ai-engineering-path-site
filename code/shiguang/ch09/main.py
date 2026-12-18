"""第 9 章综合演示：链表、BST、共同浏览图和 1D DP。

运行：python main.py
"""

from pathlib import Path

from data import PRICE_CHANGES, VIEWS, load_rows
from structures import (
    bfs_order,
    bst_contains,
    bst_search,
    build_bst,
    build_graph,
    count_components,
    dfs_order,
    from_list,
    height,
    inorder,
    level_order,
    max_gain,
    reverse,
    to_list,
)

DATA_PATH = Path(__file__).with_name("products.csv")


def parse_price(text):
    text = text.strip()
    if text in ("", "面议"):
        return None
    text = text.removeprefix("￥")
    text = text.removesuffix("元")
    text = text.replace(",", "")
    try:
        value = float(text)
    except ValueError:
        return None
    if value < 0:
        return None
    return value


def main():
    try:
        rows, skipped = load_rows(DATA_PATH)
    except OSError as exc:
        print(f"读取失败：{exc}")
        return

    total_rows = len(rows) + len(skipped)
    pairs = []
    for line_no, row in enumerate(rows, start=2):
        price = parse_price(row["price"])
        if price is None:
            skipped.append(
                {
                    "row": line_no,
                    "item_id": row["item_id"],
                    "reason": f"价格无法解析：{row['price']}",
                }
            )
        else:
            pairs.append((price, row["item_id"]))

    print(f"读取 {total_rows} 行商品，{len(pairs)} 件有有效价格")
    for item in skipped:
        reason = item["reason"].removeprefix("价格无法解析：")
        print(f"跳过：{item['item_id']}（{reason}）")

    values = ["SP001", "SP002", "SP003"]
    head = from_list(values)
    print(f"链表：{to_list(head)} -> 反转 -> {to_list(reverse(head))}")

    root = build_bst(pairs)
    inorder_pairs = inorder(root)
    inorder_prices = [price for price, _ in inorder_pairs]
    sorted_prices = sorted(price for price, _ in pairs)
    print("BST 中序价格：" + " ".join(f"{price:.1f}" for price in inorder_prices))
    print(f"BST 中序对照 sorted()：{inorder_prices == sorted_prices}")

    level_prices = [price for price, _ in level_order(root)]
    print("BST 层序价格：" + " ".join(f"{price:.1f}" for price in level_prices))
    print(f"BST 层数：{height(root)}")

    found = bst_search(root, 120.0)
    if found is None:
        print("查找 120.0：False")
    else:
        print(f"查找 120.0：True（{found[1]}）")
    print(f"查找 100.0：{bst_contains(root, 100.0)}")

    graph = build_graph(VIEWS)
    print(f"图节点数：{len(graph)}")
    print(f"图 BFS（SP001）：{bfs_order(graph, 'SP001')}")
    print(f"图 DFS（SP001）：{dfs_order(graph, 'SP001')}")
    print(f"连通分量：{count_components(graph)}")

    # 这条固定教学序列的最大区间是第 1–5 天；换序列时要重新核对。
    print(f"最大连续涨幅：{max_gain(PRICE_CHANGES)}（第 1–5 天）")


if __name__ == "__main__":
    main()
