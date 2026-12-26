"""第 18 章练习起点：补全三个函数后去掉 test_practice.py 的 skip。"""

from collections.abc import Iterable
from pathlib import Path

from models import Product, RawRow


def parse_raw(row: dict[str, str | None]) -> RawRow:
    """TODO 1：校验 5 个字段并返回 RawRow。"""
    raise NotImplementedError


class JsonSource:
    """TODO 2：读 JSON 数组，让 rows() 满足 RowSource。"""

    def __init__(self, path: Path) -> None:
        self.path = path

    def rows(self) -> Iterable[RawRow]:
        raise NotImplementedError


def group_by_category(products: Iterable[Product]) -> dict[str, list[Product]]:
    """TODO 3：按 category 分组，保留元素类型，不用 Any。"""
    raise NotImplementedError
