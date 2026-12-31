"""A14 部署与推理优化编排：只读调用公共模块 inference-deploy 的六个子命令。

依次：baseline（性能基线）→ cost（成本）→ capacity（容量）→ config（配置契约）→
degrade（降级阶梯）→ select（选型对照）。本脚本只做编排、汇总与退出码映射，所有判定
以公共模块输出为准；不复制公共检查逻辑，不联网、不调用推理引擎、不使用 GPU，
不改公共 fixtures/ 与 contract.json。

三种用法：
- run：用公共夹具跑六个子命令，汇总每个阶段的 status 与退出码；
- overload：把容量/配置/降级/成本夹具复制到 `out/overload/` 副本并做预定改动，
  观察容量判定、配置校验与降级档位如何变化，并演示 ok_with_skip 与 fail 都退出 1。
  手工改完副本后，用 `--mode run --stages <阶段> --<阶段> out/overload/<副本>` 单阶段重跑；
  若要继续用 `--mode overload` 且保留手工改动，加 `--keep-overload`（只读已有副本、不重新生成）；
- --gate：调用公共 evaluation 的 gate（模型能力回归门禁），把 gate 的 status 与命令/夹具
  引用写入 `out/degrade_gated.json` 的 `degraded_version.evaluation_evidence`（不写指标数值，
  `quality_gate` 保持 `required`），再交给公共 degrade 检查。必须包含 degrade 阶段，否则按
  参数错误退出 2。仅 gate status="pass" 放行；`fail`/`skip`/`error` 在 a14 编排层判为阻断。
  注意：公共 evaluation gate 的退出码对 skip 为 0，a14 按 status 字段自行映射，不只看退出码。
  与 A12/A13 的分工：A14 接 A12 回归门禁，只说明“先过 A12 回归门禁、再走 A13 发布门禁”的分工，
  不调用 A13 的发布门脚本，也不改动 A13 发布清单。

路径约定：命令行传入的相对路径按调用者当前目录（cwd）解析后转成绝对路径再交给子进程；
默认夹具指向公共模块 `../../common/inference-deploy/fixtures/`。
退出码两层口径：
- 公共 main.py：正常/失败输出 JSON status 返 0/1；参数/输入/契约错误走 stderr error: 退出 2
  （没有 JSON status="error"）；
- 本脚本汇总 JSON：0 仅全部阶段 ok 且 gate（如启用）pass；1 任一 fail/ok_with_skip/skip 或
  gate 为 fail/skip；2 仅在子阶段 returncode=2 或 gate 返回 status="error" 时写出汇总 JSON
  status="error" 并退出 2。业务参数错误（`--gate` 未含 degrade、未知阶段、缺副本）或公共模块
  缺失在汇总前报错：只向 stderr 打 `input_error:` 并退出 2，不输出汇总 JSON；argparse 解析
  错误由 argparse 打印 usage 并退出 2，同样没有汇总 JSON。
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
EVAL = BASE.parents[1] / "common" / "evaluation"
FIXTURES = COMMON / "fixtures"
EVAL_FIXTURES = EVAL / "fixtures"
ALL_STAGES = ["baseline", "cost", "capacity", "config", "degrade", "select"]
FIXTURE_NOTICE = "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
EXAMPLE_NOTICE = "示例参数，不是报价、不是实测；不进案例圣经、不作为业务读数/验收读数"
PATH_KEYS = {"baseline", "cost", "capacity", "config", "degrade", "select"}
OVERLOAD_DIR = BASE / "out" / "overload"
DEFAULT_GATE_OUT = BASE / "out" / "degrade_gated.json"


def _defaults() -> dict[str, str | None]:
    return {
        "contract": str(FIXTURES / "contract.json"),
        "baseline": str(FIXTURES / "fixture_baseline_ok.csv"),
        "cost": str(FIXTURES / "fixture_cost_params.json"),
        "capacity": str(FIXTURES / "fixture_capacity_scenario.json"),
        "config": str(FIXTURES / "fixture_config_ok.json"),
        "degrade": str(FIXTURES / "fixture_degrade_thresholds.json"),
        "select": str(FIXTURES / "fixture_select_scenarios.json"),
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
    if stage == "degrade":
        return ["degrade", "--thresholds", str(paths["degrade"])] + contract
    if stage == "select":
        return ["select", "--scenarios", str(paths["select"])] + contract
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
        entry["success_rate"] = payload.get("success_rate")
        entry["timeout_rate"] = payload.get("timeout_rate")
        entry["percentiles"] = payload.get("percentiles")
    elif stage == "cost":
        entry["cost_per_unit"] = payload.get("cost_per_unit")
        entry["unit_label"] = payload.get("unit_label")
    elif stage == "capacity":
        entry["required_instances"] = payload.get("required_instances")
        entry["p95_required_instances"] = payload.get("p95_required_instances")
        entry["headroom"] = payload.get("headroom")
    elif stage == "config":
        entry["failed"] = payload.get("failed", [])
        entry["skipped"] = payload.get("skipped", [])
        entry["blocking_skips"] = payload.get("blocking_skips", [])
    elif stage == "degrade":
        entry["effective_step"] = payload.get("effective_step")
        entry["triggered_steps"] = payload.get("triggered_steps", [])
        entry["quality_gate"] = payload.get("quality_gate")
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


def run_gate(
    baseline: str | Path,
    candidate: str | Path,
    cwd: Path | str | None = None,
) -> dict[str, Any]:
    """调用公共 evaluation 的回归门禁，返回其 JSON 与退出码。

    注意：公共 gate 的 gate_exit_code 对 skip 返回 0；阻断判定以 status 字段为准。
    """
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
    if proc.returncode == 2:
        status = "error"
    return {
        "command": "gate",
        "status": status,
        "returncode": proc.returncode,
        "degraded": [item.get("metric") for item in payload.get("degraded", []) if isinstance(item, dict)],
        "skipped": [item.get("metric") for item in payload.get("skipped", []) if isinstance(item, dict)],
        "error": proc.stderr.strip()[:300] if proc.returncode == 2 and proc.stderr.strip() else None,
        "note": "模型能力回归评测门禁（不是软件回归测试）；仅 status=pass 放行，skip 在 a14 编排层也阻断",
    }


def gate_blocks(gate_result: dict[str, Any]) -> bool:
    """仅 status="pass" 放行；fail/skip/error 都阻断。"""
    return gate_result.get("status") != "pass"


def write_gated_degrade(
    degrade_path: str | Path,
    gate_result: dict[str, Any],
    baseline_ref: str,
    candidate_ref: str,
    out_path: str | Path,
) -> Path:
    """复制降级夹具副本，把 gate 结果写入 evaluation_evidence；不改公共夹具源。

    `quality_gate` 保持 `required`；`evaluation_evidence` 写非空字符串（gate status +
    命令/夹具引用，不写指标数值）。
    """
    data = json.loads(Path(degrade_path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"降级夹具顶层必须是 JSON 对象：{degrade_path}")
    status = gate_result.get("status", "error")
    evidence = (
        f"模型能力回归门禁 status={status}；"
        f"命令：evaluation gate --baseline {Path(baseline_ref).name} --candidate {Path(candidate_ref).name}；"
        "夹具为测试夹具、非真实模型结论"
    )
    version = data.get("degraded_version")
    if not isinstance(version, dict):
        version = {}
    version["quality_gate"] = "required"
    version["evaluation_evidence"] = evidence
    data["degraded_version"] = version
    data["_notice"] = FIXTURE_NOTICE
    target = Path(out_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def overall_status(results: list[dict[str, Any]], gate_result: dict[str, Any] | None = None) -> str:
    """汇总状态。

    顺序：任一 error → error；任一 fail → fail；gate 为 fail/skip → fail；
    全 skip → skip；任一 ok_with_skip/skip → ok_with_skip；否则 ok。
    """
    if any(item["returncode"] == 2 or item["status"] == "error" for item in results):
        return "error"
    if any(item["status"] == "fail" for item in results):
        return "fail"
    if gate_result is not None:
        if gate_result.get("status") == "error":
            return "error"
        if gate_blocks(gate_result):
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


def run_check(
    stages: list[str] | None = None,
    overrides: dict[str, str | None] | None = None,
    cwd: Path | str | None = None,
    gate: dict[str, str | None] | None = None,
) -> dict[str, Any]:
    selected = list(stages) if stages else ALL_STAGES
    unknown = [item for item in selected if item not in ALL_STAGES]
    if unknown:
        raise ValueError(f"未知阶段：{unknown}；可选 {ALL_STAGES}")
    if gate is not None and "degrade" not in selected:
        raise ValueError("使用 --gate 时必须包含 degrade 阶段")
    caller_cwd = Path(cwd) if cwd is not None else Path.cwd()
    paths = _defaults()
    if overrides:
        for key, value in overrides.items():
            if value is None or value == "":
                continue
            paths[key] = _resolve(value, caller_cwd) if key in PATH_KEYS or key == "contract" else value
    gate_result: dict[str, Any] | None = None
    if gate is not None:
        baseline = gate.get("baseline") or str(EVAL_FIXTURES / "fixture_baseline.json")
        candidate = gate.get("candidate") or str(EVAL_FIXTURES / "fixture_candidate.json")
        gate_result = run_gate(baseline, candidate, cwd=caller_cwd)
        gated_out = gate.get("out") or str(DEFAULT_GATE_OUT)
        degrade_source = gate.get("degrade") or paths["degrade"]
        assert degrade_source is not None
        gated_path = write_gated_degrade(degrade_source, gate_result, baseline, candidate, gated_out)
        paths["degrade"] = str(gated_path)
        gate_result["gated_degrade"] = str(gated_path)
    results = [_run_one(stage, paths) for stage in selected]
    status = overall_status(results, gate_result)
    payload: dict[str, Any] = {
        "command": "serving_check",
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
    if gate_result is not None:
        payload["gate"] = gate_result
    return payload


def prepare_overload(out_dir: Path | str | None = None) -> dict[str, str]:
    """把四个公共夹具复制到 out/overload 副本并做预定改动；不修改公共夹具源。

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
            "out/overload 下缺少副本：" + "、".join(missing) + "；先跑一次 python serving_check.py --mode overload 生成"
        )
    return {key: str(path) for key, path in mapping.items()}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A14 部署与推理优化编排（只读调用公共模块 inference-deploy 夹具）")
    parser.add_argument(
        "--mode", choices=["run", "overload"], default="run", help="run=正常夹具六阶段；overload=out/ 副本过载演练"
    )
    parser.add_argument("--stages", default=",".join(ALL_STAGES), help=f"逗号分隔，可选 {ALL_STAGES}")
    parser.add_argument("--baseline")
    parser.add_argument("--cost")
    parser.add_argument("--capacity")
    parser.add_argument("--config")
    parser.add_argument("--degrade")
    parser.add_argument("--select")
    parser.add_argument("--contract")
    parser.add_argument("--overload-dir", default=None, help="overload 副本目录（默认 out/overload）")
    parser.add_argument(
        "--keep-overload",
        action="store_true",
        help="只与 --mode overload 连用：复用 out/overload/ 已有副本，不重新生成（保留手工改动）",
    )
    parser.add_argument("--gate", action="store_true", help="先跑公共 evaluation 回归门禁，再写降级副本并检查")
    parser.add_argument("--gate-baseline", default=None, help="--gate 的基线指标报告（默认公共夹具）")
    parser.add_argument(
        "--gate-candidate",
        "--candidate",
        dest="gate_candidate",
        default=None,
        help="--gate 的候选指标报告（默认公共夹具；也可写 --candidate）",
    )
    parser.add_argument("--gate-out", default=None, help="--gate 写出的降级副本路径（默认 out/degrade_gated.json）")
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
        "degrade": args.degrade,
        "select": args.select,
        "contract": args.contract,
    }
    gate = None
    if args.gate:
        gate = {
            "baseline": args.gate_baseline,
            "candidate": args.gate_candidate,
            "out": args.gate_out,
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
        result = run_check(stages, overrides, cwd=Path.cwd(), gate=gate)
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
