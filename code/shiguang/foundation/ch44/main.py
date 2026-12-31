"""第 8 章命令行入口：形状、注意力数值、多头、位置、causal、成本、训练。

所有命令都在 code/shiguang/foundation/ch44/ 下执行；默认 CPU、无网络、无 API key。
训练读数受机器/BLAS/版本影响，换机器要重新记录；本文件不写死训练读数。
"""

from __future__ import annotations

import argparse
import statistics

import torch
from torch import nn

from attention import (
    MultiHeadSelfAttention,
    causal_mask,
    scaled_dot_product_attention,
)
from data import (
    INTENTS,
    CharVocab,
    make_ticket_loader,
    make_tickets,
    permute_valid_tokens,
    split_tickets,
)
from model import TransformerBlock, TransformerClassifier, count_parameters
from train import TrainConfig, train_classifier


def _print_fixed_attention(no_scale: bool) -> None:
    q = torch.tensor([[[1.0, 0.0], [0.0, 1.0]]])
    k = q.clone()
    v = torch.tensor([[[1.0, 2.0], [3.0, 4.0]]])
    out, weights = scaled_dot_product_attention(q, k, v, scale=not no_scale)
    print(f"scale={not no_scale}")
    print(
        "scores=", q @ k.transpose(-2, -1) / (2**0.5) if not no_scale else q @ k.transpose(-2, -1)
    )
    print("weights=", weights)
    print("output=", out)
    print("row_sums=", weights.sum(dim=-1))


def cmd_inspect(_args: argparse.Namespace) -> None:
    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    lengths = [len(ticket.text) for ticket in tickets]

    print(
        f"tickets={len(tickets)}  "
        f"train/val/test={len(split.train)}/{len(split.val)}/{len(split.test)}"
    )
    print(
        f"vocab={len(vocab)}  "
        f"length min/median/max={min(lengths)}/{statistics.median(lengths)}/{max(lengths)}"
    )

    loader = make_ticket_loader(split.train, vocab, batch_size=4)
    ids, batch_lengths, mask, labels = next(iter(loader))
    model = TransformerClassifier(len(vocab), num_classes=len(INTENTS))
    model.eval()
    with torch.no_grad():
        x = model.embed(ids) + model.pe[: ids.size(1)].unsqueeze(0)
        q = model.blocks[0].attn.w_q(x)
        q = q.reshape(ids.size(0), ids.size(1), model.blocks[0].attn.n_heads, -1)
        q = q.transpose(1, 2)

    print(
        f"batch ids={tuple(ids.shape)} lengths={tuple(batch_lengths.shape)} "
        f"mask={tuple(mask.shape)} labels={tuple(labels.shape)}"
    )
    print(f"x={tuple(x.shape)}  q={tuple(q.shape)}")
    print(f"params={count_parameters(model)}  pe={tuple(model.pe.shape)}")


def cmd_attention(args: argparse.Namespace) -> None:
    torch.set_printoptions(precision=4, sci_mode=False)
    _print_fixed_attention(no_scale=args.no_scale)

    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    loader = make_ticket_loader(split.train, vocab, batch_size=4)
    ids, lengths, key_mask, _labels = next(iter(loader))
    model = TransformerClassifier(len(vocab), num_classes=len(INTENTS))
    model.eval()
    with torch.no_grad():
        x = model.embed(ids) + model.pe[: ids.size(1)].unsqueeze(0)
        batch, length = ids.shape
        mask = key_mask[:, None, :].expand(batch, length, length)
        _out, weights = model.blocks[0].attn(x, mask, use_scale=not args.no_scale)

    print("real batch: weights[0,0][:4,:8]=", weights[0, 0, :4, :8])
    print("real batch: row_sums[:4]=", weights[0, 0, :4].sum(dim=-1))
    masked = weights[0, 0][:, ~key_mask[0]]
    print("real batch: masked_key_weight_max=", float(masked.max()) if masked.numel() else 0.0)


def cmd_heads(args: argparse.Namespace) -> None:
    torch.manual_seed(0)
    x = torch.randn(2, 5, 8)
    heads = [int(item) for item in args.n_heads.split(",") if item]
    for n_heads in heads:
        module = MultiHeadSelfAttention(d_model=8, n_heads=n_heads, dropout=0.0)
        module.eval()
        with torch.no_grad():
            out, weights = module(x)
        print(
            f"heads={n_heads} params={count_parameters(module)} "
            f"out={tuple(out.shape)} weights={tuple(weights.shape)}"
        )


