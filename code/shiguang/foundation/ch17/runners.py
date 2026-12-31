"""第 17 章：串行、线程、async 与进程池的最小运行器。"""

import asyncio
import csv
import itertools
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from pathlib import Path

from cpu_task import cpu_task
from fetch import ItemDetail, error_detail, fetch_detail, fetch_detail_async


def load_item_ids(path: Path) -> list[str]:
    """只读 item_id 列；不解析价格字段，也不做业务推断。"""
    with path.open(encoding="utf-8", newline="") as handle:
        return [row["item_id"].strip() for row in csv.DictReader(handle)]


def _sort_details(details: Iterable[ItemDetail]) -> list[ItemDetail]:
    return sorted(details, key=lambda item: item["item_id"])


def run_sequential(
    ids: Iterable[str],
    delay: float,
    fail_ids: frozenset[str] = frozenset(),
) -> list[ItemDetail]:
    """一个接一个查；前一个等完，后一个才开始。"""
    return [fetch_detail(item_id, delay, fail_ids) for item_id in ids]


def _safe_fetch(
    item_id: str,
    delay: float,
    fail_ids: frozenset[str],
) -> ItemDetail:
    """单个查询失败时返回 error 结果，不中断其他任务。"""
    try:
        return fetch_detail(item_id, delay, fail_ids)
    except Exception as exc:
        return error_detail(item_id, exc)


def run_threads(
    ids: Iterable[str],
    delay: float,
    workers: int = 8,
    fail_ids: frozenset[str] = frozenset(),
) -> list[ItemDetail]:
    """用线程池重叠等待；按 item_id 排序，结果不受完成顺序影响。"""
    results: list[ItemDetail] = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [executor.submit(_safe_fetch, item_id, delay, fail_ids) for item_id in ids]
        for future in as_completed(futures):
            results.append(future.result())
    return _sort_details(results)


async def _fetch_safe_async(
    item_id: str,
    delay: float,
    fail_ids: frozenset[str],
) -> ItemDetail:
    try:
        return await fetch_detail_async(item_id, delay, fail_ids)
    except Exception as exc:
        return error_detail(item_id, exc)


async def _run_async(
    ids: list[str],
    delay: float,
    fail_ids: frozenset[str],
) -> list[ItemDetail]:
    details = await asyncio.gather(
        *(_fetch_safe_async(item_id, delay, fail_ids) for item_id in ids)
    )
    return _sort_details(details)


def run_async(
    ids: Iterable[str],
    delay: float,
    fail_ids: frozenset[str] = frozenset(),
) -> list[ItemDetail]:
    """在脚本里启动事件循环；不能在已有事件循环里调用。"""
    return asyncio.run(_run_async(list(ids), delay, fail_ids))


def run_sequential_cpu(ids: Iterable[str], rounds: int) -> list[int]:
    return [cpu_task(item_id, rounds) for item_id in ids]


def run_threads_cpu(
    ids: Iterable[str],
    rounds: int,
    workers: int = 4,
) -> list[int]:
    """线程版 CPU 任务；受 GIL 限制，通常不会比串行快。"""
    item_ids = list(ids)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(cpu_task, item_ids, itertools.repeat(rounds)))


def run_processes(
    ids: Iterable[str],
    rounds: int,
    workers: int = 4,
) -> list[int]:
    """进程版 CPU 任务；每个进程有自己的解释器和内存。"""
    item_ids = list(ids)
    with ProcessPoolExecutor(max_workers=workers) as executor:
        return list(executor.map(cpu_task, item_ids, itertools.repeat(rounds)))


def summarize_details(details: Iterable[ItemDetail]) -> tuple[int, int]:
    """返回 (成功数, 失败数)。"""
    items = list(details)
    ok = sum(1 for item in items if item.get("status") == "ok")
    return ok, len(items) - ok
