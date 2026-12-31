"""第 9 章测试：链表、BST、图和 1D DP 的边界。"""

# ruff: noqa: I001, RUF100
from pathlib import Path

import pytest

from data import PRICE_CHANGES, VIEWS, load_rows
from structures import (
    bfs_order,
    bst_contains,
    bst_insert,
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
    max_gain_bruteforce,
    postorder,
    preorder,
    prepend,
    reverse,
    to_list,
)

DATA_PATH = Path(__file__).with_name("products.csv")

PAIRS = [
    (300.0, "SP001"),
    (80.0, "SP002"),
    (450.0, "SP003"),
    (25.0, "SP004"),
    (45.0, "SP005"),
    (120.0, "SP006"),
    (199.0, "SP008"),
]


def test_from_list_empty():
    assert to_list(from_list([])) == []


def test_from_list_values():
    assert to_list(from_list([1, 2, 3])) == [1, 2, 3]


def test_prepend():
    head = prepend(from_list([2, 3]), 1)
    assert to_list(head) == [1, 2, 3]


def test_reverse():
    assert to_list(reverse(from_list([1, 2, 3]))) == [3, 2, 1]
    assert reverse(None) is None


def test_bst_inorder():
    root = build_bst(PAIRS)
    assert inorder(root) == [
        (25.0, "SP004"),
        (45.0, "SP005"),
        (80.0, "SP002"),
        (120.0, "SP006"),
        (199.0, "SP008"),
        (300.0, "SP001"),
        (450.0, "SP003"),
    ]


def test_bst_preorder_postorder():
    root = build_bst(PAIRS)
    assert [price for price, _ in preorder(root)] == [
        300.0,
        80.0,
        25.0,
        45.0,
        120.0,
        199.0,
        450.0,
    ]
    assert [price for price, _ in postorder(root)] == [
        45.0,
        25.0,
        199.0,
        120.0,
        80.0,
        450.0,
        300.0,
    ]


def test_bst_level_order():
    root = build_bst(PAIRS)
    assert [price for price, _ in level_order(root)] == [
        300.0,
        80.0,
        450.0,
        25.0,
        120.0,
        45.0,
        199.0,
    ]


def test_bst_search_and_contains():
    root = build_bst(PAIRS)
    assert bst_search(root, 120.0) == (120.0, "SP006")
    assert bst_search(root, 100.0) is None
    assert bst_contains(root, 120.0) is True
    assert bst_contains(root, 100.0) is False


def test_bst_duplicate_not_inserted():
    root = build_bst(PAIRS)
    bst_insert(root, 120.0, "SP999")
    assert len(inorder(root)) == 7


def test_bst_sorted_insertion_height():
    sorted_pairs = [
        (25.0, "SP004"),
        (45.0, "SP005"),
        (80.0, "SP002"),
        (120.0, "SP006"),
        (199.0, "SP008"),
        (300.0, "SP001"),
        (450.0, "SP003"),
    ]
    assert height(build_bst(PAIRS)) == 4
    assert height(build_bst(sorted_pairs)) == 7


def test_build_graph_nodes():
    graph = build_graph(VIEWS)
    assert len(graph) == 8
    assert graph["SP001"] == ["SP002", "SP004"]
    assert graph["SP008"] == []


def test_bfs_and_dfs():
    graph = build_graph(VIEWS)
    assert bfs_order(graph, "SP001") == ["SP001", "SP002", "SP004", "SP003"]
    assert dfs_order(graph, "SP001") == ["SP001", "SP002", "SP003", "SP004"]
    assert bfs_order(graph, "SP008") == ["SP008"]


def test_components():
    graph = build_graph(VIEWS)
    assert count_components(graph) == 3


def test_unknown_start():
    graph = build_graph(VIEWS)
    with pytest.raises(ValueError, match="起点不在图中"):
        bfs_order(graph, "SP999")
    with pytest.raises(ValueError, match="起点不在图中"):
        dfs_order(graph, "SP999")


def test_views_items_exist():
    rows, _ = load_rows(DATA_PATH)
    item_ids = {row["item_id"] for row in rows}
    assert len(VIEWS) == 13
    for _, item_id in VIEWS:
        assert item_id in item_ids


def test_max_gain():
    assert max_gain(PRICE_CHANGES) == 27
    assert max_gain_bruteforce(PRICE_CHANGES) == 27


def test_max_gain_edges():
    assert max_gain([3]) == 3
    assert max_gain([-5, -2, -9]) == -2
    assert max_gain_bruteforce([-5, -2, -9]) == -2
    with pytest.raises(ValueError, match="不能为空"):
        max_gain([])
    with pytest.raises(ValueError, match="不能为空"):
        max_gain_bruteforce([])


def test_bst_empty_and_single():
    assert inorder(None) == []
    assert height(None) == 0
    single = build_bst([(120.0, "SP006")])
    assert inorder(single) == [(120.0, "SP006")]
    assert height(single) == 1


def test_count_components_empty():
    assert count_components({}) == 0


def test_max_gain_bruteforce_agrees():
    cases = [[3], [-5, -2, -9], PRICE_CHANGES, [1, 2, 3], [0, -1, 2]]
    for case in cases:
        assert max_gain(case) == max_gain_bruteforce(case)
