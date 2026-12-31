"""第 17 章：串行、线程、async 与共享状态测试。"""

import asyncio
from pathlib import Path

from cpu_task import cpu_task
from fetch import fetch_detail_async
from runners import (
    load_item_ids,
    run_async,
    run_sequential,
    run_sequential_cpu,
    run_threads,
    run_threads_cpu,
    summarize_details,
)
from thread_safety import compare_counter

DATA_PATH = Path(__file__).parents[1] / "products.csv"
DELAY = 0.01


def test_load_item_ids_reads_only_ids() -> None:
    ids = load_item_ids(DATA_PATH)
    assert ids == [f"SP{index:03d}" for index in range(1, 9)]


def test_sequential_threads_async_same_results() -> None:
    ids = load_item_ids(DATA_PATH)
    sequential = run_sequential(ids, DELAY)
    threads = run_threads(ids, DELAY, workers=4)
    async_results = run_async(ids, DELAY)
    assert sequential == threads == async_results
    assert summarize_details(sequential) == (8, 0)


def test_threads_keep_other_results_when_one_fails() -> None:
    ids = load_item_ids(DATA_PATH)
    results = run_threads(ids, DELAY, workers=4, fail_ids=frozenset({"SP007"}))
    assert summarize_details(results) == (7, 1)
    failed = [item for item in results if item["status"] == "error"]
    assert failed[0]["item_id"] == "SP007"
    assert [item["item_id"] for item in results] == ids


def test_async_keeps_other_results_when_one_fails() -> None:
    ids = load_item_ids(DATA_PATH)
    results = run_async(ids, DELAY, fail_ids=frozenset({"SP007"}))
    assert summarize_details(results) == (7, 1)
    failed = [item for item in results if item["status"] == "error"]
    assert failed[0]["item_id"] == "SP007"


def test_cpu_task_is_deterministic() -> None:
    first = cpu_task("SP001", 2_000)
    second = cpu_task("SP001", 2_000)
    assert first == second
    assert first >= 0


def test_thread_cpu_matches_sequential_for_small_rounds() -> None:
    ids = ["SP001", "SP002", "SP003"]
    sequential = run_sequential_cpu(ids, 1_000)
    assert run_threads_cpu(ids, 1_000, workers=2) == sequential


def test_lock_prevents_lost_updates() -> None:
    expected, _unsafe, safe = compare_counter(workers=2, iterations=100)
    assert safe == expected


def test_async_fetch_returns_ok() -> None:
    detail = asyncio.run(fetch_detail_async("SP001", 0.001))
    assert detail == {"item_id": "SP001", "status": "ok"}
