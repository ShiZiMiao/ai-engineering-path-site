"""第 17 章：串行、线程、async 与进程池的对比入口。"""

import asyncio
import logging
import sys
import time
from pathlib import Path

from async_patterns import async_timer, heartbeat, stream_details
from runners import (
    load_item_ids,
    run_async,
    run_processes,
    run_sequential,
    run_sequential_cpu,
    run_threads,
    run_threads_cpu,
    summarize_details,
)
from settings import cpu_rounds, cpu_workers, delay, fail_ids, workers

DATA_PATH = Path(__file__).with_name("products.csv")
logger = logging.getLogger(__name__)


def elapsed(started: float) -> float:
    return time.perf_counter() - started


def print_summary(mode: str, details: list[dict[str, str]], seconds: float) -> None:
    ok, failed = summarize_details(details)
    print(f"模式={mode} 成功={ok} 失败={failed} 总耗时={seconds:.2f}s")
    for detail in details:
        if detail["status"] != "ok":
            print(f"失败：{detail['item_id']}（{detail.get('error', '未知错误')}）")


def run_io_mode(mode: str) -> int:
    ids = load_item_ids(DATA_PATH)
    wait = delay()
    fails = fail_ids()
    if mode == "sequential":
        started = time.perf_counter()
        details = run_sequential(ids, wait, fails)
    elif mode == "threads":
        started = time.perf_counter()
        details = run_threads(ids, wait, workers(), fails)
    elif mode == "async":
        started = time.perf_counter()
        details = run_async(ids, wait, fails)
    else:
        print(f"未知模式：{mode}")
        return 2
    print_summary(mode, details, elapsed(started))
    return 0


async def _stream(ids: list[str], wait: float, fails: frozenset[str]) -> None:
    started = time.perf_counter()
    async with async_timer("stream") as state:
        async for detail in stream_details(ids, wait, fails):
            print(f"[{elapsed(started):.2f}s] {detail['item_id']} {detail['status']}")
    print(f"模式=stream 总耗时={state['elapsed']:.2f}s")


def run_stream_mode() -> int:
    ids = load_item_ids(DATA_PATH)
    asyncio.run(_stream(ids, delay(), fail_ids()))
    return 0


def run_cpu_mode() -> int:
    ids = load_item_ids(DATA_PATH)
    rounds = cpu_rounds()
    worker_count = cpu_workers()
    print(f"CPU 任务：{len(ids)} 个，rounds={rounds}")

    started = time.perf_counter()
    sequential = run_sequential_cpu(ids, rounds)
    print(f"sequential={elapsed(started):.2f}s")

    started = time.perf_counter()
    threads = run_threads_cpu(ids, rounds, worker_count)
    print(f"threads({worker_count})={elapsed(started):.2f}s")

    started = time.perf_counter()
    processes = run_processes(ids, rounds, worker_count)
    print(f"processes({worker_count})={elapsed(started):.2f}s")

    if not (sequential == threads == processes):
        logger.error("三种跑法结果不一致，请检查 CPU 任务是否确定性")
        return 1
    return 0


async def _heartbeat_demo() -> tuple[int, int]:
    async def count_ticks(use_to_thread: bool) -> int:
        stop = asyncio.Event()
        task = asyncio.create_task(heartbeat(stop, interval=0.02))
        await asyncio.sleep(0.1)
        if use_to_thread:
            await asyncio.to_thread(time.sleep, 0.3)
        else:
            time.sleep(0.3)
        stop.set()
        return await task

    blocked = await count_ticks(use_to_thread=False)
    offloaded = await count_ticks(use_to_thread=True)
    return blocked, offloaded


def run_heartbeat_mode() -> int:
    blocked, offloaded = asyncio.run(_heartbeat_demo())
    print(f"heartbeat：阻塞版 ticks={blocked}，to_thread 版 ticks={offloaded}")
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print("用法：python main.py sequential|threads|async|stream|cpu|heartbeat")
        return 2
    mode = args[0]
    if mode in {"sequential", "threads", "async"}:
        return run_io_mode(mode)
    if mode == "stream":
        return run_stream_mode()
    if mode == "cpu":
        return run_cpu_mode()
    if mode == "heartbeat":
        return run_heartbeat_mode()
    print(f"未知模式：{mode}")
    print("用法：python main.py sequential|threads|async|stream|cpu|heartbeat")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
