"""第 17 章：CLI 入口与进程池烟雾测试。"""

import os
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).parents[1]


def clean_env() -> dict[str, str]:
    env = {
        **os.environ,
        "SHIGUANG_DELAY": "0.001",
        "SHIGUANG_WORKERS": "4",
        "SHIGUANG_CPU_WORKERS": "2",
        "SHIGUANG_CPU_ROUNDS": "10000",
        "SHIGUANG_FAIL_IDS": "",
    }
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_cli(mode: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "main.py", mode],
        cwd=PROJECT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env if env is not None else clean_env(),
        check=False,
    )


def test_sequential_mode() -> None:
    result = run_cli("sequential")
    assert result.returncode == 0
    assert "模式=sequential 成功=8 失败=0" in result.stdout


def test_threads_mode_reports_injected_failure() -> None:
    result = run_cli(
        "threads",
        env={**clean_env(), "SHIGUANG_FAIL_IDS": "SP007"},
    )
    assert result.returncode == 0
    assert "模式=threads 成功=7 失败=1" in result.stdout
    assert "失败：SP007" in result.stdout


def test_async_mode() -> None:
    result = run_cli("async")
    assert result.returncode == 0
    assert "模式=async 成功=8 失败=0" in result.stdout


def test_stream_mode_prints_each_item() -> None:
    result = run_cli("stream")
    assert result.returncode == 0
    for index in range(1, 9):
        assert f"SP{index:03d} ok" in result.stdout
    assert "模式=stream 总耗时=" in result.stdout


def test_cpu_mode_smoke() -> None:
    result = run_cli("cpu")
    assert result.returncode == 0
    assert "CPU 任务：8 个" in result.stdout
    assert "sequential=" in result.stdout
    assert "threads(2)=" in result.stdout
    assert "processes(2)=" in result.stdout


def test_heartbeat_mode_smoke() -> None:
    result = run_cli("heartbeat")
    assert result.returncode == 0
    assert "heartbeat：阻塞版 ticks=" in result.stdout
    assert "to_thread 版 ticks=" in result.stdout
