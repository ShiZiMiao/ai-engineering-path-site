"""C7：策略计划夹具校验与候选策略扫描。"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from ledger import compute_ledger
from model_config import ConfigError, ModelConfig, config_from_dict
from parallel_math import check_layout

CANDIDATE_FIELDS = (
    "name",
    "strategy",
    "dp",
    "tp",
    "pp",
    "zero_stage",
    "micro_batch",
    "grad_accum",
    "seq_len",
    "role",
)

STRATEGIES = ("dp", "zero", "tp", "pp", "3d")

UNVERIFIED = [
    "真实多卡运行未验证（本机无 GPU / 无多卡）",
    "NCCL 集合通信与通信开销未验证",
    "DeepSpeed / FSDP / Megatron 的真实行为未验证",
    "真实吞吐、通信与流水线气泡开销未建模",
]

TRADEOFFS = {
    "zero0": "数据并行基线：每卡完整模型状态；容量通常不够",
    "zero1": "只分片优化器状态；通信比 ZeRO-0 略多",
    "zero2": "再分片梯度；通信继续增加",
    "zero3": "再分片参数；前向/反向需 gather 参数，通信最重",
    "tp": "层内切分，要求高带宽互联、优先单机内；代码/实现改动大",
    "pp": "层间切分，有流水线气泡、需要足够 micro-batch；跨机友好",
}


class FixtureError(ValueError):
    """夹具顶层结构错误（退出码 2）。"""


def load_fixture(path: str | Path) -> dict:
    raw = Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise FixtureError(f"invalid json: {exc}") from exc
    if not isinstance(data, dict):
        raise FixtureError("fixture must be a json object")
    return data


def evaluate_plan(data: dict) -> dict:
    """校验一份策略计划：结构约束 + 容量；返回 checks / failed / status。"""
    if not isinstance(data, dict):
        raise FixtureError("fixture must be a json object")
    for key in ("name", "world_size", "card_gb", "model", "candidates"):
        if key not in data:
            raise FixtureError(f"fixture missing key: {key}")
    if not isinstance(data["model"], dict):
        raise FixtureError("model must be an object")
    candidates = data["candidates"]
    if not isinstance(candidates, list) or not candidates:
        raise FixtureError("candidates must be a non-empty list")

    checks: list[dict] = []

    def add(cid: str, ok: bool, detail: str = "") -> None:
        checks.append({"id": cid, "passed": bool(ok), "detail": detail})

    cfg: ModelConfig | None = None
    try:
        cfg = config_from_dict(data["model"])
        add("model_config", True, cfg.name)
    except ConfigError as exc:
        add("model_config", False, str(exc))

    world_size = int(data["world_size"])
    card_gb = float(data["card_gb"])
    layers = int(data["model"].get("layers", 0) or 0)
    heads = int(data["model"].get("heads", 0) or 0)
    intermediate = int(data["model"].get("intermediate", 0) or 0)

    selected = 0
    for cand in candidates:
        if not isinstance(cand, dict):
            add("candidate", False, "candidate must be an object")
            continue
        cname = str(cand.get("name", "<unnamed>"))
        missing = [k for k in CANDIDATE_FIELDS if k not in cand]
        if missing:
            add(f"{cname}:missing_field", False, ",".join(missing))
            continue

        dp = int(cand["dp"])
        tp = int(cand["tp"])
        pp = int(cand["pp"])
        zs = int(cand["zero_stage"])
        role = str(cand["role"])
        strategy = str(cand["strategy"])
        add(f"{cname}:strategy_valid", strategy in STRATEGIES, strategy)

        layout = check_layout(dp, tp, pp, world_size, layers, heads, intermediate)
        add(
            f"{cname}:world_size_product",
            layout["world_size_ok"],
            f"{layout['dp_tp_pp']} vs {world_size}",
        )
        add(f"{cname}:pp_divisible", layout["pp_divisible"], f"layers {layers} % pp {pp}")
        add(f"{cname}:tp_divisible", layout["tp_divisible"], f"heads {heads} % tp {tp}")
        add(
            f"{cname}:tp_intermediate_divisible",
            layout["tp_intermediate_divisible"],
            f"intermediate {intermediate} % tp {tp}",
        )
        add(f"{cname}:zero_stage_valid", zs in (0, 1, 2, 3), f"zero_stage={zs}")
        if zs in (1, 2, 3):
            add(f"{cname}:zero_shard_dim", dp > 1, f"dp={dp}")
        add(f"{cname}:role_valid", role in ("selected", "alternative"), role)

        if role == "selected":
            selected += 1
            if cfg is not None and zs in (0, 1, 2, 3) and layout["world_size_ok"]:
                cand_cfg = replace(
                    cfg,
                    micro_batch=int(cand["micro_batch"]),
                    seq_len=int(cand["seq_len"]),
                )
                result = compute_ledger(cand_cfg, zero_stage=zs, dp=dp, tp=tp, pp=pp)
                add(
                    f"{cname}:capacity",
                    result["total_gb"] <= card_gb,
                    f"{result['total_gb']} GB <= {card_gb} GB",
                )

    add("has_selected", selected > 0, str(selected))
    failed = [c["id"] for c in checks if not c["passed"]]
    return {
        "fixture": data["name"],
        "checks": checks,
        "failed": failed,
        "unverified": list(UNVERIFIED),
        "status": "ok" if not failed else "fail",
    }


def candidate_layouts(gpus: int, heads: int = 32, intermediate: int = 11008) -> list[dict]:
    """给 7B 算例生成候选策略（不含容量结论，由 compare 逐项计算）。"""
    cands: list[dict] = []
    base = {"micro_batch": 1, "grad_accum": 1, "seq_len": 2048}
    for zs in (0, 1, 2, 3):
        cands.append(
            {
                **base,
                "name": f"dp_zero{zs}",
                "strategy": "zero" if zs > 0 else "dp",
                "dp": gpus,
                "tp": 1,
                "pp": 1,
                "zero_stage": zs,
            }
        )
    if gpus > 1 and heads % gpus == 0 and intermediate % gpus == 0:
        cands.append(
            {
                **base,
                "name": f"tp{gpus}",
                "strategy": "tp",
                "dp": 1,
                "tp": gpus,
                "pp": 1,
                "zero_stage": 0,
            }
        )
    if gpus >= 2 and gpus % 2 == 0:
        cands.append(
            {
                **base,
                "name": "pp2_zero2",
                "strategy": "3d",
                "dp": gpus // 2,
                "tp": 1,
                "pp": 2,
                "zero_stage": 2,
            }
        )
    if gpus >= 4 and gpus % 4 == 0:
        cands.append(
            {
                **base,
                "name": "pp4_zero2",
                "strategy": "3d",
                "dp": gpus // 4,
                "tp": 1,
                "pp": 4,
                "zero_stage": 2,
            }
        )
    return cands


def compare_candidates(cfg: ModelConfig, gpus: int, card_gb: float) -> list[dict]:
    """按给定卡数与单卡预算扫描候选策略，返回每项的容量与取舍说明。"""
    rows: list[dict] = []
    for cand in candidate_layouts(gpus, heads=cfg.heads, intermediate=cfg.intermediate):
        layout = check_layout(
            cand["dp"], cand["tp"], cand["pp"], gpus, cfg.layers, cfg.heads, cfg.intermediate
        )
        valid = (
            layout["world_size_ok"]
            and layout["pp_divisible"]
            and layout["tp_divisible"]
            and layout["tp_intermediate_divisible"]
            and (cand["zero_stage"] == 0 or cand["dp"] > 1)
        )
        if not valid:
            continue
        cand_cfg = replace(cfg, micro_batch=cand["micro_batch"], seq_len=cand["seq_len"])
        res = compute_ledger(
            cand_cfg,
            zero_stage=cand["zero_stage"],
            dp=cand["dp"],
            tp=cand["tp"],
            pp=cand["pp"],
        )
        if cand["tp"] > 1:
            key = "tp"
        elif cand["pp"] > 1:
            key = "pp"
        else:
            key = f"zero{cand['zero_stage']}"
        rows.append(
            {
                "name": cand["name"],
                "layout": {
                    "dp": cand["dp"],
                    "tp": cand["tp"],
                    "pp": cand["pp"],
                    "zero_stage": cand["zero_stage"],
                },
                "model_state_gb": res["model_state_gb"],
                "activation_gb": res["activation_gb"],
                "total_gb": res["total_gb"],
                "fits": res["total_gb"] <= card_gb,
                "tradeoff": TRADEOFFS[key],
            }
        )
    return rows
