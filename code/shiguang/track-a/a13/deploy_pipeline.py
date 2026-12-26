"""A13 上线前检查单编排：只读调用公共模块 docker-linux 的六个检查，并接入 A12 回归门禁。

依次调用：config（配置/密钥）、image（镜像构建清单）、proxy（反向代理/HTTPS）、
health（健康状态夹具）、release（发布门禁与回滚）、storage（A2 存储迁移映射检查单）。
可选 `--gate`：调用公共 evaluation 的 `gate` 对基线/候选夹具跑模型能力回归门禁，
把结果写入发布清单副本 `out/release_gated.json` 的 `regression_gate_status`，
再交给公共 `release` 检查——演示 A12 回归门禁如何接入发布门禁（先红后绿）。

本脚本只做编排、汇总与退出码映射，所有判定以公共模块输出为准；不调用 Docker、
不访问外网、不连接真实数据库、不复制公共检查逻辑。公共模块 fixtures/ 与本目录
fixtures/ 都是**构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
A2 的 SQLite 存储只以离线映射清单出现；本脚本不重跑 A2 评测、不改 A2 数据。

路径约定：命令行传入的相对路径按调用者当前目录（cwd）解析后转成绝对路径再交给子进程；
默认参数指向公共模块 `../../common/docker-linux/fixtures/`，release 默认用本目录
`fixtures/release_a13.json`，storage 默认用本目录 `fixtures/a2_migration_map.json`。
退出码：0 仅当全部子检查 `status="ok"`；1 任一子检查 `fail` 或 `ok_with_skip`/`skip`；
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
EVAL = BASE.parents[1] / "common" / "evaluation"
FIXTURES = COMMON / "fixtures"
EVAL_FIXTURES = EVAL / "fixtures"
A13_FIXTURES = BASE / "fixtures"
ALL_CHECKS = ["config", "image", "proxy", "health", "release", "storage"]
FIXTURE_NOTICE = "构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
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
        "release": str(A13_FIXTURES / "release_a13.json"),
        "storage": str(A13_FIXTURES / "a2_migration_map.json"),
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


def run_gate(
    baseline: str | Path,
    candidate: str | Path,
    cwd: Path | str | None = None,
) -> dict[str, Any]:
    """调用公共 evaluation 的回归门禁（模型能力回归评测门禁），返回其 JSON 与退出码。"""
    eval_main = EVAL / "main.py"
    if not eval_main.exists():
        raise FileNotFoundError(f"未找到公共模块 evaluation：{EVAL}")
    caller_cwd = Path(cwd) if cwd is not None else Path.cwd()
    base_arg = _resolve(str(baseline), caller_cwd)
    cand_arg = _resolve(str(candidate), caller_cwd)
    proc = subprocess.run(
        [sys.executable, str(eval_main), "gate", "--baseline", str(base_arg), "--candidate", str(cand_arg)],
        cwd=str(EVAL),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    payload: dict[str, Any] = {}
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
    status = payload.get("status", "error")
    if proc.returncode == 2 and not status:
        status = "error"
    return {
        "command": "gate",
        "status": status,
        "returncode": proc.returncode,
        "degraded": payload.get("degraded", []),
        "skipped": payload.get("skipped", []),
        "note": "模型能力回归评测门禁（不是软件回归测试）；fail 时阻断发布",
    }


def write_gated_release(
    release_path: str | Path,
    gate_status: str,
    out_path: str | Path,
) -> Path:
    """复制发布清单副本，把 `regression_gate_status` 改为回归门禁结果；不改公共夹具源。"""
    data = json.loads(Path(release_path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"发布清单顶层必须是 JSON 对象：{release_path}")
    data["regression_gate_status"] = gate_status
    data["_notice"] = FIXTURE_NOTICE
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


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
    gate: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    selected = list(checks) if checks else ALL_CHECKS
    unknown = [c for c in selected if c not in ALL_CHECKS]
    if unknown:
        raise ValueError(f"未知检查项：{unknown}；可选 {ALL_CHECKS}")
    if gate is not None and "release" not in selected:
        raise ValueError("使用 --gate 时必须包含 release 检查项")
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
    gate_result: dict[str, Any] | None = None
    if gate is not None:
        baseline = gate.get("baseline") or str(EVAL_FIXTURES / "fixture_baseline.json")
        candidate = gate.get("candidate") or str(EVAL_FIXTURES / "fixture_candidate.json")
        gate_result = run_gate(baseline, candidate, cwd=caller_cwd)
        gated_out = gate.get("out") or str(BASE / "out" / "release_gated.json")
        gated_out = _resolve(gated_out, caller_cwd)
        if gate_result["status"] == "error":
            gated = write_gated_release(paths["release"], "fail", gated_out)
        else:
            gated = write_gated_release(paths["release"], str(gate_result["status"]), gated_out)
        if gate_result["status"] == "error":
            results = [
                {"check": "gate", "returncode": 2, "status": "error", "failed": [], "skipped": [], "blocking_skips": []}
            ]
        else:
            paths["release"] = str(gated)
            results = [_run_one(check, paths) for check in selected]
    else:
        results = [_run_one(check, paths) for check in selected]
    status = overall_status(results)
    result: dict[str, Any] = {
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
    if gate_result is not None:
        result["gate"] = gate_result
        result["gated_release"] = str(gated)
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A13 上线前检查单编排（只读调用公共模块 docker-linux 夹具）")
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
    parser.add_argument("--gate", action="store_true", help="先跑公共 evaluation 回归门禁并把结果写入发布清单副本")
    parser.add_argument("--baseline", default=None, help="--gate 的基线指标报告（默认公共夹具）")
    parser.add_argument("--candidate", default=None, help="--gate 的候选指标报告（默认公共夹具）")
    parser.add_argument("--gate-out", default=None, help="发布清单副本输出路径（默认 out/release_gated.json）")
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
    gate = None
    if args.gate:
        gate = {"baseline": args.baseline, "candidate": args.candidate, "out": args.gate_out}
    try:
        result = run_pipeline(checks, overrides, cwd=Path.cwd(), gate=gate)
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
