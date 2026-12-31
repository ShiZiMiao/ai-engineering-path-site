"""C3 上线前检查单编排：只读调用公共模块 docker-linux 的六个检查，不重造检查逻辑。

依次调用：config（配置/密钥）、image（镜像构建清单）、proxy（反向代理/HTTPS）、
health（健康状态夹具）、release（发布门禁与回滚）、storage（存储上线切换检查单）。
本脚本只做编排与汇总，所有判定以公共模块输出为准；不调用 Docker、不访问外网、
不连接真实数据库。公共模块 fixtures/ 与本目录夹具都是测试夹具，不是数据集。

路径约定：命令行传入的相对路径按**调用者当前目录**（cwd）解析后转成绝对路径再交给子进程；
默认参数指向公共模块 `../../common/docker-linux/fixtures/`。
退出码：0 仅当全部子检查 `status="ok"`；1 任一子检查 `fail` 或 `ok_with_skip`/`skip`（跳过不算通过）；
2 参数/输入/公共模块缺失（`error`）。
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
COMMON = BASE.parents[1] / "common" / "docker-linux"
FIXTURES = COMMON / "fixtures"
ALL_CHECKS = ["config", "image", "proxy", "health", "release", "storage"]
FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
PATH_KEYS = {
    "contract",
    "config",
    "env_example",
    "env",
    "dockerfile",
    "dockerignore",
    "proxy",
    "health_fixture",
    "release",
    "storage",
}


def _defaults() -> dict[str, str | None]:
    return {
        "contract": str(FIXTURES / "contract.json"),
        "config": str(FIXTURES / "fixture_config.json"),
        "env_example": str(FIXTURES / "fixture_env.example"),
        "env": str(FIXTURES / "fixture_env_values.env"),
        "dockerfile": str(FIXTURES / "fixture_Dockerfile"),
        "dockerignore": str(FIXTURES / "fixture_dockerignore"),
        "tag": None,
        "proxy": str(FIXTURES / "fixture_proxy.json"),
        "health_fixture": str(FIXTURES / "fixture_health.json"),
        "release": str(FIXTURES / "fixture_release.json"),
        "storage": str(FIXTURES / "fixture_storage_plan.json"),
    }


def _resolve(value: str | None, cwd: Path) -> str | None:
    """把调用者给的相对路径按 cwd 解析为绝对路径；绝对路径保持原样。"""
    if value is None:
        return None
    path = Path(value)
    if not path.is_absolute():
        path = (cwd / path).resolve()
    return str(path)


def _build_args(check: str, paths: dict[str, str | None]) -> list[str]:
    contract = ["--contract", str(paths["contract"])]
    if check == "config":
        args = ["config", "--config", str(paths["config"]), "--env-example", str(paths["env_example"])]
        if paths.get("env"):
            args += ["--env", str(paths["env"])]
        return args + contract
    if check == "image":
        args = ["image", "--dockerfile", str(paths["dockerfile"]), "--dockerignore", str(paths["dockerignore"])]
        if paths.get("tag"):
            args += ["--tag", str(paths["tag"])]
        return args + contract
    if check == "proxy":
        return ["proxy", "--proxy", str(paths["proxy"])] + contract
    if check == "health":
        return ["health", "--fixture", str(paths["health_fixture"])] + contract
    if check == "release":
        return ["release", "--release", str(paths["release"])] + contract
    if check == "storage":
        return ["storage", "--plan", str(paths["storage"])] + contract
    raise ValueError(f"未知检查项：{check}")


def _run_one(check: str, paths: dict[str, str | None]) -> dict[str, Any]:
    main_py = COMMON / "main.py"
    if not main_py.exists():
        raise FileNotFoundError(f"未找到公共模块 docker-linux：{COMMON}")
    proc = subprocess.run(
        [sys.executable, str(main_py), *_build_args(check, paths)],
        cwd=str(COMMON),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    entry: dict[str, Any] = {"check": check, "returncode": proc.returncode}
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
        entry["parse_error"] = proc.stdout[:200]
    entry["status"] = payload.get("status", "error")
    entry["failed"] = payload.get("failed", [])
    entry["skipped"] = payload.get("skipped", [])
    entry["blocking_skips"] = payload.get("blocking_skips", [])
    if proc.returncode == 2 and proc.stderr.strip():
        entry["error"] = proc.stderr.strip()[:300]
    return entry


def overall_status(results: list[dict[str, Any]]) -> str:
    """汇总状态：error → error；任一 fail → fail；全 skip → skip；任一 ok_with_skip/skip → ok_with_skip；否则 ok。"""
    if any(item["returncode"] == 2 or item["status"] == "error" for item in results):
        return "error"
    if any(item["status"] == "fail" for item in results):
        return "fail"
    if results and all(item["status"] == "skip" for item in results):
        return "skip"
    if any(item["status"] in {"ok_with_skip", "skip"} for item in results):
        return "ok_with_skip"
    return "ok"


def exit_code_for(status: str) -> int:
    if status == "error":
        return 2
    if status == "ok":
        return 0
    return 1


def run_pipeline(
    checks: list[str] | None = None,
    overrides: dict[str, str | None] | None = None,
    cwd: Path | str | None = None,
) -> dict[str, Any]:
    selected = list(checks) if checks else ALL_CHECKS
    unknown = [c for c in selected if c not in ALL_CHECKS]
    if unknown:
        raise ValueError(f"未知检查项：{unknown}；可选 {ALL_CHECKS}")
    caller_cwd = Path(cwd) if cwd is not None else Path.cwd()
    paths = _defaults()
    if overrides:
        for key, value in overrides.items():
            if value is None:
                continue
            if value == "":
                # 空串按“省略此项”处理：config 的 --env 显式省略（不传），其余键回到默认。
                if key == "env":
                    paths["env"] = None
                continue
            paths[key] = _resolve(value, caller_cwd) if key in PATH_KEYS else value
    results = [_run_one(check, paths) for check in selected]
    status = overall_status(results)
    return {
        "command": "deploy_pipeline",
        "status": status,
        "checks": results,
        "summary": {
            "total": len(results),
            "ok": sum(1 for r in results if r["status"] == "ok"),
            "ok_with_skip": sum(1 for r in results if r["status"] == "ok_with_skip"),
            "fail": sum(1 for r in results if r["status"] == "fail"),
            "skip": sum(1 for r in results if r["status"] == "skip"),
            "error": sum(1 for r in results if r["returncode"] == 2 or r["status"] == "error"),
        },
        "note": FIXTURE_NOTICE,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="C3 上线前检查单编排（只读调用公共模块 docker-linux 夹具）")
    parser.add_argument("--checks", default=",".join(ALL_CHECKS), help=f"逗号分隔，可选 {ALL_CHECKS}")
    parser.add_argument("--config")
    parser.add_argument("--env-example")
    parser.add_argument("--env")
    parser.add_argument("--dockerfile")
    parser.add_argument("--dockerignore")
    parser.add_argument("--tag")
    parser.add_argument("--proxy")
    parser.add_argument("--health-fixture")
    parser.add_argument("--release")
    parser.add_argument("--storage")
    parser.add_argument("--out", default=None, help="可选：把汇总 JSON 写到该路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    checks = [item.strip() for item in args.checks.split(",") if item.strip()]
    overrides = {
        "config": args.config,
        "env_example": args.env_example,
        "env": args.env,
        "dockerfile": args.dockerfile,
        "dockerignore": args.dockerignore,
        "tag": args.tag,
        "proxy": args.proxy,
        "health_fixture": args.health_fixture,
        "release": args.release,
        "storage": args.storage,
    }
    try:
        result = run_pipeline(checks, overrides, cwd=Path.cwd())
    except (FileNotFoundError, ValueError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return exit_code_for(result["status"])


if __name__ == "__main__":
    raise SystemExit(main())
