"""第 4 章复现工具：config 快照、同 seed 复跑与 smoke test。

复现不是“同一个 seed”一句话：代码、数据、配置、命令、结果都要能对上。
本章用标准库 json/dataclasses 记录配置，用同 seed 两次运行做最小检查。
"""

from __future__ import annotations

import json
import platform
import sys
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path

import torch
from train import TrainConfig, apply_bug_config, run_training


def environment_line() -> str:
    """当前环境行；GPU 字段在 CPU 章节写 n/a。"""
    return (
        f"os={platform.platform()} python={sys.version.split()[0]} "
        f"torch={torch.__version__} device=cpu gpu=n/a"
    )


def config_snapshot(
    config: TrainConfig,
    *,
    command: str = "",
    bug: str = "none",
) -> dict[str, object]:
    """把配置、环境、命令和时间戳合成一份可保存的快照。"""
    cfg = apply_bug_config(config, bug)
    return {
        "config": asdict(cfg),
        "bug": bug,
        "command": command,
        "environment": environment_line(),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


def save_json(path: Path, payload: dict[str, object]) -> None:
    """写 JSON；run/repro 的记录都放 artifacts/。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_twice(config: TrainConfig, *, epochs: int = 20) -> tuple[dict, dict]:
    """同 seed 跑两次；两次都从同一份配置出发。"""
    cfg = replace(config, epochs=epochs)
    first = run_training(cfg, "none")
    second = run_training(cfg, "none")
    return first, second


def compare_runs(first: dict, second: dict, *, tol: float = 1e-6) -> dict[str, object]:
    """比较 initial/final loss；差值超过 tol 就标 FAIL。"""
    initial_diff = abs(float(first["initial_loss"]) - float(second["initial_loss"]))
    final_diff = abs(float(first["final_train_loss"]) - float(second["final_train_loss"]))
    passed = bool(initial_diff <= tol and final_diff <= tol)
    return {
        "initial_diff": initial_diff,
        "final_diff": final_diff,
        "tol": tol,
        "passed": passed,
    }


def smoke(config: TrainConfig | None = None) -> dict[str, object]:
    """小数据、1 epoch 的训练 smoke；只验证管线能跑，不验证模型质量。"""
    cfg = config or TrainConfig()
    cfg = replace(
        cfg,
        n_samples=128,
        epochs=1,
        batch_size=32,
        hidden=8,
        depth=1,
    )
    result = run_training(cfg, "none")
    final_loss = float(result["final_train_loss"])
    val_loss = float(result["final_val_loss"])
    passed = bool(
        torch.isfinite(torch.tensor(final_loss)).item()
        and torch.isfinite(torch.tensor(val_loss)).item()
        and bool(result["params_changed"])
    )
    return {"config": cfg.to_dict(), "result": result, "passed": passed}
