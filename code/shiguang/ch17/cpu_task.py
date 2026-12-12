"""第 17 章：纯 Python CPU 密集任务，用来对比线程与进程。"""


def cpu_task(item_id: str, rounds: int) -> int:
    """确定性的整数循环；规模由 rounds 控制，只用于本章基准。"""
    seed = sum(ord(ch) for ch in item_id)
    total = 0
    for index in range(rounds):
        total = (total + index * seed) % 1_000_003
    return total
