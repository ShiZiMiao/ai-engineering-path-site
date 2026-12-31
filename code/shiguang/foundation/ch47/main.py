"""第 11 章 P2 小 GPT 的命令行入口。

命令：prepare / tokenize / train / eval / sample / compare / baseline / cards / smoke。
全部 CPU 可跑；L1/L2 不联网，L3 的开源对比另见 README。
"""

from __future__ import annotations

import argparse
import json
import shlex
from pathlib import Path

import torch

from baseline import baseline_report
from cards import print_check
from corpus import build_corpus, read_jsonl, write_jsonl
from evaluate import compare_runs, evaluate_run_dir, load_data
from model import GPTConfig, parameter_breakdown
from sample import generate, load_run
from tokenizer import (
    encode_record,
    special_ids,
    to_example,
    token_stats,
    train_tokenizer,
    vocab_size,
)
from train import TrainConfig, save_split, train_model


def load_config(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _encode_splits(tokenizer, splits: dict[str, list], max_len: int) -> dict[str, torch.Tensor]:
    out: dict[str, torch.Tensor] = {}
    for name, records in splits.items():
        inputs: list[list[int]] = []
        targets: list[list[int]] = []
        for record in records:
            ids = encode_record(tokenizer, record.raw_text, max_len=max_len)
            source, target = to_example(ids)
            inputs.append(source)
            targets.append(target)
        out[f"{name}_inputs"] = torch.tensor(inputs, dtype=torch.long)
        out[f"{name}_targets"] = torch.tensor(targets, dtype=torch.long)
    return out


def _write_splits(bundle: dict, data_dir: Path) -> None:
    for name in ("raw", "clean", "train", "val", "test"):
        write_jsonl(bundle[name], data_dir / f"{name}.jsonl")


def cmd_prepare(args: argparse.Namespace) -> None:
    config = load_config(args.config)
    data_dir = Path(args.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    bundle = build_corpus(
        raw_docs=int(config["corpus"]["raw_docs"]),
        seed=int(config["data_seed"]),
        near_dup_threshold=float(config["corpus"]["near_dup_threshold"]),
        split=tuple(config["corpus"]["split"]),
        leaky=bool(args.leaky_split),
    )
    _write_splits(bundle, data_dir)
    tokenizer = train_tokenizer(
        (record.raw_text for record in bundle["train"]),
        vocab_size=int(config["tokenizer"]["vocab_size"]),
        min_frequency=int(config["tokenizer"]["min_frequency"]),
        save_path=data_dir / "tokenizer.json",
    )
    max_len = int(config["tokenizer"]["max_len"])
    tensors = _encode_splits(tokenizer, {k: bundle[k] for k in ("train", "val", "test")}, max_len)
    for name in ("train", "val", "test"):
        save_split(data_dir / f"{name}.pt", tensors[f"{name}_inputs"], tensors[f"{name}_targets"])
    token_info = token_stats(tokenizer, [r.raw_text for r in bundle["train"]], max_len=max_len)
    model_config = GPTConfig(vocab_size=vocab_size(tokenizer), **config["model"])
    pad_id = special_ids(tokenizer)["<pad>"]
    stats = dict(bundle["stats"])
    stats.update(
        {
            "vocab_size": vocab_size(tokenizer),
            "get_vocab_size": tokenizer.get_vocab_size(),
            "vocab_with_added": vocab_size(tokenizer),
            "pad_id": pad_id,
            "max_len": max_len,
            "tokens_per_char": token_info["tokens_per_char"],
            "unk_rate": token_info["unk_rate"],
            "params": parameter_breakdown(model_config)["total"],
            "train_sequences": int(tensors["train_inputs"].shape[0]),
            "train_positions": int(tensors["train_inputs"].numel()),
            "train_non_pad_tokens": int((tensors["train_inputs"] != pad_id).sum()),
        }
    )
    (data_dir / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"mode={'leaky' if args.leaky_split else 'clean'} exact_overlap={stats['exact_overlap']} "
        f"5gram_train_val={stats['ngram_overlap_train_val']:.4f} "
        f"5gram_train_test={stats['ngram_overlap_train_test']:.4f}"
    )
    print(
        f"raw={stats['raw']} license_dropped={stats['license_dropped']} "
        f"clean_dropped={stats['clean_dropped']} exact_dropped={stats['exact_dropped']} "
        f"near_dropped={stats['near_dropped']} final={stats['final']}"
    )
    print(f"train/val/test={stats['train']}/{stats['val']}/{stats['test']}")
    print(
        f"vocab={stats['vocab_size']} get_vocab_size={stats['get_vocab_size']} "
        f"vocab_with_added={stats['vocab_with_added']} params={stats['params']}"
    )
    print(f"tokens_per_char={stats['tokens_per_char']:.3f} unk_rate={stats['unk_rate']:.4f}")


def cmd_tokenize(args: argparse.Namespace) -> None:
    config = load_config(args.config)
    data_dir = Path(args.data_dir)
    splits = {name: read_jsonl(data_dir / f"{name}.jsonl") for name in ("train", "val", "test")}
    tokenizer = train_tokenizer(
        (record.raw_text for record in splits["train"]),
        vocab_size=int(config["tokenizer"]["vocab_size"]),
        min_frequency=int(config["tokenizer"]["min_frequency"]),
        save_path=data_dir / "tokenizer.json",
    )
    max_len = int(config["tokenizer"]["max_len"])
    tensors = _encode_splits(tokenizer, splits, max_len)
    for name in ("train", "val", "test"):
        save_split(data_dir / f"{name}.pt", tensors[f"{name}_inputs"], tensors[f"{name}_targets"])
    info = token_stats(tokenizer, [r.raw_text for r in splits["train"]], max_len=max_len)
    stats_path = data_dir / "stats.json"
    if stats_path.exists():
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        pad_id = special_ids(tokenizer)["<pad>"]
        stats.update(
            {
                "vocab_size": vocab_size(tokenizer),
                "get_vocab_size": tokenizer.get_vocab_size(),
                "vocab_with_added": vocab_size(tokenizer),
                "pad_id": pad_id,
                "tokens_per_char": info["tokens_per_char"],
                "unk_rate": info["unk_rate"],
                "params": parameter_breakdown(
                    GPTConfig(vocab_size=vocab_size(tokenizer), **config["model"])
                )["total"],
                "train_sequences": int(tensors["train_inputs"].shape[0]),
                "train_positions": int(tensors["train_inputs"].numel()),
                "train_non_pad_tokens": int((tensors["train_inputs"] != pad_id).sum()),
            }
        )
        stats_path.write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"vocab={tokenizer.get_vocab_size()} vocab_with_added={vocab_size(tokenizer)} "
        f"tokens_per_char={info['tokens_per_char']:.3f}"
    )


def cmd_train(args: argparse.Namespace) -> None:
    config = load_config(args.config)
    data = load_data(args.data_dir)
    stats = json.loads((Path(args.data_dir) / "stats.json").read_text(encoding="utf-8"))
    model_config = GPTConfig(vocab_size=int(stats["vocab_size"]), **config["model"])
    train_config = TrainConfig(**config["train"])
    train_config.seed = int(config.get("seed", train_config.seed))
    if args.steps is not None:
        train_config.steps = args.steps
    if args.seed is not None:
        train_config.seed = args.seed
    command_parts = [
        "python",
        "main.py",
        "train",
        "--config",
        str(args.config),
        "--data-dir",
        str(args.data_dir),
        "--run-dir",
        str(args.run_dir),
        "--steps",
        str(train_config.steps),
        "--seed",
        str(train_config.seed),
    ]
    if args.run_id is not None:
        command_parts.extend(["--run-id", str(args.run_id)])
    run = train_model(
        model_config,
        train_config,
        data,
        str(Path(args.data_dir) / "tokenizer.json"),
        args.run_dir,
        device=args.device,
        data_seed=int(config["data_seed"]),
        run_id=args.run_id,
        command=shlex.join(command_parts),
        config_path=str(args.config),
        data_dir=str(args.data_dir),
    )
    print(
        f"run={run['run_id']} params={run['params']} train_loss={run['train_loss']:.4f} val_loss={run['val_loss']:.4f} val_ppl={run['val_ppl']:.2f}"
    )
    print(f"checkpoint={run['checkpoint']}")


def cmd_eval(args: argparse.Namespace) -> None:
    result = evaluate_run_dir(
        args.run,
        args.data_dir,
        device=args.device,
        batch_size=args.batch_size,
        sample=not args.no_sample,
        include_test=args.include_test,
    )
    for split, item in result["metrics"].items():
        print(f"{split}: loss={item['loss']:.4f} ppl={item['ppl']:.2f}")
    print(f"overfit_gap(val-train)={result['overfit_gap']:.4f}")
    if "samples" in result:
        print(f"samples={len(result['samples'])} 写入 {Path(args.run) / 'samples.jsonl'}")


def cmd_sample(args: argparse.Namespace) -> None:
    model, tokenizer, _ = load_run(args.run, device=args.device)
    records: list[dict[str, object]] = []
    for index in range(args.num_samples):
        text = generate(
            model,
            tokenizer,
            args.prompt,
            max_new_tokens=args.max_new_tokens,
            temperature=args.temperature,
            top_k=args.top_k,
            seed=args.seed + index,
            device=args.device,
        )
        records.append(
            {
                "prompt": args.prompt,
                "temperature": args.temperature,
                "top_k": args.top_k,
                "seed": args.seed + index,
                "output": text,
            }
        )
        print(f"--- sample {index + 1} ---")
        print(text)
    if args.out:
        with Path(args.out).open("a", encoding="utf-8") as handle:
            for record in records:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"已追加 {len(records)} 条到 {args.out}")


