"""第 11 章：基础评测与固定 prompt 生成样例。"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Sequence

import torch

from sample import generate_many, load_run
from train import evaluate_run, load_split

FIXED_PROMPTS = (
    "品类：数码｜成色：九成新｜卖点：青轴、箱说全｜标题：",
    "品类：数码｜成色：八成新｜卖点：降噪、续航久｜标题：",
    "品类：图书｜成色：九成新｜卖点：无笔记、正版｜标题：",
    "品类：生活用品｜成色：全新｜卖点：全新未拆、包邮｜标题：",
    "品类：家具｜成色：八成新｜卖点：自提、可拆装｜标题：",
)


def load_data(data_dir: str | Path) -> dict[str, torch.Tensor | int]:
    data_path = Path(data_dir)
    stats = json.loads((data_path / "stats.json").read_text(encoding="utf-8"))
    data: dict[str, torch.Tensor | int] = {"pad_id": int(stats["pad_id"])}
    for split in ("train", "val", "test"):
        payload = load_split(data_path / f"{split}.pt")
        data[f"{split}_inputs"] = payload["inputs"]
        data[f"{split}_targets"] = payload["targets"]
    return data


def ppl_from_loss(loss: float) -> float:
    return math.exp(min(loss, 700.0))


def overfit_gap(train_loss: float, val_loss: float) -> float:
    return val_loss - train_loss


def evaluate_run_dir(
    run_dir: str | Path,
    data_dir: str | Path,
    *,
    device: str = "cpu",
    batch_size: int = 16,
    sample: bool = True,
    include_test: bool = False,
) -> dict[str, object]:
    model, tokenizer, payload = load_run(run_dir, device=device)
    data = load_data(data_dir)
    metrics = evaluate_run(
        model,
        data,
        batch_size,
        torch.device(device),
        int(data["pad_id"]),
        include_test=include_test,
    )
    out: dict[str, object] = {
        "run_id": payload["run_id"],
        "params": payload["params"],
        "train_sequences": payload.get("train_sequences"),
        "train_positions": payload.get("train_positions"),
        "train_non_pad_tokens": payload.get("train_non_pad_tokens"),
        "tokens_read": payload.get("tokens_read"),
        "include_test": include_test,
        "metrics": metrics,
        "overfit_gap": overfit_gap(metrics["train"]["loss"], metrics["val"]["loss"]),
    }
    if sample:
        out["samples"] = generate_many(
            model,
            tokenizer,
            FIXED_PROMPTS,
            max_new_tokens=60,
            temperature=0.8,
            top_k=50,
            seed=42,
            device=device,
        )
    run_path = Path(run_dir)
    (run_path / "eval.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    if sample:
        with (run_path / "samples.jsonl").open("w", encoding="utf-8") as handle:
            for item in out["samples"]:
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    return out


def compare_runs(run_dirs: Sequence[str | Path]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for run_dir in run_dirs:
        payload = json.loads((Path(run_dir) / "run.json").read_text(encoding="utf-8"))
        rows.append(
            {
                "run_id": payload["run_id"],
                "params": payload["params"],
                "train_loss": payload["train_loss"],
                "val_loss": payload["val_loss"],
                "val_ppl": payload["val_ppl"],
                "duration_s": payload["duration_s"],
                "steps": payload["train_config"]["steps"],
            }
        )
    return rows
