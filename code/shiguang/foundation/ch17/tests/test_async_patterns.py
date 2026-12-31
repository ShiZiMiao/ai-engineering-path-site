"""第 17 章：async with 与 async generator 测试。"""

import asyncio

import pytest

from async_patterns import async_timer, stream_details


def test_async_timer_cleans_on_exception() -> None:
    async def run() -> dict[str, float]:
        with pytest.raises(RuntimeError, match="boom"):
            async with async_timer("demo") as state:
                raise RuntimeError("boom")
        return state

    state = asyncio.run(run())
    assert "elapsed" in state
    assert state["elapsed"] >= 0


def test_stream_details_yields_in_input_order() -> None:
    async def collect() -> list[dict[str, str]]:
        return [
            item
            async for item in stream_details(
                ["SP001", "SP002", "SP003"],
                delay=0.001,
            )
        ]

    results = asyncio.run(collect())
    assert [item["item_id"] for item in results] == ["SP001", "SP002", "SP003"]
    assert all(item["status"] == "ok" for item in results)


def test_stream_details_turns_failure_into_error_item() -> None:
    async def collect() -> list[dict[str, str]]:
        return [
            item
            async for item in stream_details(
                ["SP001", "SP007"],
                delay=0.001,
                fail_ids=frozenset({"SP007"}),
            )
        ]

    results = asyncio.run(collect())
    assert results[0]["status"] == "ok"
    assert results[1]["status"] == "error"
