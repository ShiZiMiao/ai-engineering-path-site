"""基础·下第 12 章命令行入口。

常用：
  python main.py prepare --smoke
  python main.py train --config configs/sft_small.json --smoke
  python main.py eval --config configs/sft_small.json --mode base_zero
  python main.py eval --config configs/sft_small.json --mode lora --adapter runs/sft_small/adapter
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from data import build_dataset

LOGGER = logging.getLogger("ch12")


def _load_json(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_prepare(args: argparse.Namespace) -> None:
    config = _load_json(args.config)
    out_dir = args.out_dir or config.get("data_dir", "data")
    raw_items = args.raw_items
    bad_items = args.bad_items
    if args.smoke:
        raw_items = raw_items or 40
        bad_items = bad_items or 8
        out_dir = args.out_dir or "data-smoke"
    summary = build_dataset(
        raw_items=raw_items or 375,
        bad_items=bad_items or 75,
        seed=int(config.get("data_seed", 2051)),
        split_seed=int(config.get("split_seed", 2052)),
        out_dir=out_dir,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(
        f"wrote {out_dir}/train.jsonl, {out_dir}/val.jsonl, {out_dir}/test.jsonl, {out_dir}/summary.json"
    )


def cmd_train(args: argparse.Namespace) -> None:
    from train_sft import train_from_config

    run = train_from_config(
        args.config,
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        max_steps=args.max_steps,
        device=args.device,
        limit=args.limit,
        smoke=args.smoke,
    )
    print(json.dumps(run, ensure_ascii=False, indent=2))


def cmd_eval(args: argparse.Namespace) -> None:
    from evaluate import evaluate_from_config

    if args.mode == "lora" and not args.adapter:
        LOGGER.error("mode=lora 必须提供 --adapter（例如 runs/sft_small/adapter）")
        raise SystemExit(2)
    if args.adapter and not Path(args.adapter).exists():
        LOGGER.error("adapter 路径不存在：%s", args.adapter)
        raise SystemExit(2)
    result = evaluate_from_config(
        args.config,
        data_dir=args.data_dir,
        mode=args.mode,
        adapter_dir=args.adapter,
        limit=args.limit,
        device=args.device,
        out_dir=args.out_dir,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_fixed(args: argparse.Namespace) -> None:
    from evaluate import run_fixed_prompts

    if args.mode in ("lora", "compare") and not args.adapter:
        LOGGER.error("mode=lora/compare 必须提供 --adapter")
        raise SystemExit(2)
    if args.adapter and not Path(args.adapter).exists():
        LOGGER.error("adapter 路径不存在：%s", args.adapter)
        raise SystemExit(2)
    run_fixed_prompts(
        args.config,
        mode=args.mode,
        adapter_dir=args.adapter,
        device=args.device,
        out_dir=args.out_dir,
    )


def cmd_report(args: argparse.Namespace) -> None:
    from evaluate import report_from_json

    report_from_json(args.eval_json)


def cmd_merge(args: argparse.Namespace) -> None:
    from evaluate import load_model
    from train_sft import load_config

    config = load_config(args.config)
    tokenizer, model, _ = load_model(
        config.model_id,
        revision=config.revision,
        adapter_dir=args.adapter,
        device=args.device,
    )
    merged = model.merge_and_unload()
    print(f"merged params={sum(p.numel() for p in merged.parameters())}")
    if args.out:
        Path(args.out).mkdir(parents=True, exist_ok=True)
        merged.save_pretrained(args.out)
        tokenizer.save_pretrained(args.out)
        print(f"saved merged model={args.out}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 12 章 SFT/PEFT 教学代码")
    sub = parser.add_subparsers(dest="command", required=True)

    prepare = sub.add_parser("prepare", help="生成并过滤合成指令数据")
    prepare.add_argument("--config", default="configs/sft_small.json")
    prepare.add_argument("--out-dir", default=None)
    prepare.add_argument("--smoke", action="store_true")
    prepare.add_argument("--raw-items", type=int, default=None)
    prepare.add_argument("--bad-items", type=int, default=None)
    prepare.set_defaults(func=cmd_prepare)

    train = sub.add_parser("train", help="LoRA SFT 训练")
    train.add_argument("--config", default="configs/sft_small.json")
    train.add_argument("--data-dir", default=None)
    train.add_argument("--output-dir", default=None)
    train.add_argument("--max-steps", type=int, default=None)
    train.add_argument("--device", default=None)
    train.add_argument("--limit", type=int, default=None)
    train.add_argument("--smoke", action="store_true")
    train.set_defaults(func=cmd_train)

    evaluate = sub.add_parser("eval", help="held-out 评测")
    evaluate.add_argument("--config", default="configs/sft_small.json")
    evaluate.add_argument("--data-dir", default=None)
    evaluate.add_argument(
        "--mode",
        choices=("base_zero", "base_few", "lora"),
        default="base_zero",
    )
    evaluate.add_argument("--adapter", default=None)
    evaluate.add_argument("--limit", type=int, default=None)
    evaluate.add_argument("--device", default=None)
    evaluate.add_argument("--out-dir", default=None)
    evaluate.set_defaults(func=cmd_eval)

    fixed = sub.add_parser("fixed", help="用 §1 三条固定 prompt 生成 base/adapter 输出")
    fixed.add_argument("--config", default="configs/sft_small.json")
    fixed.add_argument("--mode", choices=("base", "lora", "compare"), default="compare")
    fixed.add_argument("--adapter", default=None)
    fixed.add_argument("--device", default=None)
    fixed.add_argument("--out-dir", default=None)
    fixed.set_defaults(func=cmd_fixed)

    report = sub.add_parser("report", help="打印 eval.json")
    report.add_argument("--eval-json", default="runs/sft_small/eval/base_zero/eval.json")
    report.set_defaults(func=cmd_report)

    merge = sub.add_parser("merge", help="合并 adapter 并验证参数量")
    merge.add_argument("--config", default="configs/sft_small.json")
    merge.add_argument("--adapter", required=True)
    merge.add_argument("--out", default=None)
    merge.add_argument("--device", default=None)
    merge.set_defaults(func=cmd_merge)
    return parser


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
