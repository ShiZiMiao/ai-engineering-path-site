"""第 17 章：共享计数器竞态与 Lock 的最小演示。"""

import threading
import time


def compare_counter(workers: int = 4, iterations: int = 2000) -> tuple[int, int, int]:
    """返回 (期望值, 无锁结果, 加锁结果)。

    time.sleep(0) 是构造手段：主动让出 GIL，放大竞态。
    真实代码不要在锁里 sleep；这里只为让丢失更新稳定出现。
    """
    expected = workers * iterations
    unsafe = [0]
    safe = [0]
    lock = threading.Lock()

    def unsafe_work() -> None:
        for _ in range(iterations):
            value = unsafe[0]
            time.sleep(0)
            unsafe[0] = value + 1

    def safe_work() -> None:
        for _ in range(iterations):
            with lock:
                value = safe[0]
                time.sleep(0)
                safe[0] = value + 1

    threads = [threading.Thread(target=unsafe_work) for _ in range(workers)]
    threads += [threading.Thread(target=safe_work) for _ in range(workers)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return expected, unsafe[0], safe[0]
