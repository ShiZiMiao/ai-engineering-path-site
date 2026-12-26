"""第 17 章：async with 与 async generator 的最小实现。"""

import asyncio
import logging
import time
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager

from fetch import ItemDetail, error_detail, fetch_detail_async

logger = logging.getLogger(__name__)


@asynccontextmanager
async def async_timer(name: str) -> AsyncIterator[dict[str, float]]:
    """异步计时器；退出时记录 elapsed，异常继续向外抛。"""
    state: dict[str, float] = {}
    started = time.perf_counter()
    try:
        yield state
    finally:
        state["elapsed"] = time.perf_counter() - started
        logger.info("%s 用时 %.1f ms", name, state["elapsed"] * 1000)


async def stream_details(
    ids: Iterable[str],
    delay: float,
    fail_ids: frozenset[str] = frozenset(),
) -> AsyncIterator[ItemDetail]:
    """逐个产出查询结果；方向 A 的 SSE 会复用这种“边等边产出”的形状。"""
    for item_id in ids:
        try:
            yield await fetch_detail_async(item_id, delay, fail_ids)
        except Exception as exc:
            yield error_detail(item_id, exc)


async def heartbeat(stop: asyncio.Event, interval: float = 0.05) -> int:
    """每 interval 秒加一次；用来观察事件循环有没有被堵住。"""
    count = 0
    while not stop.is_set():
        await asyncio.sleep(interval)
        count += 1
    return count
