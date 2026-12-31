"""第 20 章练习起点：4 个 TODO。

参考实现分别在 clean.py、merge_demo.py；填完一个 TODO，就去掉
tests/test_practice.py 里对应测试的 skip。
"""

from __future__ import annotations

import pandas as pd


def normalize_keys(df: pd.DataFrame) -> pd.DataFrame:
    """TODO 1：order_id/item_id/status 去空格，item_id 转大写。"""
    raise NotImplementedError("TODO 1: normalize_keys")


def parse_numbers(df: pd.DataFrame) -> pd.DataFrame:
    """TODO 2：unit_price 去 ¥/逗号，quantity 去“件”，再转数值。"""
    raise NotImplementedError("TODO 2: parse_numbers")


def clean_orders(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """TODO 3：规范化、按业务键去重、转类型、补“未知”、算 amount、出报告。"""
    raise NotImplementedError("TODO 3: clean_orders")


def summarize_by_category(orders: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """TODO 4：左连接商品表，未匹配记“未匹配”，只对已完成行算 GMV。"""
    raise NotImplementedError("TODO 4: summarize_by_category")