def cmd_compare(args: argparse.Namespace) -> None:
    rows = compare_runs([part.strip() for part in args.runs.split(",") if part.strip()])
    header = (
        f"{'run_id':>20} {'params':>10} {'steps':>6} {'train':>8} {'val':>8} {'ppl':>8} {'sec':>8}"
    )
    print(header)
    for row in rows:
        print(
            f"{str(row['run_id']):>20} {int(row['params']):>10} {int(row['steps']):>6} "
            f"{float(row['train_loss']):>8.4f} {float(row['val_loss']):>8.4f} "
            f"{float(row['val_ppl']):>8.2f} {float(row['duration_s']):>8.1f}"
        )


def cmd_baseline(args: argparse.Namespace) -> None:
    data = load_data(args.data_dir)
    stats = json.loads((Path(args.data_dir) / "stats.json").read_text(encoding="utf-8"))
    report = baseline_report(
        data["train_inputs"].tolist(),
        data["val_inputs"].tolist(),
        int(stats["vocab_size"]),
        int(data["pad_id"]),
    )
    print(f"bigram_ppl={report['bigram_ppl']:.2f} trigram_ppl={report['trigram_ppl']:.2f}")
    print(f"config={args.config}（同 tokenizer 才可和模型 ppl 对比）")


def cmd_cards(args: argparse.Namespace) -> None:
    raise SystemExit(print_check(args.root))


