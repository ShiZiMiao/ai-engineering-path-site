"""第 11 章 Linux 练习：一个跑 60 秒的进程。

运行：python3 slow_task.py
按 Ctrl+C 停止；脚本捕获后以退出码 130 结束。
"""

import sys
import time


def main():
    print("开始处理，按 Ctrl+C 停止", flush=True)
    try:
        for i in range(1, 61):
            print(f"[{i:02d}] 正在处理...", flush=True)
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n收到 Ctrl+C，退出", flush=True)
        sys.exit(130)
    print("处理完成", flush=True)


if __name__ == "__main__":
    main()
