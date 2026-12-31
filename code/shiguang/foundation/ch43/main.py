"""第 7 章命令行入口：样本、训练、梯度诊断、NER、摘要与冒烟。

所有命令都在 code/shiguang/foundation/ch43/ 下执行；默认 CPU、无网络、
无 API key。训练读数受机器/BLAS/版本影响，换机器要重新记录。
"""

from __future__ import annotations

import argparse
import math
import statistics

import torch

from data import (
    INTENTS,
    CharVocab,
    make_summary_docs,
    make_ticket_loader,
    make_tickets,
    split_tickets,
)
from model import ManualRNNClassifier, count_parameters, masked_mean
from tasks import evaluate_summary
from train import TrainConfig, gradient_norms, train_classifier, train_tagger


def _print_classifier(result: dict) -> None:
    print(
        f"model={result['model_name']}  params={result['parameters']}  vocab={result['vocab_size']}"
    )
    print(f"use_mask={result['use_mask']}  best_epoch={result['best_epoch']}")
    for row in result["history"]:
        print(
            f"epoch={row['epoch']:>2}  train_loss={row['train_loss']:.4f}  "
            f"val_loss={row['val_loss']:.4f}  val_acc={row['val_accuracy']:.4f}  "
            f"val_macro_f1={row['val_macro_f1']:.4f}"
        )
    val = result["val"]
    print(
        f"val  loss={val['loss']:.4f}  acc={val['accuracy']:.4f}  "
        f"macro_f1={val['macro_f1']:.4f}  n={val['count']}"
    )
    print("bucket_acc:", {key: value for key, value in val["buckets"].items()})
    print("bucket_thresholds:", val["bucket_thresholds"])
    print("per_class:", [f"{name}:{row['f1']:.3f}" for name, row in zip(INTENTS, val["per_class"])])
    print("confusion:", val["confusion"])
    if result["test"] is not None:
        test = result["test"]
        print(
            f"test loss={test['loss']:.4f}  acc={test['accuracy']:.4f}  "
            f"macro_f1={test['macro_f1']:.4f}  n={test['count']}"
        )
        print("test confusion:", test["confusion"])


def cmd_inspect(args: argparse.Namespace) -> None:
    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    lengths = [len(ticket.text) for ticket in tickets]

    print(
        f"tickets={len(tickets)}  train/val/test={len(split.train)}/{len(split.val)}/{len(split.test)}"
    )
    print(
        f"vocab={len(vocab)}  length min/median/max={min(lengths)}/{statistics.median(lengths)}/{max(lengths)}"
    )
    for ticket in tickets[:3]:
        print(f"[{ticket.intent}] {ticket.text}")
        print("  spans:", ticket.spans)

    loader = make_ticket_loader(split.train, vocab, batch_size=4)
    ids, batch_lengths, mask, labels = next(iter(loader))
    print(
        f"batch ids={tuple(ids.shape)} lengths={tuple(batch_lengths.shape)} mask={tuple(mask.shape)} labels={tuple(labels.shape)}"
    )
    print("ids[0]:", ids[0].tolist())
    print("mask[0]:", mask[0].tolist())

    model = ManualRNNClassifier(len(vocab))
    with_mask = model(ids, batch_lengths, use_mask=True)
    no_mask = model(ids, batch_lengths, use_mask=False)
    print(f"logits={tuple(with_mask.shape)}  params={count_parameters(model)}")
    print("masked vs no-mask logits[0]:", with_mask[0].tolist(), no_mask[0].tolist())

    doc = make_summary_docs(n=1, seed=707)[0]
    print("summary sentences:", doc.sentences)
    print("summary reference:", doc.reference)


def cmd_train(args: argparse.Namespace) -> None:
    config = TrainConfig(seed=args.seed, epochs=args.epochs, batch_size=args.batch_size)
    result = train_classifier(
        model_name=args.model,
        config=config,
        no_mask=args.no_mask,
        use_test=args.test,
    )
    _print_classifier(result)


def cmd_grad(args: argparse.Namespace) -> None:
    lengths = tuple(int(item) for item in args.lengths.split(",") if item.strip())
    rows = gradient_norms(lengths=lengths, seed=args.seed)
    print("kind  length  grad_norm")
    for row in rows:
        print(f"{row['kind']:>4}  {row['length']:>6}  {row['grad_norm']:.6e}")


