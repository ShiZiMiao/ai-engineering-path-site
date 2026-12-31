"""可选本地自检脚本：依次运行 main.py 六个子命令，打印退出码。"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent


def run(args: list[str]) -> int:
    result = subprocess.run([sys.executable, str(BASE / "main.py"), *args], cwd=str(BASE))
    return result.returncode


def main() -> int:
    cases = [
        ["config", "--env", "fixtures/fixture_env_values.env"],
        ["image"],
        ["proxy"],
        ["health"],
        ["release"],
        ["storage"],
    ]
    codes = {name[0]: run(name) for name in cases}
    print(codes)
    return 0 if all(code == 0 for code in codes.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
