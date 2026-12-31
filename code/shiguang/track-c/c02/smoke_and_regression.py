"""C2 训练 smoke test 与能力回归门禁薄封装（CPU-only、离线、不调用真实模型）。

本目录的构造配置/构造数据/构造指标都是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
- smoke：用确定性小循环证明数据契约、配置、日志、seed 与固定输入输出可复跑；
  只证明链路能跑通，不是效果验收。
- gate：只读调用公共模块 `code/shiguang/common/evaluation/` 的回归门禁，不重造指标或判定逻辑。
退出码：0 通过（含 skip）；1 smoke 失败或门禁判定 fail；2 参数/输入/依赖错误。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_CONFIG = BASE / "fixtures" / "smoke_config.json"
DEFAULT_OUT = BASE / "out" / "smoke.json"

REQUIRED_CONFIG = ["seed", "steps", "lr", "data_contract"]
DATA_CONTRACT = ["id", "x1", "x2", "y"]


def _common_dir() -> Path:
    return BASE.parents[1] / "common" / "evaluation"


def _import_common():
    common = _common_dir()
    if not (common / "gate.py").exists():
        raise FileNotFoundError(f"未找到公共模块 evaluation：{common}；请确认在仓库内运行且公共源已落地")
    if str(common) not in sys.path:
        sys.path.insert(0, str(common))
    import gate  # type: ignore[import-not-found]

    return gate


def _toy_rows(seed: int, n: int = 24) -> list[dict[str, float | str]]:
    """构造一个小型确定性线性回归样例；不是数据集，只验证链路。"""
    rng = random.Random(seed)
    rows: list[dict[str, float | str]] = []
    for index in range(n):
        x1 = (index % 6) / 5.0
        x2 = (index // 6) / 3.0
        y = 2.0 * x1 - 1.5 * x2 + rng.uniform(-0.05, 0.05)
        rows.append({"id": f"SX{index + 1:03d}", "x1": x1, "x2": x2, "y": y})
    return rows


def validate_config(config: dict[str, Any]) -> list[str]:
    """返回配置缺失或不合法项；空列表表示通过。"""
    problems: list[str] = []
    for key in REQUIRED_CONFIG:
        if key not in config or config[key] in (None, ""):
            problems.append(f"缺少配置 {key}")
    steps = config.get("steps")
    if "steps" in config and (isinstance(steps, bool) or not isinstance(steps, int) or steps <= 0):
        problems.append("steps 必须是正整数")
    lr = config.get("lr")
    if "lr" in config and (
        isinstance(lr, bool) or not isinstance(lr, (int, float)) or not math.isfinite(float(lr)) or float(lr) <= 0
    ):
        problems.append("lr 必须是正数")
    seed = config.get("seed")
    if "seed" in config and (isinstance(seed, bool) or not isinstance(seed, int)):
        problems.append("seed 必须是整数")
    contract = config.get("data_contract")
    if "data_contract" in config:
        if not isinstance(contract, list) or not contract:
            problems.append("data_contract 必须是非空列表")
        else:
            for col in DATA_CONTRACT:
                if col not in contract:
                    problems.append(f"data_contract 缺少 {col}")
    return problems


def check_rows(rows: list[dict[str, float | str]]) -> list[str]:
    problems: list[str] = []
    if not rows:
        return ["构造数据为空"]
    for idx, row in enumerate(rows):
        for col in DATA_CONTRACT:
            if col not in row:
                problems.append(f"第 {idx + 1} 行缺少 {col}")
        for col in ("x1", "x2", "y"):
            value = row.get(col)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(float(value)):
                problems.append(f"第 {idx + 1} 行 {col} 不是有限数值")
    return problems


def train_tiny(rows: list[dict[str, float | str]], config: dict[str, Any]) -> dict[str, Any]:
    """确定性小循环：按 seed 顺序做几轮梯度下降；只用于 smoke test。"""
    order = list(range(len(rows)))
    random.Random(int(config["seed"])).shuffle(order)
    w1, w2, b = 0.0, 0.0, 0.0
    lr = float(config["lr"])
    steps = int(config["steps"])
    losses: list[float] = []
    for _ in range(steps):
        total = 0.0
        for index in order:
            row = rows[index]
            x1, x2, y = float(row["x1"]), float(row["x2"]), float(row["y"])
            pred = w1 * x1 + w2 * x2 + b
            err = pred - y
            total += err * err
            w1 -= lr * 2.0 * err * x1
            w2 -= lr * 2.0 * err * x2
            b -= lr * 2.0 * err
        losses.append(round(total / len(order), 10))
    state = json.dumps({"w1": round(w1, 8), "w2": round(w2, 8), "b": round(b, 8)}, sort_keys=True)
    return {
        "steps": steps,
        "loss_start": losses[0],
        "loss_end": losses[-1],
        "finite_loss": all(math.isfinite(value) for value in losses),
        "loss_decreased": losses[-1] <= losses[0],
        "state_sha256": hashlib.sha256(state.encode("utf-8")).hexdigest(),
        "log": f"seed={config['seed']} steps={steps} lr={lr} loss_start={losses[0]:.6f} loss_end={losses[-1]:.6f}",
    }


def run_smoke(config: dict[str, Any]) -> dict[str, Any]:
    """跑一次 smoke test；返回 status/checks/reasons。不产出效果结论。"""
    problems = validate_config(config)
    data = _toy_rows(int(config.get("seed", 0))) if isinstance(config.get("seed"), int) else []
    data_problems = check_rows(data)
    checks: dict[str, str] = {
        "data_contract": "fail" if data_problems else "pass",
        "config": "fail" if problems else "pass",
        "log": "pending",
        "seed_repro": "pending",
        "finite_loss": "pending",
    }
    reasons = problems + data_problems
    result: dict[str, Any] = {
        "status": "fail",
        "checks": checks,
        "reasons": reasons,
        "note": "smoke test 只证明链路、配置、日志与复现能跑通，不是效果验收；构造样例不是数据集",
    }
    if problems or data_problems:
        return result
    first = train_tiny(data, config)
    second = train_tiny(data, config)
    checks["log"] = "pass" if first["log"] and first["steps"] == int(config["steps"]) else "fail"
    checks["seed_repro"] = "pass" if first["state_sha256"] == second["state_sha256"] else "fail"
    checks["finite_loss"] = "pass" if first["finite_loss"] else "fail"
    if "fail" in checks.values():
        return result
    result["status"] = "pass"
    result.update(
        {
            "loss_start": first["loss_start"],
            "loss_end": first["loss_end"],
            "loss_decreased": first["loss_decreased"],
            "state_sha256": first["state_sha256"],
            "log": first["log"],
        }
    )
    return result


def run_gate(baseline_path: Path, candidate_path: Path, contract_path: Path) -> tuple[dict[str, Any], int]:
    """只读调用公共模块 gate：基线 vs 候选的能力回归门禁。"""
    gate = _import_common()
    from metrics import load_contract  # type: ignore[import-not-found]

    contract = load_contract(contract_path)
    baseline = gate.load_metrics_report(baseline_path, "baseline")
    candidate = gate.load_metrics_report(candidate_path, "candidate")
    report = gate.regression_gate(baseline, candidate, contract)
    report["note"] = "调用公共模块 gate；这是模型能力回归评测门禁，不是软件回归测试；输入为测试夹具"
    return report, gate.gate_exit_code(report["status"])


def _emit(payload: dict[str, Any], out: str | None) -> None:
    if out:
        path = Path(out)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="C2 smoke test 与能力回归门禁（构造夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    smoke_p = sub.add_parser("smoke", help="确定性小循环 smoke test（不是效果验收）")
    smoke_p.add_argument("--config", default=str(DEFAULT_CONFIG))
    smoke_p.add_argument("--out", default=None)

    gate_p = sub.add_parser("gate", help="调用公共模块 gate 做基线 vs 候选的回归门禁")
    gate_p.add_argument("--baseline", default=None, help="默认用公共包 fixtures/fixture_baseline.json")
    gate_p.add_argument("--candidate", default=None, help="默认用公共包 fixtures/fixture_candidate.json")
    gate_p.add_argument("--contract", default=None, help="默认用公共包 fixtures/contract.json")
    gate_p.add_argument("--out", default=None)

    args = parser.parse_args(argv)
    try:
        if args.command == "smoke":
            config = json.loads(Path(args.config).read_text(encoding="utf-8"))
            if not isinstance(config, dict):
                raise ValueError("配置顶层必须是 JSON 对象")
            result = run_smoke(config)
            _emit(result, args.out)
            return 0 if result["status"] == "pass" else 1
        common_fixtures = _common_dir() / "fixtures"
        baseline = Path(args.baseline) if args.baseline else common_fixtures / "fixture_baseline.json"
        candidate = Path(args.candidate) if args.candidate else common_fixtures / "fixture_candidate.json"
        contract = Path(args.contract) if args.contract else common_fixtures / "contract.json"
        report, code = run_gate(baseline, candidate, contract)
        _emit(report, args.out)
        return code
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