def cmd_position(args: argparse.Namespace) -> None:
    torch.set_printoptions(precision=6, sci_mode=False)
    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    loader = make_ticket_loader(split.val, vocab, batch_size=args.batch_size)
    ids, lengths, _mask, _labels = next(iter(loader))

    torch.manual_seed(0)
    model = TransformerClassifier(
        len(vocab),
        num_classes=len(INTENTS),
        d_model=32,
        n_heads=4,
        n_layers=1,
        d_ff=64,
        dropout=0.0,
    )
    model.eval()
    generator = torch.Generator().manual_seed(123)
    permuted = permute_valid_tokens(ids, lengths, generator)

    with torch.no_grad():
        no_pos = model(ids, lengths, use_pos=False)
        no_pos_perm = model(permuted, lengths, use_pos=False)
        with_pos = model(ids, lengths, use_pos=True)
        with_pos_perm = model(permuted, lengths, use_pos=True)

    diff_no = float((no_pos - no_pos_perm).abs().max().item())
    diff_with = float((with_pos - with_pos_perm).abs().max().item())
    print("permutation test (max |logit diff|):")
    print(f"  without PE: {diff_no:.6f}")
    print(f"  with PE:    {diff_with:.6f}")
    print(
        "读法：no-PE 接近 0 表示模型无法利用顺序（接近无序集合）；with-PE 明显大于 0 表示位置进入模型。"
    )


def cmd_causal(args: argparse.Namespace) -> None:
    torch.set_printoptions(precision=8, sci_mode=False)
    torch.manual_seed(0)
    length = args.length
    ids = torch.randint(1, 32, (2, length))
    embed = torch.nn.Embedding(32, 16)
    block = TransformerBlock(d_model=16, n_heads=2, d_ff=32, dropout=0.0)
    block.eval()

    causal = causal_mask(length).unsqueeze(0).expand(2, length, length)
    with torch.no_grad():
        x = embed(ids)
        out_causal, _ = block(x, causal)
        changed_ids = ids.clone()
        changed_ids[:, -1] = (changed_ids[:, -1] + 1) % embed.num_embeddings
        changed = embed(changed_ids)
        out_causal_changed, _ = block(changed, causal)
        out_bidir, _ = block(x, None)
        out_bidir_changed, _ = block(changed, None)

    causal_diff = float((out_causal[:, :-1] - out_causal_changed[:, :-1]).abs().max().item())
    bidir_diff = float((out_bidir[:, :-1] - out_bidir_changed[:, :-1]).abs().max().item())
    print(f"causal mask: prefix output diff={causal_diff:.8f}")
    print(f"bidirectional: prefix output diff={bidir_diff:.8f}")
    print("读法：causal 下改最后一个 token 的 id，前缀输出不变；双向注意力下前缀输出会变。")


def cmd_cost(args: argparse.Namespace) -> None:
    lengths = [int(item) for item in args.lengths.split(",") if item]
    base = lengths[0]
    print(f"batch_size={args.batch_size}  d_model 只影响每元素的计算量，不改变矩阵元素数")
    for length in lengths:
        scores = args.batch_size * length * length
        print(
            f"T={length:<4d} scores={scores:>8d}  relative={scores / (args.batch_size * base * base):.1f}x"
        )


def cmd_train(args: argparse.Namespace) -> None:
    config = TrainConfig(
        seed=args.seed,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        d_model=args.d_model,
        n_heads=args.n_heads,
        n_layers=args.n_layers,
        d_ff=args.d_ff,
        dropout=args.dropout,
        max_len=args.max_len,
        use_pos=not args.no_pos,
        use_scale=not args.no_scale,
    )
    result = train_classifier(config, use_test=args.test)
    data = result["data"]
    print(
        f"config: d_model={config.d_model} heads={config.n_heads} "
        f"layers={config.n_layers} d_ff={config.d_ff} "
        f"dropout={config.dropout} max_len={config.max_len}"
    )
    print(
        f"data: tickets={data['tickets']} "
        f"train/val/test={data['train']}/{data['val']}/{data['test']} "
        f"vocab={result['vocab_size']}"
    )
    print(f"params={result['parameters']}  use_pos={config.use_pos}  use_scale={config.use_scale}")
    for row in result["history"]:
        print(
            f"epoch={row['epoch']:>2}  train_loss={row['train_loss']:.4f}  "
            f"val_loss={row['val_loss']:.4f}  val_acc={row['val_accuracy']:.4f}  "
            f"val_macro_f1={row['val_macro_f1']:.4f}"
        )
    val = result["val"]
    print(
        f"best_epoch={result['best_epoch']}  "
        f"val loss={val['loss']:.4f} acc={val['accuracy']:.4f} "
        f"macro_f1={val['macro_f1']:.4f} n={val['count']}"
    )
    print("bucket_thresholds:", val["bucket_thresholds"])
    print("bucket_acc:", val["buckets"])
    print("confusion:", val["confusion"])
    if result["test"] is not None:
        test = result["test"]
        print(
            f"test loss={test['loss']:.4f} acc={test['accuracy']:.4f} "
            f"macro_f1={test['macro_f1']:.4f} n={test['count']}"
        )


