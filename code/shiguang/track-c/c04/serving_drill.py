"""C4 部署与推理优化串场演练：只读调用公共模块 inference-deploy 的六个子命令。

依次：baseline（性能基线）→ cost（成本）→ capacity（容量）→ config（配置契约）→
select（选型对照）→ degrade（降级阶梯）。本脚本只做编排与汇总，所有判定以公共模块输出为准；
不复制公共检查逻辑，不联网、不调用推理引擎、不使用 GPU，不改公共夹具源。

两个模式：
- run：用公共夹具跑六个子命令，汇总每个阶段的 status 与退出码；
- overload：把容量/配置/降级/成本夹具复制到 `out/overload/` 副本并改小并发上限、最大输出与观测值，
  观察容量判定、配置校验与降级档位如何变化，并演示 ok_with_skip 与 fail 都退出 1。
  手工改完副本后，用 `--mode run --stages <阶段> --<阶段> out/overload/<副本>` 单阶段重跑；
  若要继续用 `--mode overload` 且保留手工改动，加 `--keep-overload`（只读已有副本、不重新生成）。

路径约定：命令行传入的相对路径按调用者当前目录（cwd）解析后转成绝对路径再交给子进程；
默认夹具指向公共模块 `../../common/inference-deploy/fixtures/`。
退出码：0 仅当所有阶段 `status="ok"`；1 任一阶段 `fail` 或 `ok_with_skip`/`skip`（跳过不算通过）；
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
COMMON = BASE.parents[1] / "common" / "inference-deploy"
FIXTURES = COMMON / "fixtures"
ALL_STAGES = ["baseline", "cost", "capacity", "config", "select", "degrade"]
FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
EXAMPLE_NOTICE = "示例参数，不是报价、不是实测；不进案例圣经、不作为业务读数/验收读数"
PATH_KEYS = {"baseline", "cost", "capacity", "config", "select", "degrade"}
OVERLOAD_DIR = BASE / "out" / "overload"


def _defaults() -> dict[str, str | None]:
    return {
        "contract": str(FIXTURES / "contract.json"),
        "baseline": str(FIXTURES / "fixture_baseline_ok.csv"),
        "cost": str(FIXTURES / "fixture_cost_params.json"),
        "capacity": str(FIXTURES / "fixture_capacity_scenario.json"),
        "config": str(FIXTURES / "fixture_config_ok.json"),
        "select": str(FIXTURES / "fixture_select_scenarios.json"),
        "degrade": str(FIXTURES / "fixture_degrade_thresholds.json"),
    }


def _resolve(value: str | None, cwd: Path) -> str | None:
    if value is None:
        return None
    path = Path(value)
    if not path.is_absolute():
        path = (cwd / path).resolve()
    return str(path)


def _build_args(stage: str, paths: dict[str, str | None]) -> list[str]:
    contract = ["--contract", str(paths["contract"])]
    if stage == "baseline":
        return ["baseline", "--input", str(paths["baseline"])] + contract
    if stage == "cost":
        return ["cost", "--params", str(paths["cost"])] + contract
    if stage == "capacity":
        return ["capacity", "--scenario", str(paths["capacity"])] + contract
    if stage == "config":
        return ["config", "--config", str(paths["config"])] + contract
    if stage == "select":
        return ["select", "--scenarios", str(paths["select"])] + contract
    if stage == "degrade":
        return ["degrade", "--thresholds", str(paths["degrade"])] + contract
    raise ValueError(f"未知阶段：{stage}")


def _run_one(stage: str, paths: dict[str, str | None]) -> dict[str, Any]:
    main_py = COMMON / "main.py"
    if not main_py.exists():
        raise FileNotFoundError(f"未找到公共模块 inference-deploy：{COMMON}")
    proc = subprocess.run(
        [sys.executable, str(main_py), *_build_args(stage, paths)],
        cwd=str(COMMON),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    entry: dict[str, Any] = {"stage": stage, "returncode": proc.returncode}
    try:
        payload = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except json.JSONDecodeError:
        payload = {}
        entry["parse_error"] = proc.stdout[:200]
    entry["status"] = payload.get("status", "error")
    entry["failed"] = payload.get("failed", [])
    entry["skipped"] = payload.get("skipped", [])
    entry["blocking_skips"] = payload.get("blocking_skips", [])
    if stage == "baseline":
        entry["n"] = payload.get("n")
        entry["timeout_rate"] = payload.get("timeout_rate")
        entry["percentiles"] = payload.get("percentiles")
    elif stage == "cost":
        entry["cost_per_unit"] = payload.get("cost_per_unit")
        entry["unit_label"] = payload.get("unit_label")
    elif stage == "capacity":
        entry["required_instances"] = payload.get("required_instances")
        entry["p95_required_instances"] = payload.get("p95_required_instances")
        entry["headroom"] = payload.get("headroom")
    elif stage == "degrade":
        entry["effective_step"] = payload.get("effective_step")
        entry["triggered_steps"] = payload.get("triggered_steps", [])
    elif stage == "select":
        entry["scenarios"] = [
            {
                "scenario_id": item.get("scenario_id"),
                "status": item.get("status"),
                "recommended_form": item.get("recommended_form"),
                "quantization": (item.get("quantization") or {}).get("quantization"),
                "quality_gate": item.get("quality_gate"),
            }
            for item in payload.get("scenarios", [])
        ]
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


def run_drill(
    stages: list[str] | None = None,
    overrides: dict[str, str | None] | None = None,
    cwd: Path | str | None = None,
) -> dict[str, Any]:
    selected = list(stages) if stages else ALL_STAGES
    unknown = [item for item in selected if item not in ALL_STAGES]
    if unknown:
        raise ValueError(f"未知阶段：{unknown}；可选 {ALL_STAGES}")
    caller_cwd = Path(cwd) if cwd is not None else Path.cwd()
    paths = _defaults()
    if overrides:
        for key, value in overrides.items():
            if value is None or value == "":
                continue
            paths[key] = _resolve(value, caller_cwd) if key in PATH_KEYS or key == "contract" else value
    results = [_run_one(stage, paths) for stage in selected]
    status = overall_status(results)
    return {
        "command": "serving_drill",
        "status": status,
        "stages": results,
        "summary": {
            "total": len(results),
            "ok": sum(1 for item in results if item["status"] == "ok"),
            "ok_with_skip": sum(1 for item in results if item["status"] == "ok_with_skip"),
            "fail": sum(1 for item in results if item["status"] == "fail"),
            "skip": sum(1 for item in results if item["status"] == "skip"),
            "error": sum(1 for item in results if item["returncode"] == 2 or item["status"] == "error"),
        },
        "note": FIXTURE_NOTICE,
    }


def prepare_overload(out_dir: Path | str | None = None) -> dict[str, str]:
    """把四个公共夹具复制到 out/overload 副本并改小参数；不修改公共夹具源。

    四个副本与子命令一一对应，互不影响：
    - capacity_overload.json → capacity：单实例吞吐 800→400、并发上限 8→1（在途并发超过聚合上限）；
    - config_overload.json → config：最大输出 512→256、并发上限 8→4（组合约束仍自洽，config 为 ok）；
    - degrade_overload.json → degrade：观测只超队列阈值（queue_ratio 0.6），只触发 queue_wait；
    - cost_no_sensitivity.json → cost：删去 sensitivity 段（ok_with_skip，退出码 1）。
    """
    target = Path(out_dir) if out_dir is not None else OVERLOAD_DIR
    target.mkdir(parents=True, exist_ok=True)

    capacity = json.loads((FIXTURES / "fixture_capacity_scenario.json").read_text(encoding="utf-8"))
    capacity["tokens_per_second"] = 400
    capacity["max_concurrency"] = 1
    cap_path = target / "capacity_overload.json"
    cap_path.write_text(json.dumps(capacity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    config = json.loads((FIXTURES / "fixture_config_ok.json").read_text(encoding="utf-8"))
    config["max_output_tokens"] = 256
    config["max_concurrency"] = 4
    config_path = target / "config_overload.json"
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    degrade = json.loads((FIXTURES / "fixture_degrade_thresholds.json").read_text(encoding="utf-8"))
    degrade["observation"] = {"queue_ratio": 0.6, "p95_total_s": 4.0, "error_rate": 0.02}
    degrade_path = target / "degrade_overload.json"
    degrade_path.write_text(json.dumps(degrade, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    cost = json.loads((FIXTURES / "fixture_cost_params.json").read_text(encoding="utf-8"))
    cost.pop("sensitivity", None)
    cost_path = target / "cost_no_sensitivity.json"
    cost_path.write_text(json.dumps(cost, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    return {
        "capacity": str(cap_path),
        "config": str(config_path),
        "degrade": str(degrade_path),
        "cost": str(cost_path),
    }


def existing_overload(out_dir: Path | str | None = None) -> dict[str, str]:
    """复用 out/overload 已有副本（配合 --keep-overload），不重写文件、不覆盖手工改动。

    四个副本缺任何一个都抛 FileNotFoundError，提示先跑一次 --mode overload 生成。
    """
    target = Path(out_dir) if out_dir is not None else OVERLOAD_DIR
    mapping = {
        "capacity": target / "capacity_overload.json",
        "config": target / "config_overload.json",
        "degrade": target / "degrade_overload.json",
        "cost": target / "cost_no_sensitivity.json",
    }
    missing = [str(path) for path in mapping.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "out/overload 下缺少副本：" + "、".join(missing) + "；先跑一次 python serving_drill.py --mode overload 生成"
        )
    return {key: str(path) for key, path in mapping.items()}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="C4 部署与推理优化串场演练（只读调用公共模块 inference-deploy 夹具）")
    parser.add_argument(
        "--mode", choices=["run", "overload"], default="run", help="run=正常夹具六阶段；overload=out/ 副本过载演练"
    )
    parser.add_argument("--stages", default=",".join(ALL_STAGES), help=f"逗号分隔，可选 {ALL_STAGES}")
    parser.add_argument("--baseline")
    parser.add_argument("--cost")
    parser.add_argument("--capacity")
    parser.add_argument("--config")
    parser.add_argument("--select")
    parser.add_argument("--degrade")
    parser.add_argument("--contract")
    parser.add_argument("--overload-dir", default=None, help="overload 副本目录（默认 out/overload）")
    parser.add_argument(
        "--keep-overload",
        action="store_true",
        help="只与 --mode overload 连用：复用 out/overload/ 已有副本，不重新生成（保留手工改动）",
    )
    parser.add_argument("--out", default=None, help="可选：把汇总 JSON 写到该路径")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    stages = [item.strip() for item in args.stages.split(",") if item.strip()]
    overrides: dict[str, str | None] = {
        "baseline": args.baseline,
        "cost": args.cost,
        "capacity": args.capacity,
        "config": args.config,
        "select": args.select,
        "degrade": args.degrade,
        "contract": args.contract,
    }
    try:
        if args.mode == "overload":
            if args.keep_overload:
                prepared = existing_overload(args.overload_dir)
            else:
                prepared = prepare_overload(args.overload_dir)
            for key, value in prepared.items():
                if overrides.get(key) is None:
                    overrides[key] = value
        result = run_drill(stages, overrides, cwd=Path.cwd())
    except (FileNotFoundError, ValueError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    result["mode"] = args.mode
    result["example_notice"] = EXAMPLE_NOTICE
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return exit_code_for(result["status"])


if __name__ == "__main__":
    raise SystemExit(main())
