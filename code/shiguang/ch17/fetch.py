"""第 17 章：模拟远程查询；真实 HTTP 见第 23 章与方向 A 第 5 章。"""

import asyncio
import time

ItemDetail = dict[str, str]


def fetch_detail(
    item_id: str,
    delay: float,
    fail_ids: frozenset[str] = frozenset(),
) -> ItemDetail:
    """模拟一次远程查询：先等待 delay 秒，再返回中性详情。

    这是构造示例，不访问网络；真实请求、状态码与 JSON 解析在第 23 章。
    """
    time.sleep(delay)
    if item_id in fail_ids:
        raise TimeoutError(f"{item_id} 查询超时（构造示例）")
    return {"item_id": item_id, "status": "ok"}


async def fetch_detail_async(
    item_id: str,
    delay: float,
    fail_ids: frozenset[str] = frozenset(),
) -> ItemDetail:
    """异步版模拟查询；用 asyncio.sleep 让出事件循环。"""
    await asyncio.sleep(delay)
    if item_id in fail_ids:
        raise TimeoutError(f"{item_id} 查询超时（构造示例）")
    return {"item_id": item_id, "status": "ok"}


def error_detail(item_id: str, exc: Exception) -> ItemDetail:
    """把单个任务的异常转成结果，避免一个失败丢掉其他结果。"""
    return {"item_id": item_id, "status": "error", "error": str(exc)}
