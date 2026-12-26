"""对比“两层循环查重”和“set 查重”的增长趋势。

运行：python benchmark.py
"""

import random
import time

from algorithms import has_duplicate_title

SIZES = (500, 1000, 2000, 4000)
WORDS = ("键盘", "耳机", "书桌", "台灯", "沙发", "教材", "厨具", "显示器")


def make_titles(n, seed=42):
    rng = random.Random(seed)
    # 编号保证标题互不重复，让两层循环跑满 n*(n-1)/2 次比较。
    return [f"商品-{index:06d}-{rng.choice(WORDS)}" for index in range(n)]


def nested_has_duplicate(titles):
    for i in range(len(titles)):
        for j in range(i + 1, len(titles)):
            if titles[i] == titles[j]:
                return True
    return False


def measure(func, titles, repeat):
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        func(titles)
        elapsed = time.perf_counter() - start
        best = min(best, elapsed)
    return best * 1000


def pair_count(n):
    return n * (n - 1) // 2


def main():
    print("n\t两层比较次数\tset 查找次数\t两层(ms)\tset(ms)")
    for n in SIZES:
        titles = make_titles(n)
        nested_ms = measure(nested_has_duplicate, titles, repeat=1)
        set_ms = measure(has_duplicate_title, titles, repeat=50)
        print(f"{n}\t{pair_count(n)}\t{n}\t{nested_ms:.1f}\t{set_ms:.3f}")


if __name__ == "__main__":
    main()