def cmd_smoke(_args: argparse.Namespace) -> None:
    tickets = make_tickets(seed=707)
    split = split_tickets(tickets, seed=717)
    vocab = CharVocab.build([ticket.text for ticket in split.train])
    loader = make_ticket_loader(split.train, vocab, batch_size=16, shuffle=True)
    ids, lengths, _mask, labels = next(iter(loader))

    torch.manual_seed(0)
    model = TransformerClassifier(len(vocab), num_classes=len(INTENTS))
    model.train()
    logits = model(ids, lengths)
    loss = nn.CrossEntropyLoss()(logits, labels)
    loss.backward()
    finite_loss = bool(torch.isfinite(loss).item())
    finite_grads = all(
        parameter.grad is None or bool(torch.isfinite(parameter.grad).all().item())
        for parameter in model.parameters()
    )
    ok = finite_loss and finite_grads
    print(f"smoke {'PASS' if ok else 'FAIL'}  loss={float(loss.item()):.4f}")
    raise SystemExit(0 if ok else 1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 8 章 Attention/Transformer 教学代码")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("inspect", help="数据统计、batch 形状与模型参数量").set_defaults(
        func=cmd_inspect
    )

    attention = sub.add_parser("attention", help="固定 2x2 例子与真实 batch 的注意力权重")
    attention.add_argument("--no-scale", action="store_true", help="去掉 1/sqrt(d_k)")
    attention.set_defaults(func=cmd_attention)

    heads = sub.add_parser("heads", help="多头拆/拼形状与参数量")
    heads.add_argument("--n-heads", default="1,2,4", help="逗号分隔，例如 1,2,4")
    heads.set_defaults(func=cmd_heads)

    position = sub.add_parser("position", help="有无位置编码的置换测试")
    position.add_argument("--batch-size", type=int, default=8)
    position.set_defaults(func=cmd_position)

    causal = sub.add_parser("causal", help="causal mask 的前缀不变测试")
    causal.add_argument("--length", type=int, default=6)
    causal.set_defaults(func=cmd_causal)

    cost = sub.add_parser("cost", help="注意力矩阵随 T 的元素数与相对倍数")
    cost.add_argument("--lengths", default="32,64,128,256")
    cost.add_argument("--batch-size", type=int, default=8)
    cost.set_defaults(func=cmd_cost)

    train = sub.add_parser("train", help="在合成工单上训练 Transformer 分类器")
    train.add_argument("--seed", type=int, default=727)
    train.add_argument("--epochs", type=int, default=10)
    train.add_argument("--batch-size", type=int, default=32)
    train.add_argument("--lr", type=float, default=3e-4)
    train.add_argument("--d-model", type=int, default=64)
    train.add_argument("--n-heads", type=int, default=4)
    train.add_argument("--n-layers", type=int, default=2)
    train.add_argument("--d-ff", type=int, default=256)
    train.add_argument("--dropout", type=float, default=0.1)
    train.add_argument("--max-len", type=int, default=64)
    train.add_argument("--no-pos", action="store_true", help="诊断：不添加位置编码")
    train.add_argument("--no-scale", action="store_true", help="诊断：不做 1/sqrt(d_k) 缩放")
    train.add_argument("--test", action="store_true", help="最后读一次 test")
    train.set_defaults(func=cmd_train)

    smoke = sub.add_parser("smoke", help="一个 batch 的前向/反向冒烟")
    smoke.set_defaults(func=cmd_smoke)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
