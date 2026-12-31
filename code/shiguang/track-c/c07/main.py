"""C7《分布式训练基础》参考实现 CLI。

命令：ledger / parallel / compare / plan / check / figures。
只做纸面显存算账与策略结构校验：不训练模型、不调用 GPU、不联网。
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

from ledger import bytes_per_param, compute_ledger
from model_config import ConfigError, load_config, validate_config
from parallel_math import COMM_NOTES, bubble_fraction, check_layout, global_batch
from plan_check import FixtureError, compare_candidates, evaluate_plan, load_fixture

ROOT = Path(__file__).resolve().parent


def cmd_ledger(args: argparse.Namespace) -> int:
    try:
        cfg = load_config(args.config)
        if args.trainable is not None and args.trainable != cfg.trainable:
            cfg = replace(cfg, trainable=args.trainable)
            validate_config(cfg)
        zero = args.zero
        if zero > 0 and args.dp <= 1:
            raise ConfigError(
                "ZeRO stage > 0 needs dp > 1 (sharding is inside the data-parallel group)"
            )
        result = compute_ledger(cfg, zero_stage=zero, dp=args.dp, tp=args.tp, pp=args.pp)
    except (ConfigError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_parallel(args: argparse.Namespace) -> int:
    try:
        if args.dp < 1 or args.tp < 1 or args.pp < 1 or args.gpus < 1:
            raise ValueError("dp/tp/pp/gpus must be >= 1")
        if args.layers < 1 or args.heads < 1 or args.intermediate < 1 or args.micro_batches < 1:
            raise ValueError("layers/heads/intermediate/micro_batches must be >= 1")
        layout = check_layout(
            args.dp,
            args.tp,
            args.pp,
            args.gpus,
            args.layers,
            args.heads,
            args.intermediate,
        )
        gb = global_batch(args.micro_batch, args.grad_accum, args.dp)
        bubble = bubble_fraction(args.pp, args.micro_batches)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    ok = (
        layout["world_size_ok"]
        and layout["pp_divisible"]
        and layout["tp_divisible"]
        and layout["tp_intermediate_divisible"]
    )
    payload = {
        **layout,
        "global_batch": gb,
        "bubble_fraction": round(bubble, 4),
        "comm_notes": COMM_NOTES,
        "status": "ok" if ok else "fail",
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def cmd_compare(args: argparse.Namespace) -> int:
    try:
        cfg = load_config(args.config)
        rows = compare_candidates(cfg, args.gpus, args.card_gb)
    except (ConfigError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"compare: {cfg.name}  gpus={args.gpus}  card_gb={args.card_gb}")
    header = (
        f"{'name':<12}{'dp':>3}{'tp':>3}{'pp':>3}{'zero':>5}"
        f"{'model_state':>12}{'act':>7}{'total':>8}  fits"
    )
    print(header)
    for row in rows:
        lay = row["layout"]
        line = (
            f"{row['name']:<12}{lay['dp']:>3}{lay['tp']:>3}{lay['pp']:>3}{lay['zero_stage']:>5}"
            f"{row['model_state_gb']:>12.2f}{row['activation_gb']:>7.2f}"
            f"{row['total_gb']:>8.2f}"
            f"  {row['fits']}  # {row['tradeoff']}"
        )
        print(line)
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    try:
        data = load_fixture(args.fixture)
        result = evaluate_plan(data)
    except (FixtureError, OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"plan: {result['fixture']}  status={result['status']}")
    for check in result["checks"]:
        mark = "PASS" if check["passed"] else "FAIL"
        print(f"  [{mark}] {check['id']}  ({check['detail']})")
    print(f"failed: {result['failed']}")
    print("unverified: " + "; ".join(result["unverified"]))
    return 0 if result["status"] == "ok" else 1


def cmd_check(_args: argparse.Namespace) -> int:
    cfg = load_config(ROOT / "configs" / "7b_bf16_adam.json")
    bp = bytes_per_param(cfg)
    assert bp["total"] == 16, bp  # 2 + 2 + 4 + 4 + 4
    full = compute_ledger(cfg, zero_stage=0, dp=8)
    assert abs(full["model_state_gb"] - 112.0) < 1e-6, full["model_state_gb"]
    assert abs(full["gib_hint"]["model_state_gib"] - 104.31) < 0.05

    z1 = compute_ledger(cfg, zero_stage=1, dp=8)["model_state_gb"]
    z2 = compute_ledger(cfg, zero_stage=2, dp=8)["model_state_gb"]
    z3 = compute_ledger(cfg, zero_stage=3, dp=8)["model_state_gb"]
    assert (z1, z2, z3) == (38.5, 26.25, 14.0), (z1, z2, z3)

    fp32 = load_config(ROOT / "configs" / "7b_fp32_adam.json")
    assert bytes_per_param(fp32)["total"] == 16
    assert abs(compute_ledger(fp32, zero_stage=0)["model_state_gb"] - 112.0) < 1e-6

    lora = load_config(ROOT / "configs" / "7b_lora.json")
    lora_res = compute_ledger(lora, zero_stage=0, dp=1)
    assert abs(lora_res["base_weights_gb"] - 14.0) < 1e-6, lora_res["base_weights_gb"]
    assert abs(lora_res["trainable_state_gb"] - 1.12) < 1e-6, lora_res["trainable_state_gb"]
    assert abs(lora_res["model_state_gb"] - 15.12) < 1e-6, lora_res["model_state_gb"]
    assert lora_res["total_gb"] <= 24.0

    a_small = compute_ledger(replace(cfg, micro_batch=1))
    a_big = compute_ledger(replace(cfg, micro_batch=2))
    assert abs(a_big["activation_gb"] - 2 * a_small["activation_gb"]) < 1e-3

    assert abs(bubble_fraction(4, 4) - 3 / 7) < 1e-9
    assert bubble_fraction(1, 4) == 0.0
    assert bubble_fraction(4, 32) < bubble_fraction(4, 8)
    assert global_batch(2, 4, 8) == 64
    assert check_layout(4, 1, 2, 8, 32, 32, 11008)["tp_intermediate_divisible"]
    assert not check_layout(2, 2, 2, 8, 30, 30, 101)["tp_intermediate_divisible"]

    ok_fixture = ROOT / "fixtures" / "plan_ok.json"
    ok = evaluate_plan(load_fixture(ok_fixture))
    assert ok["status"] == "ok", ok["failed"]
    bad = evaluate_plan(load_fixture(ROOT / "fixtures" / "plan_defects.json"))
    assert bad["status"] == "fail" and bad["failed"]
    print("check ok")
    return 0


def cmd_figures(_args: argparse.Namespace) -> int:
    from make_figures import write_all

    for path in write_all():
        print(f"wrote {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="main.py",
        description="C7 分布式训练基础：纸面显存账与策略校验",
    )
    sub = p.add_subparsers(dest="command", required=True)

    pl = sub.add_parser("ledger", help="按配置计算训练显存账")
    pl.add_argument("--config", required=True, help="模型配置文件（json）")
    pl.add_argument("--zero", type=int, default=0, choices=[0, 1, 2, 3], help="ZeRO stage")
    pl.add_argument("--gpus", "--dp", dest="dp", type=int, default=1, help="数据并行大小")
    pl.add_argument("--tp", type=int, default=1, help="张量并行大小")
    pl.add_argument("--pp", type=int, default=1, help="流水线并行大小")
    pl.add_argument(
        "--trainable",
        choices=["full", "lora"],
        default=None,
        help="覆盖配置的可训练模式",
    )
    pl.set_defaults(func=cmd_ledger)

    pp = sub.add_parser("parallel", help="并行切分的乘积/整除/全局批/气泡算术")
    pp.add_argument("--gpus", type=int, default=8)
    pp.add_argument("--dp", type=int, default=1)
    pp.add_argument("--tp", type=int, default=1)
    pp.add_argument("--pp", type=int, default=1)
    pp.add_argument("--layers", type=int, default=32)
    pp.add_argument("--heads", type=int, default=32)
    pp.add_argument("--intermediate", type=int, default=11008)
    pp.add_argument("--micro-batch", type=int, default=1)
    pp.add_argument("--grad-accum", type=int, default=1)
    pp.add_argument("--micro-batches", type=int, default=16)
    pp.set_defaults(func=cmd_parallel)

    pc = sub.add_parser("compare", help="按预算扫描候选并行策略")
    pc.add_argument("--config", required=True)
    pc.add_argument("--gpus", type=int, default=8)
    pc.add_argument("--card-gb", type=float, default=24.0)
    pc.set_defaults(func=cmd_compare)

    pplan = sub.add_parser("plan", help="校验策略计划夹具")
    pplan.add_argument("--fixture", required=True)
    pplan.set_defaults(func=cmd_plan)

    pchk = sub.add_parser("check", help="内置关键断言")
    pchk.set_defaults(func=cmd_check)

    pfig = sub.add_parser("figures", help="生成书内 SVG")
    pfig.set_defaults(func=cmd_figures)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