def cmd_ner(args: argparse.Namespace) -> None:
    config = TrainConfig(seed=args.seed, epochs=args.epochs, batch_size=args.batch_size)
    result = train_tagger(config=config, shift=args.shift, use_test=args.test)
    print(
        f"params={result['parameters']}  vocab={result['vocab_size']}  "
        f"best_epoch={result['best_epoch']}  shift={result['shift']}"
    )
    for row in result["history"]:
        print(
            f"epoch={row['epoch']:>2}  train_loss={row['train_loss']:.4f}  "
            f"val_loss={row['val_loss']:.4f}  val_span_f1={row['val_span_f1']:.4f}"
        )
    for split_name in ("val", "test"):
        metrics = result[split_name]
        if metrics is None:
            continue
        micro = metrics["span_micro"]
        print(
            f"{split_name}  loss={metrics['loss']:.4f}  token_acc={metrics['token_accuracy']:.4f}  "
            f"all_O_acc={metrics['all_o_accuracy']:.4f}  span_P/R/F1="
            f"{micro['precision']:.4f}/{micro['recall']:.4f}/{micro['f1']:.4f}"
        )
        per_type = metrics["span_per_type"]
        print(
            "  per_type:",
            {name: f"{row['f1']:.3f}" for name, row in per_type.items()},
        )


def cmd_mask(_args: argparse.Namespace) -> None:
    """固定张量诊断：padding 参与 mean 时，表示与 logit 会变。"""
    h_all = torch.tensor([[[1.0, 1.0], [3.0, 3.0], [9.0, 9.0]]])
    mask = torch.tensor([[True, True, False]])
    masked = masked_mean(h_all, mask)
    unmasked = h_all.mean(dim=1)
    head = torch.tensor([[1.0, 0.0]])
    print("h_all[0]:", h_all[0].tolist())
    print("mask[0]:", mask[0].tolist())
    print(
        f"masked pooled={[round(value, 4) for value in masked[0].tolist()]}  "
        f"logit={(masked @ head.T)[0, 0]:.4f}"
    )
    print(
        f"no-mask pooled={[round(value, 4) for value in unmasked[0].tolist()]}  "
        f"logit={(unmasked @ head.T)[0, 0]:.4f}"
    )


def cmd_summary(args: argparse.Namespace) -> None:
    docs = make_summary_docs(n=240, seed=707)
    scorers = ("lead", "keyword") if args.scorer == "both" else (args.scorer,)
    for scorer in scorers:
        scores = evaluate_summary(docs, scorer)
        print(
            f"scorer={scorer}  ROUGE-L P/R/F1="
            f"{scores['precision']:.4f}/{scores['recall']:.4f}/{scores['f1']:.4f}"
        )


def cmd_smoke(args: argparse.Namespace) -> None:
    config = TrainConfig(seed=args.seed, epochs=1, batch_size=64)
    result = train_classifier("rnn", config)
    losses = [row["train_loss"] for row in result["history"]]
    if not losses or not all(math.isfinite(value) for value in losses):
        raise SystemExit("smoke failed: loss is not finite")
    print(f"smoke PASS  train_loss={losses[0]:.4f}  val_acc={result['val']['accuracy']:.4f}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 7 章：序列模型与 NLP 核心任务")
    subparsers = parser.add_subparsers(dest="command", required=True)

    inspect_parser = subparsers.add_parser(
        "inspect", help="打印样本、词表、长度与一个 batch 的形状"
    )
    inspect_parser.set_defaults(func=cmd_inspect)

    train_parser = subparsers.add_parser("train", help="训练工单三分类器")
    train_parser.add_argument("--model", choices=("rnn", "lstm"), default="rnn")
    train_parser.add_argument("--seed", type=int, default=727)
    train_parser.add_argument("--epochs", type=int, default=10)
    train_parser.add_argument("--batch-size", type=int, default=32)
    train_parser.add_argument(
        "--no-mask", action="store_true", help="失败版：padding 参与 mean pooling"
    )
    train_parser.add_argument("--test", action="store_true", help="最后读一次 test")
    train_parser.set_defaults(func=cmd_train)

    grad_parser = subparsers.add_parser("grad", help="长序列梯度范数诊断")
    grad_parser.add_argument("--lengths", default="20,50,100,200")
    grad_parser.add_argument("--seed", type=int, default=747)
    grad_parser.set_defaults(func=cmd_grad)

    ner_parser = subparsers.add_parser("ner", help="训练字符级 NER tagger")
    ner_parser.add_argument("--seed", type=int, default=737)
    ner_parser.add_argument("--epochs", type=int, default=10)
    ner_parser.add_argument("--batch-size", type=int, default=32)
    ner_parser.add_argument("--shift", type=int, default=0, help="失败版：把标签整体错位")
    ner_parser.add_argument("--test", action="store_true", help="最终基线才读一次 test")
    ner_parser.set_defaults(func=cmd_ner)

    mask_parser = subparsers.add_parser("mask", help="固定张量 mask 诊断")
    mask_parser.set_defaults(func=cmd_mask)

    summary_parser = subparsers.add_parser("summary", help="抽取式摘要与 ROUGE-L")
    summary_parser.add_argument("--scorer", choices=("lead", "keyword", "both"), default="both")
    summary_parser.set_defaults(func=cmd_summary)

    smoke_parser = subparsers.add_parser("smoke", help="1 epoch 冒烟")
    smoke_parser.add_argument("--seed", type=int, default=727)
    smoke_parser.set_defaults(func=cmd_smoke)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
