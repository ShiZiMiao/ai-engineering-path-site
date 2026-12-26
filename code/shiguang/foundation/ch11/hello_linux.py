"""第 11 章 Linux 练习：打印当前环境。

运行：python3 hello_linux.py
"""

import getpass
import os
import platform
import sys
from pathlib import Path


def read_os_release():
    """读取 /etc/os-release 里的发行版名称；没有这个文件时说明不是 Linux。"""
    path = Path("/etc/os-release")
    if not path.exists():
        return "非 Linux（没有 /etc/os-release）"
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("PRETTY_NAME="):
            return line.split("=", 1)[1].strip().strip('"')
    return "未知发行版"


def main():
    print(f"user={getpass.getuser()}")
    print(f"cwd={os.getcwd()}")
    print(f"python={sys.version_info.major}.{sys.version_info.minor}")
    print(f"cpu={os.cpu_count()}")
    print(f"os={read_os_release()}")
    print(f"platform={platform.platform()}")


if __name__ == "__main__":
    main()
