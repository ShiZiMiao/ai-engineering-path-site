from algorithms import (
    find_pair_sum,
    find_pair_sum_sorted,
    has_duplicate_title,
    longest_window_under,
    lower_bound,
    merge_sorted,
    recursive_total,
)

PRICES = [300.0, 80.0, 450.0, 25.0, 45.0, 120.0, 199.0]
SORTED = [25.0, 45.0, 80.0, 120.0, 199.0, 300.0, 450.0]


class Tagged:
    """排序时被视为相等、但仍能看出左右来源的测试对象。"""

    def __init__(self, name):
        self.name = name

    def __lt__(self, other):
        return False

    def __le__(self, other):
        return True


def test_has_duplicate_title():
    assert has_duplicate_title([]) is False
    assert has_duplicate_title(["键盘", "耳机", "书桌"]) is False
    assert has_duplicate_title(["键盘", "耳机", "键盘"]) is True


def test_find_pair_sum():
    pair = find_pair_sum(SORTED, 570)
    assert pair is not None
    assert sorted(pair) == [120.0, 450.0]


def test_find_pair_sum_does_not_reuse_one_item():
    assert find_pair_sum([2.0, 3.0], 4.0) is None
    assert find_pair_sum([2.0, 2.0], 4.0) == (2.0, 2.0)


def test_find_pair_sum_no_solution():
    assert find_pair_sum(SORTED, 600) is None
    assert find_pair_sum([], 10) is None


def test_find_pair_sum_sorted():
    pair = find_pair_sum_sorted(SORTED, 570)
    assert pair is not None
    assert sorted(pair) == [120.0, 450.0]
    assert find_pair_sum_sorted(SORTED, 600) is None
    assert find_pair_sum_sorted([2.0, 2.0], 4.0) == (2.0, 2.0)


def test_longest_window_under():
    assert longest_window_under(PRICES, 500) == 4
    assert longest_window_under(PRICES, 200) == 3
    assert longest_window_under([], 500) == 0
    assert longest_window_under([600.0, 700.0], 500) == 0


def test_lower_bound_edges():
    assert lower_bound([], 10) == 0
    assert lower_bound([10.0, 20.0, 30.0], 5) == 0
    assert lower_bound([10.0, 20.0, 30.0], 40) == 3
    assert lower_bound([10.0, 20.0, 30.0], 20) == 1
    assert lower_bound([10.0], 10) == 0
    assert lower_bound([10.0], 11) == 1


def test_lower_bound_duplicates():
    assert lower_bound([10.0, 20.0, 20.0, 30.0], 20) == 1
    assert lower_bound([10.0, 20.0, 20.0, 30.0], 21) == 3


def test_merge_sorted():
    left = [25.0, 80.0, 199.0, 450.0]
    right = [45.0, 120.0, 300.0]
    assert merge_sorted(left, right) == SORTED
    assert merge_sorted([1.0, 3.0], [1.0, 2.0]) == [1.0, 1.0, 2.0, 3.0]

    # 相等时取左边：把 <= 改成 <，下面这条会失败。
    merged = merge_sorted([Tagged("left")], [Tagged("right")])
    assert [item.name for item in merged] == ["left", "right"]


def test_merge_sorted_empty():
    assert merge_sorted([], []) == []
    assert merge_sorted([1.0], []) == [1.0]
    assert merge_sorted([], [2.0]) == [2.0]


def test_recursive_total():
    assert recursive_total([]) == 0.0
    assert recursive_total([300.0]) == 300.0
    assert recursive_total(PRICES) == 1219.0
    assert recursive_total(PRICES) == sum(PRICES)


def test_recursive_total_start():
    assert recursive_total([300.0, 80.0], start=1) == 80.0
    assert recursive_total([300.0, 80.0], start=2) == 0.0
