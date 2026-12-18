"""第 11 章 Linux 练习：分配约 50 MB 内存并保持 60 秒。

运行：python3 mem_demo.py
Linux 上运行后，用 ps 或 /proc/<pid>/status 观察 RSS。
"""

import os
import time
from pathlib import Path

MB = 1024 * 1024


def read_status():
    """从 /proc 读取本进程的内存和线程信息；非 Linux 系统给出说明。"""
    path = Path(f"/proc/{os.getpid()}/status")
    if not path.exists():
        return "当前系统没有 /proc；在 Linux 上运行才能看到 VmRSS 与 Threads。"
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("VmRSS:", "VmSize:", "Threads:")):
            lines.append(line)
    return "\n".join(lines)


def main():
    pid = os.getpid()
    block = bytearray(50 * MB)
    # 逐页写入，让页面真正进入物理内存；不写入时可能仍是共享零页。
    for offset in range(0, len(block), 4096):
        block[offset] = 1
    print(f"PID={pid}，已分配并触碰 {len(block) // MB} MB，保持 60 秒", flush=True)
    print(read_status(), flush=True)
    try:
        time.sleep(60)
    except KeyboardInterrupt:
        print("\n收到 Ctrl+C，退出", flush=True)


if __name__ == "__main__":
    main()
