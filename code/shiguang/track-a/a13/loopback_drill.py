"""A13 本机进程与回环服务实验：只监听 127.0.0.1，不访问外网、不调用模型/API。

三个子命令（都针对真实子进程 `mini_service.py`，不是在当前进程里起线程）：
- loopback：子进程启动最小服务（`--port 0` 由系统分配），读启动信息里的 pid/端口，探测 `/health`
  并记录健康响应 `version`，走优雅停机后记录退出码、日志事件（`shutdown_requested`/`stopped`）
  与停机后再探不可达；另起一个子进程直接 kill，记录非零退出码与不可达，作为“进程被杀”的对照。
- port-busy：先起旧版本子进程（0.1.0）占住端口，再在同一端口起新版本（0.2.0）；新进程绑定失败
  退出，旧端口仍返回 0.1.0，用来演示“端口被占 / 旧进程未停导致版本没切换”。
- fallback：不监听端口，只读公共模块的健康状态夹具并标记 skip（模拟/配置兜底；skip 不算通过）。

复用公共模块 `code/shiguang/common/docker-linux/` 的 mini_service 与 health_check，不重造服务。
说明：A5 的 FastAPI 服务健康端点是 `/healthz`，公共演练服务 `mini_service.py` 的端点是 `/health`；
本脚本演练的是后者，发布清单里写的是 A5 的 `/healthz`，两者不是同一服务。
环境禁止监听端口时（PermissionError、EACCES/EPERM、Windows WinError 10013）返回 `status="skip"`
与原因；`skip` 退出 0 只表示演练未执行（兜底），**不算通过**，是否通过以 `status == "pass"` 为准。
参数/输入错误退出 2；实测失败退出 1。
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
COMMON = BASE.parents[1] / "common" / "docker-linux"
FIXTURES = COMMON / "fixtures"
DEFAULT_LOG = BASE / "out" / "drill.log"
FIXTURE_NOTICE = "构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
PERMISSION_MARKERS = (
    "PermissionError",
    "WinError 10013",
    "Errno 10013",
    "An attempt was made to access a socket",
    "permission denied",
    "forbidden by its access permissions",
)


@dataclass
class ChildService:
    proc: subprocess.Popen[str]
    pid: int
    port: int
    version: str
    log_path: str | None = None


class ListenDenied(RuntimeError):
    """子进程因环境权限禁止监听/绑定 127.0.0.1 而未能启动。"""


class StartFailed(RuntimeError):
    """子进程启动失败（非权限原因，如端口被占）；携带退出码与 stderr 摘要。"""

    def __init__(self, message: str, returncode: int, stderr: str) -> None:
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


def _import_common() -> tuple[Any, Any]:
    if not (COMMON / "mini_service.py").exists():
        raise FileNotFoundError(f"未找到公共模块 docker-linux：{COMMON}")
    if str(COMMON) not in sys.path:
        sys.path.insert(0, str(COMMON))
    import common  # type: ignore[import-not-found]
    import health_check  # type: ignore[import-not-found]

    return common, health_check


def _skip_payload(mode: str, reason: str) -> dict[str, Any]:
    return {
        "command": "loopback_drill",
        "mode": mode,
        "status": "skip",
        "reason": reason,
        "note": FIXTURE_NOTICE,
    }


def _stderr_permission_denied(stderr: str) -> bool:
    lowered = stderr.lower()
    return any(marker.lower() in lowered for marker in PERMISSION_MARKERS)


def _read_log_lines(log_path: str | Path) -> list[dict[str, Any]]:
    path = Path(log_path)
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError:
            rows.append({"raw": raw[:80]})
            continue
        if isinstance(item, dict):
            rows.append(item)
    return rows


def _log_events(rows: list[dict[str, Any]]) -> list[str]:
    events: list[str] = []
    for item in rows:
        if "event" in item:
            events.append(str(item["event"]))
        elif "route" in item:
            events.append(str(item["route"]))
    return events


def _start_service(port: int = 0, version: str = "0.2.0", log_path: str | Path | None = None) -> ChildService:
    """启动 `mini_service.py` 子进程并等它打印 started JSON；区分权限拒绝与启动失败。"""

    cmd = [
        sys.executable,
        str(COMMON / "mini_service.py"),
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "--version",
        version,
        "--env",
        "a13",
        "--stop-on-stdin-eof",
    ]
    if log_path is not None:
        cmd += ["--log", str(log_path)]
    creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0
    proc = subprocess.Popen(
        cmd,
        cwd=str(COMMON),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        creationflags=creationflags,
    )
    line = proc.stdout.readline() if proc.stdout else ""
    try:
        info = json.loads(line) if line.strip() else {}
    except json.JSONDecodeError:
        info = {}
    if not isinstance(info, dict) or info.get("event") != "started":
        stderr_text = ""
        try:
            _, stderr_text = proc.communicate(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            _, stderr_text = proc.communicate(timeout=5)
        rc = proc.returncode if proc.returncode is not None else -1
        if _stderr_permission_denied(stderr_text or ""):
            raise ListenDenied((stderr_text or "").strip()[-200:])
        raise StartFailed(f"mini_service 未启动，退出码 {rc}", rc, (stderr_text or "")[-300:])
    return ChildService(
        proc=proc,
        pid=int(info.get("pid", 0)),
        port=int(info.get("port", port)),
        version=version,
        log_path=str(log_path) if log_path else None,
    )


def _wait_healthy(health_check: Any, url: str, timeout: float = 3.0) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    probe: dict[str, Any] = {"reachable": False}
    while time.monotonic() < deadline:
        probe = health_check.probe_once(url, 0.5)
        if probe.get("reachable") and probe.get("http_status") == 200:
            return probe
        time.sleep(0.05)
    return probe


def _stop_graceful(child: ChildService) -> int:
    """请求子进程优雅停机并等退出：关闭其标准输入触发 EOF（跨平台确定），超时再发信号。"""
    proc = child.proc
    if proc.poll() is not None:
        return int(proc.returncode)
    if proc.stdin is not None:
        try:
            proc.stdin.close()
        except OSError:
            pass
    try:
        return int(proc.wait(timeout=4))
    except subprocess.TimeoutExpired:
        if os.name == "nt" and hasattr(signal, "CTRL_BREAK_EVENT"):
            proc.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            proc.terminate()
    try:
        return int(proc.wait(timeout=4))
    except subprocess.TimeoutExpired:
        proc.kill()
        return int(proc.wait(timeout=6))


def _kill(child: ChildService) -> int:
    proc = child.proc
    if proc.poll() is not None:
        return int(proc.returncode)
    proc.kill()
    return int(proc.wait(timeout=6))


def _cleanup(*children: ChildService | None) -> None:
    for child in children:
        if child is None:
            continue
        try:
            if child.proc.poll() is None:
                child.proc.kill()
                child.proc.wait(timeout=5)
        except Exception:  # noqa: BLE001 - 清理阶段尽力而为，不掩盖主结果
            pass


def run_loopback(log_path: str | Path = DEFAULT_LOG) -> dict[str, Any]:
    common, health_check = _import_common()
    contract = common.load_contract(FIXTURES / "contract.json")
    log_file = Path(log_path)
    try:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        log_file.write_text("", encoding="utf-8")
    except OSError as exc:
        return {
            "command": "loopback_drill",
            "mode": "loopback",
            "status": "fail",
            "error": f"无法写入日志文件 {log_file}：{type(exc).__name__}: {exc}",
            "reason": "日志目录不可写；请用 --log 指向有写权限的路径，或改用 fallback",
            "note": FIXTURE_NOTICE,
        }
    graceful_child: ChildService | None = None
    killed_child: ChildService | None = None
    try:
        try:
            graceful_child = _start_service(port=0, version="0.2.0", log_path=log_file)
        except ListenDenied as exc:
            return _skip_payload(
                "loopback",
                f"环境禁止监听 127.0.0.1 端口（{exc}）；改用 fallback 的夹具/模拟路径，skip 不算通过",
            )
        except StartFailed as exc:
            return {
                "command": "loopback_drill",
                "mode": "loopback",
                "status": "fail",
                "error": str(exc),
                "reason": "回环服务未能启动（非权限原因）；检查 mini_service.py 与日志目录后重试",
                "returncode": exc.returncode,
                "note": FIXTURE_NOTICE,
            }
        url = f"http://127.0.0.1:{graceful_child.port}/health"
        probe = _wait_healthy(health_check, url)
        health = health_check.run_health(None, url, contract) if probe.get("reachable") else {"status": "fail"}
        time.sleep(0.05)
        exit_code = _stop_graceful(graceful_child)
        after_stop = health_check.probe_once(url, 0.5)
        log_rows = _read_log_lines(log_file)
        log_events = _log_events(log_rows)
        log_fields = sorted({key for row in log_rows if "route" in row for key in row.keys()})

        try:
            killed_child = _start_service(port=0, version="0.2.0")
        except ListenDenied as exc:
            return _skip_payload(
                "loopback",
                f"环境禁止监听 127.0.0.1 端口（{exc}）；改用 fallback 的夹具/模拟路径，skip 不算通过",
            )
        except StartFailed as exc:
            return {
                "command": "loopback_drill",
                "mode": "loopback",
                "status": "fail",
                "error": str(exc),
                "reason": "第二个回环服务（killed 对照）未能启动（非权限原因）",
                "returncode": exc.returncode,
                "note": FIXTURE_NOTICE,
            }
        killed_url = f"http://127.0.0.1:{killed_child.port}/health"
        killed_probe = _wait_healthy(health_check, killed_url)
        killed_code = _kill(killed_child)
        killed_after = health_check.probe_once(killed_url, 0.5)

        version_seen = probe.get("version")
        passed = (
            probe.get("reachable") is True
            and health.get("status") == "ok"
            and version_seen == "0.2.0"
            and exit_code == 0
            and after_stop.get("reachable") is False
            and "shutdown_requested" in log_events
            and "stopped" in log_events
            and killed_probe.get("reachable") is True
            and killed_code != 0
            and killed_after.get("reachable") is False
        )
        return {
            "command": "loopback_drill",
            "mode": "loopback",
            "status": "pass" if passed else "fail",
            "host": "127.0.0.1",
            "pid": graceful_child.pid,
            "port": graceful_child.port,
            "version": version_seen,
            "health": {"status": health.get("status"), "failed": health.get("failed", [])},
            "exit_code": exit_code,
            "stopped_reachable": after_stop.get("reachable"),
            "log_path": str(log_file),
            "log_events": log_events,
            "log_fields": log_fields,
            "log_count": len([row for row in log_rows if "route" in row]),
            "killed": {
                "pid": killed_child.pid,
                "returncode": killed_code,
                "reachable_after": killed_after.get("reachable"),
            },
            "note": FIXTURE_NOTICE,
        }
    finally:
        _cleanup(graceful_child, killed_child)


def run_port_busy() -> dict[str, Any]:
    _common, health_check = _import_common()
    old_child: ChildService | None = None
    try:
        try:
            old_child = _start_service(port=0, version="0.1.0")
        except ListenDenied as exc:
            return _skip_payload(
                "port-busy",
                f"环境禁止绑定 127.0.0.1 端口（{exc}）；无法演示端口被占，skip 不算通过",
            )
        except StartFailed as exc:
            return {
                "command": "loopback_drill",
                "mode": "port-busy",
                "status": "fail",
                "error": str(exc),
                "reason": "旧版本回环服务未能启动（非权限原因）；无法演示端口被占与版本未切换",
                "returncode": exc.returncode,
                "note": FIXTURE_NOTICE,
            }
        port = old_child.port
        old_pid = old_child.pid
        old_url = f"http://127.0.0.1:{port}/health"
        old_probe = _wait_healthy(health_check, old_url)
        old_version = old_probe.get("version")
        second_returncode: int | None = None
        second_error = ""
        new_child: ChildService | None = None
        try:
            new_child = _start_service(port=port, version="0.2.0")
        except ListenDenied as exc:
            return _skip_payload(
                "port-busy",
                f"环境禁止绑定 127.0.0.1 端口（{exc}）；无法演示端口被占，skip 不算通过",
            )
        except StartFailed as exc:
            second_returncode = exc.returncode
            second_error = exc.stderr or str(exc)
        if new_child is not None:
            _cleanup(new_child)
            new_child = None
            second_returncode = 0
        still = health_check.probe_once(old_url, 1.0)
        version_after = still.get("version")
        old_exit_code = _stop_graceful(old_child)
        old_child = None
        busy = second_returncode not in (None, 0) and still.get("reachable") is True and version_after == old_version
        return {
            "command": "loopback_drill",
            "mode": "port-busy",
            "status": "pass" if busy else "fail",
            "port": port,
            "old_pid": old_pid,
            "old_version": old_version,
            "connect_probe_succeeded": bool(old_probe.get("reachable")),
            "second_returncode": second_returncode,
            "second_error": second_error,
            "version_after": version_after,
            "port_busy_detected": busy,
            "evidence": (
                [
                    f"第二进程在端口 {port} 绑定失败，退出码 {second_returncode}",
                    f"旧进程仍在监听，健康响应 version={version_after}",
                ]
                if busy
                else [second_error]
            ),
            "hints": [
                "先查端口占用（哪个进程在听该端口）",
                "再查旧进程是否未停（对比 pid、启动日志与响应里的版本）",
            ],
            "old_exit_code": old_exit_code,
            "note": FIXTURE_NOTICE,
        }
    finally:
        _cleanup(old_child)


def run_fallback(fixture_path: str | Path | None = None) -> dict[str, Any]:
    common, health_check = _import_common()
    contract = common.load_contract(FIXTURES / "contract.json")
    fixture = Path(fixture_path) if fixture_path else FIXTURES / "fixture_health.json"
    result = health_check.run_health(fixture, None, contract)
    return {
        "command": "loopback_drill",
        "mode": "fixture",
        "status": "skip",
        "reason": "未启动本机回环服务，仅做夹具/模拟兜底；skip 不算通过，不能当作回环服务实测",
        "fixture_status": result.get("status"),
        "failed": result.get("failed", []),
        "skipped": result.get("skipped", []),
        "note": FIXTURE_NOTICE,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A13 本机进程与回环服务实验（只连 127.0.0.1）")
    sub = parser.add_subparsers(dest="mode", required=True)
    loop = sub.add_parser("loopback", help="起停本机回环最小服务子进程并探测健康状态")
    loop.add_argument("--log", default=str(DEFAULT_LOG))
    sub.add_parser("port-busy", help="用旧服务进程占端口演示端口被占与版本未切换")
    fb = sub.add_parser("fallback", help="不监听端口，只读夹具并标 skip")
    fb.add_argument("--fixture", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.mode == "loopback":
            result = run_loopback(args.log)
        elif args.mode == "port-busy":
            result = run_port_busy()
        else:
            result = run_fallback(args.fixture)
    except (FileNotFoundError, ValueError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result.get("status") == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
