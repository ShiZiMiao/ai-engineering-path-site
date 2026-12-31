"""第 18 章：保留元素类型的通用小工具。"""

from collections.abc import Callable, Iterable, Sequence
from typing import Final, TypeVar, overload

T = TypeVar("T")
D = TypeVar("D")
_MISSING: Final = object()


def index_by(items: Iterable[T], key: Callable[[T], str]) -> dict[str, T]:
    """按 key(item) 建索引；重复键时后值覆盖前值。"""
    result: dict[str, T] = {}
    for item in items:
        result[key(item)] = item
    return result


@overload
def first(items: Sequence[T]) -> T: ...


@overload
def first(items: Sequence[T], default: D) -> T | D: ...


def first(items: Sequence[T], default: object = _MISSING) -> object:
    """取第一个元素；空序列且没给默认值时抛 IndexError。"""
    if items:
        return items[0]
    if default is _MISSING:
        raise IndexError("empty sequence")
    return default