def cmd_smoke(args: argparse.Namespace) -> None:
    root = Path(args.workdir)
    data_dir = root / "data-smoke"
    run_dir = root / "runs"
    data_dir.mkdir(parents=True, exist_ok=True)
    bundle = build_corpus(raw_docs=240, seed=2041, split=(0.8, 0.1, 0.1))
    _write_splits(bundle, data_dir)
    tokenizer = train_tokenizer(
        (record.raw_text for record in bundle["train"]),
        vocab_size=512,
        min_frequency=1,
        save_path=data_dir / "tokenizer.json",
    )
    tensors = _encode_splits(
        tokenizer, {k: bundle[k] for k in ("train", "val", "test")}, max_len=32
    )
    for name in ("train", "val", "test"):
        save_split(data_dir / f"{name}.pt", tensors[f"{name}_inputs"], tensors[f"{name}_targets"])
    stats = dict(bundle["stats"])
    stats.update(
        {
            "vocab_size": vocab_size(tokenizer),
            "vocab_with_added": vocab_size(tokenizer),
            "pad_id": special_ids(tokenizer)["<pad>"],
            "max_len": 32,
        }
    )
    (data_dir / "stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    model_config = GPTConfig(
        vocab_size=vocab_size(tokenizer),
        d_model=64,
        n_heads=4,
        n_layers=2,
        d_ff=256,
        max_len=32,
        dropout=0.0,
        pos_emb="learned",
    )
    data = load_data(data_dir)
    train_config = TrainConfig(
        batch_size=4,
        steps=2,
        lr=1e-3,
        weight_decay=0.0,
        warmup_steps=1,
        grad_clip=1.0,
        eval_every=1,
        log_every=1,
        seed=7,
    )
    run = train_model(
        model_config,
        train_config,
        data,
        str(data_dir / "tokenizer.json"),
        run_dir,
        device="cpu",
        data_seed=2041,
        run_id="smoke",
        command="python main.py smoke",
        data_dir=str(data_dir),
    )
    if not (Path(run["checkpoint"]).exists()):
        raise AssertionError("smoke 没有生成 checkpoint")
    print(f"smoke ok: params={run['params']} val_loss={run['val_loss']:.4f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 11 章 P2 小 GPT")
    parser.add_argument("--config", default="configs/p2_small.json")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--run-dir", default="runs")
    parser.add_argument("--device", default="cpu")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("prepare", help="生成语料、训练 tokenizer、编码并切分")
    p.add_argument("--config", default=argparse.SUPPRESS)
    p.add_argument("--data-dir", default=argparse.SUPPRESS)
    p.add_argument("--leaky-split", action="store_true", help="先切分再去重，仅用于 leaky 对照")
    p.set_defaults(func=cmd_prepare)

    p = sub.add_parser("tokenize", help="从 data/*.jsonl 重新训练 tokenizer")
    p.add_argument("--config", default=argparse.SUPPRESS)
    p.add_argument("--data-dir", default=argparse.SUPPRESS)
    p.set_defaults(func=cmd_tokenize)

    p = sub.add_parser("train", help="训练 10M 小 GPT")
    p.add_argument("--config", default=argparse.SUPPRESS)
    p.add_argument("--data-dir", default=argparse.SUPPRESS)
    p.add_argument("--run-dir", default=argparse.SUPPRESS)
    p.add_argument("--steps", type=int, default=None)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--run-id", default=None)
    p.add_argument("--device", default=argparse.SUPPRESS)
    p.set_defaults(func=cmd_train)

    p = sub.add_parser("eval", help="train/val/test loss/ppl 与固定 prompt 样例")
    p.add_argument("--run", required=True)
    p.add_argument("--data-dir", default=argparse.SUPPRESS)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--device", default=argparse.SUPPRESS)
    p.add_argument("--no-sample", action="store_true")
    p.add_argument("--include-test", action="store_true", help="最终报告才用；默认不算 test")
    p.set_defaults(func=cmd_eval)

    p = sub.add_parser("sample", help="从一个 checkpoint 采样")
    p.add_argument("--run", required=True)
    p.add_argument("--prompt", required=True)
    p.add_argument("--max-new-tokens", type=int, default=60)
    p.add_argument("--temperature", type=float, default=0.8)
    p.add_argument("--top-k", type=int, default=50)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--num-samples", type=int, default=1)
    p.add_argument("--out", default=None, help="追加写入 JSONL，如 runs/<id>/samples.jsonl")
    p.add_argument("--device", default=argparse.SUPPRESS)
    p.set_defaults(func=cmd_sample)

    p = sub.add_parser("compare", help="比较两个 run.json")
    p.add_argument("--runs", required=True, help="逗号分隔的 run 目录")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("baseline", help="同 tokenizer 的 bigram/trigram ppl")
    p.add_argument("--config", default=argparse.SUPPRESS)
    p.add_argument("--data-dir", default=argparse.SUPPRESS)
    p.set_defaults(func=cmd_baseline)

    p = sub.add_parser("cards", help="检查数据卡/模型卡/运行记录必填项")
    p.add_argument("--root", default=".")
    p.set_defaults(func=cmd_cards)

    p = sub.add_parser("smoke", help="小语料端到端 smoke")
    p.add_argument("--workdir", default=".")
    p.set_defaults(func=cmd_smoke)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
