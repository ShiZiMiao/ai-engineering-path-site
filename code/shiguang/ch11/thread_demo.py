"""第 11 章 Linux 练习：一个带 3 个工作线程的进程。

运行：python3 thread_demo.py

本章只用它观察 /proc/<pid>/status 里的 Threads；线程编程见第 17 章。
"""

import os
import threading
import time


def worker():
    time.sleep(60)


def main():
    pid = os.getpid()
    threads = [threading.Thread(target=worker, daemon=True) for _ in range(3)]
    for thread in threads:
        thread.start()
    print(f"PID={pid}，主线程 + 3 个工作线程，保持 60 秒", flush=True)
    print(f"active_count={threading.active_count()}", flush=True)
    try:
        time.sleep(60)
    except KeyboardInterrupt:
        print("\n收到 Ctrl+C，退出", flush=True)


if __name__ == "__main__":
    main()
