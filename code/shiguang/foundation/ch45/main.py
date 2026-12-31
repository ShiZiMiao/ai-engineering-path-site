"""第 9 章命令行入口。

离线命令：`bpe`、`encode`、`count`、`embed`、`smoke`。
联网命令：`compare`（Qwen/GPT-2 tokenizer）、`hf`（tiny 中文 BERT + 模型卡）。
"""

from __future__ import annotations

import argparse
import sys

from bpe import BPETokenizer
from data import COUNT_SENTENCES, corpus_summary, make_corpus


def _train_tokenizer() -> BPETokenizer:
    tokenizer = BPETokenizer()
    tokenizer.train(make_corpus(), vocab_size=300, min_frequency=2)
    return tokenizer


def cmd_bpe(_: argparse.Namespace) -> None:
    corpus = make_corpus()
    tokenizer = _train_tokenizer()
    print(corpus_summary(corpus))
    print(f"vocab={len(tokenizer)} merges={len(tokenizer.merges)}")
    print("first merges:")
    for line in tokenizer.merges_preview(6):
        print(f"  {line}")
    text = COUNT_SENTENCES[0]
    tokens = tokenizer.tokenize(text)
    ids = tokenizer.encode(text)
    print(f"sample chars={len(text)} tokens={len(tokens)}")
    print(f"sample tokens={tokens}")
    print(f"sample ids={ids}")
    print(f"sample decode={tokenizer.decode(ids)!r}")
    ok = sum(tokenizer.decode(tokenizer.encode(item)) == item for item in corpus)
    print(f"round_trip={ok}/{len(corpus)}")


def cmd_encode(args: argparse.Namespace) -> None:
    tokenizer = _train_tokenizer()
    text = args.text
    tokens = tokenizer.tokenize(text)
    ids = tokenizer.encode(text)
    decoded = tokenizer.decode(ids)
    print(f"text={text}")
    print(f"chars={len(text)} chars_nonspace={len(text.replace(' ', ''))}")
    print(f"tokens({len(tokens)})={tokens}")
    print(f"ids={ids}")
    print(f"decode={decoded!r} round_trip={decoded == text}")


def cmd_count(_: argparse.Namespace) -> None:
    tokenizer = _train_tokenizer()
    print(f"{'chars':>5} {'no_space':>8} {'bpe':>4}  text")
    for text in COUNT_SENTENCES:
        print(
            f"{len(text):>5} {len(text.replace(' ', '')):>8} "
            f"{len(tokenizer.tokenize(text)):>4}  {text}"
        )


def cmd_embed(_: argparse.Namespace) -> None:
    import embedding

    embedding.demo()


def cmd_compare(args: argparse.Namespace) -> None:
    import hf_demo

    hf_demo.compare_tokenizers(
        COUNT_SENTENCES,
        qwen_revision=args.qwen_revision,
        gpt2_revision=args.gpt2_revision,
        local_files_only=args.local_files_only,
    )


def cmd_hf(args: argparse.Namespace) -> None:
    import hf_demo

    failed = hf_demo.run(
        model_id=args.model,
        revision=args.revision,
        local_files_only=args.local_files_only,
    )
    if failed:
        raise SystemExit(1)


def cmd_smoke(_: argparse.Namespace) -> None:
    tokenizer = _train_tokenizer()
    text = COUNT_SENTENCES[0]
    decoded = tokenizer.decode(tokenizer.encode(text))
    if decoded != text:
        raise SystemExit(f"round-trip failed: {decoded!r} != {text!r}")
    import embedding

    module = embedding.make_embedding()
    if tuple(module.weight.shape) != (12, 8):
        raise SystemExit("embedding shape mismatch")
    print(f"smoke PASS vocab={len(tokenizer)} merges={len(tokenizer.merges)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 9 章：Tokenizer/Embedding/HuggingFace")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("bpe", help="训练手写 BPE 并打印合并/往返结果")

    encode_parser = subparsers.add_parser("encode", help="切分一条文本")
    encode_parser.add_argument("text", type=str)

    subparsers.add_parser("count", help="固定句子的字符数与 BPE token 数")
    subparsers.add_parser("embed", help="随机初始化 embedding 查表/余弦（离线）")

    compare_parser = subparsers.add_parser("compare", help="Qwen vs GPT-2 token 数")
    compare_parser.add_argument("--qwen-revision", default="main")
    compare_parser.add_argument("--gpt2-revision", default="main")
    compare_parser.add_argument("--local-files-only", action="store_true")

    hf_parser = subparsers.add_parser("hf", help="tiny 中文 BERT + 模型卡（联网/缓存）")
    hf_parser.add_argument("--model", default="ckiplab/bert-tiny-chinese")
    hf_parser.add_argument("--revision", default="main")
    hf_parser.add_argument("--local-files-only", action="store_true")

    subparsers.add_parser("smoke", help="离线 smoke：BPE 往返 + embedding 形状")
    return parser


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = build_parser()
    args = parser.parse_args()
    handlers = {
        "bpe": cmd_bpe,
        "encode": cmd_encode,
        "count": cmd_count,
        "embed": cmd_embed,
        "compare": cmd_compare,
        "hf": cmd_hf,
        "smoke": cmd_smoke,
    }
    handlers[args.command](args)


if __name__ == "__main__":
    main()
