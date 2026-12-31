"""第 8 章的算法函数：查重、配对、滑窗、二分、归并、递归。

只接收列表，不碰文件，方便单测；文件读取在 data.py，流程在 main.py。
"""


def has_duplicate_title(titles):
    seen = set()
    for title in titles:
        if title in seen:
            return True
        seen.add(title)
    return False


def find_pair_sum(prices, target):
    seen = set()
    for price in prices:
        need = target - price
        if need in seen:
            return need, price
        seen.add(price)
    return None


def find_pair_sum_sorted(prices, target):
    left = 0
    right = len(prices) - 1
    while left < right:
        total = prices[left] + prices[right]
        if total == target:
            return prices[left], prices[right]
        if total < target:
            left += 1
        else:
            right -= 1
    return None


def longest_window_under(prices, budget):
    left = 0
    total = 0.0
    best = 0
    for right, price in enumerate(prices):
        total += price
        while total > budget:
            total -= prices[left]
            left += 1
        best = max(best, right - left + 1)
    return best


def lower_bound(prices, target):
    left = 0
    right = len(prices)
    while left < right:
        mid = (left + right) // 2
        if prices[mid] < target:
            left = mid + 1
        else:
            right = mid
    return left


def merge_sorted(left, right):
    merged = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def recursive_total(prices, start=0):
    if start == len(prices):
        return 0.0
    return prices[start] + recursive_total(prices, start + 1)
