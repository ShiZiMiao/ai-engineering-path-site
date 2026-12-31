"""A5 异步演示 helper：对比 async 并发与在事件循环里调用阻塞函数。

供热身 demo 与测试使用；讲的是“async 是并发不是并行、不要阻塞事件循环”，
不引入真实网络或模型调用。
"""

from __future__ import annotations

import asyncio
import time
from typing import Any


async def async_pair(delay: float = 0.05) -> dict[str, Any]:
    """两个 async 任务并发等待：总耗时接近一个 delay。"""
    started = time.perf_counter()

    async def work(label: str) -> str:
        await asyncio.sleep(delay)
        return label

    results = await asyncio.gather(work("a"), work("b"))
    elapsed = time.perf_counter() - started
    return {"mode": "async_gather", "results": results, "elapsed_ms": round(elapsed * 1000, 1)}


async def blocking_call_in_event_loop(delay: float = 0.05) -> dict[str, Any]:
    """在 async def 里调用同步阻塞函数：事件循环被占住，其他协程只能排队。"""
    log: list[str] = []

    async def ticker() -> None:
        for index in range(3):
            await asyncio.sleep(0.01)
            log.append(f"tick{index}")

    async def blocker(label: str) -> None:
        log.append(f"{label}-start")
        time.sleep(delay)
        log.append(f"{label}-end")

    started = time.perf_counter()
    await asyncio.gather(ticker(), blocker("block"))
    elapsed = time.perf_counter() - started
    return {"mode": "blocking_in_event_loop", "log": log, "elapsed_ms": round(elapsed * 1000, 1)}


async def async_ticker_pair(delay: float = 0.05) -> list[str]:
    """对照用日志：两个任务都 await 时，ticker 会先于任务结束打点。"""
    log: list[str] = []

    async def ticker() -> None:
        for index in range(2):
            await asyncio.sleep(0.01)
            log.append(f"tick{index}")

    async def waiter(label: str) -> None:
        log.append(f"{label}-start")
        await asyncio.sleep(delay)
        log.append(f"{label}-end")

    await asyncio.gather(ticker(), waiter("wait"))
    return log
