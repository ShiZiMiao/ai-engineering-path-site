"""第 10 章命令行入口：预训练目标、Scaling、配比与 MoE 路由玩具。

全部命令离线、CPU 可跑；训练读数是机器相关的，正文按本机复跑回填。
`contaminate` 是 L3 选做，不计入 L2 验收。
"""

from __future__ import annotations

import argparse
import json
import math
import sys

import torch

from data import SEED, corpus_summary
from experiments import (
    build_bundle,
    make_config,
    power_law_text,
    pretty_table,
    run_contamination,
    run_mixture,
    run_scaling,
    write_csv,
)
from lm import TinyLM, count_parameters, perplexity, train_lm
from moe import demo as moe_demo


def _bundle(n_docs: int = 4000, seq_len: int = 48):
    heldout_n = max(30, n_docs * 3 // 10)
    return build_bundle(n_docs=n_docs, seed=SEED, seq_len=seq_len, heldout_n=heldout_n)


def cmd_inspect(args: argparse.Namespace) -> None:
    bundle = _bundle(n_docs=600, seq_len=args.seq_len)
    vocab = bundle["vocab"]
    config = make_config(len(vocab), 64, 2, args.seq_len)
    torch.manual_seed(SEED)
    model = TinyLM(config)
    print(corpus_summary(bundle["documents"]))
    print(f"train/val/test={len(bundle['train'])}/{len(bundle['val'])}/{len(bundle['test'])}")
    print(f"vocab={len(vocab)} params(d_model=64,layers=2)={count_parameters(model)}")
    domain, text = bundle["train"][0]
    ids = vocab.encode(text)
    print(f"example domain={domain}")
    print(f"tokens={text.split()}")
    print(f"ids={ids}")
    print(f"inputs={ids[:-1]}")
    print(f"targets={ids[1:]}")


def cmd_train(args: argparse.Namespace) -> None:
    bundle = _bundle(n_docs=4000, seq_len=args.seq_len)
    torch.manual_seed(SEED)
    model = TinyLM(make_config(len(bundle["vocab"]), 64, 2, args.seq_len))
    print(f"params={count_parameters(model)} train_tokens={len(bundle['train_ids'])}")
    history = train_lm(
        model,
        bundle["train_ids"],
        bundle["val_ids"],
        steps=args.steps,
        seq_len=args.seq_len,
        device=args.device,
    )
    last = history[-1]
    print(
        f"final train={last['train_loss']:.4f} val={last['val_loss']:.4f} ppl={last['val_ppl']:.2f}"
    )


def cmd_scaling(args: argparse.Namespace) -> None:
    sizes = tuple(int(part) for part in args.sizes.split(",") if part.strip())
    rows = run_scaling(
        sizes=sizes,
        n_layers=args.n_layers,
        steps=args.steps,
        seq_len=args.seq_len,
        device=args.device,
    )
    print("\n" + pretty_table(rows))
    print(power_law_text(rows))
    path = write_csv("results/scaling.csv", rows)
    print(f"wrote {path}")


def cmd_mixture(args: argparse.Namespace) -> None:
    rows = run_mixture(steps=args.steps, seq_len=args.seq_len, device=args.device)
    print("\n" + pretty_table(rows))
    path = write_csv("results/mixture.csv", rows)
    print(f"wrote {path}")


def cmd_contaminate(args: argparse.Namespace) -> None:
    rows = run_contamination(steps=args.steps, seq_len=args.seq_len, device=args.device)
    print("\n" + pretty_table(rows))
    path = write_csv("results/contamination.csv", rows)
    print(f"wrote {path}")


def cmd_moe(_: argparse.Namespace) -> None:
    result = moe_demo()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    total = int(result["total_parameters"])
    active = int(result["active_parameters"])
    print(f"total={total} active={active} ratio={active / total:.3f}")


def cmd_smoke(_: argparse.Namespace) -> None:
    bundle = _bundle(n_docs=300, seq_len=24)
    torch.manual_seed(SEED)
    model = TinyLM(make_config(len(bundle["vocab"]), 32, 1, 24))
    history = train_lm(
        model,
        bundle["train_ids"],
        bundle["val_ids"],
        steps=2,
        batch_size=4,
        seq_len=24,
        eval_every=1,
        log=None,
    )
    loss = history[-1]["val_loss"]
    if not math.isfinite(loss):
        raise SystemExit(f"smoke failed: non-finite loss {loss}")
    result = moe_demo()
    if result["output_shape"] != (8, 12, 32):
        raise SystemExit("smoke failed: MoE shape mismatch")
    print(
        f"smoke PASS vocab={len(bundle['vocab'])} "
        f"params={count_parameters(model)} val={loss:.4f} ppl={perplexity(loss):.2f}"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 10 章：预训练与 Scaling Law")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser("inspect", help="语料/词表/输入目标错位")
    inspect_parser.add_argument("--seq-len", type=int, default=48)

    train_parser = subparsers.add_parser("train", help="训练一次 tiny LM")
    train_parser.add_argument("--steps", type=int, default=220)
    train_parser.add_argument("--seq-len", type=int, default=48)
    train_parser.add_argument("--device", default="cpu")

    scaling_parser = subparsers.add_parser("scaling", help="scaling 网格与幂律拟合")
    scaling_parser.add_argument("--sizes", default="32,48,64,96")
    scaling_parser.add_argument("--n-layers", type=int, default=2)
    scaling_parser.add_argument("--steps", type=int, default=300)
    scaling_parser.add_argument("--seq-len", type=int, default=48)
    scaling_parser.add_argument("--device", default="cpu")

    mixture_parser = subparsers.add_parser("mixture", help="数据配比对照")
    mixture_parser.add_argument("--steps", type=int, default=250)
    mixture_parser.add_argument("--seq-len", type=int, default=48)
    mixture_parser.add_argument("--device", default="cpu")

    contaminate_parser = subparsers.add_parser("contaminate", help="污染演示（L3 选做）")
    contaminate_parser.add_argument("--steps", type=int, default=220)
    contaminate_parser.add_argument("--seq-len", type=int, default=48)
    contaminate_parser.add_argument("--device", default="cpu")

    subparsers.add_parser("moe", help="MoE 路由玩具")
    subparsers.add_parser("smoke", help="快速形状/训练 smoke")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args()
    handlers = {
        "inspect": cmd_inspect,
        "train": cmd_train,
        "scaling": cmd_scaling,
        "mixture": cmd_mixture,
        "contaminate": cmd_contaminate,
        "moe": cmd_moe,
        "smoke": cmd_smoke,
    }
    handlers[args.command](args)


if __name__ == "__main__":
    main()
