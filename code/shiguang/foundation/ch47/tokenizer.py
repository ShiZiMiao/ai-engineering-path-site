"""第 11 章：用 HuggingFace `tokenizers` 训练/加载 BPE。

第 9 章已经手写过 BPE；本章不再重写算法，只把训练、special tokens、
定长截断/pad 和 encode/decode 串成项目里可用的工具。
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Sequence

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

SPECIAL_TOKENS = ["<pad>", "<bos>", "<eos>", "<unk>"]


def train_tokenizer(
    texts: Iterable[str],
    vocab_size: int = 4096,
    min_frequency: int = 2,
    save_path: str | Path | None = None,
) -> Tokenizer:
    """在训练集文本上训练 ByteLevel BPE；不把 val/test 混进来。"""
    tokenizer = Tokenizer(models.BPE(unk_token="<unk>"))
    tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tokenizer.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        min_frequency=min_frequency,
        special_tokens=SPECIAL_TOKENS,
        show_progress=False,
    )
    tokenizer.train_from_iterator(texts, trainer=trainer)
    if save_path is not None:
        Path(save_path).parent.mkdir(parents=True, exist_ok=True)
        tokenizer.save(str(save_path))
    return tokenizer


def load_tokenizer(path: str | Path) -> Tokenizer:
    return Tokenizer.from_file(str(path))


def vocab_size(tokenizer: Tokenizer) -> int:
    """含 special/added tokens 的总词表大小；`tokenizers.Tokenizer` 没有 __len__。"""
    return tokenizer.get_vocab_size(with_added_tokens=True)


def special_ids(tokenizer: Tokenizer) -> dict[str, int]:
    ids = {name: tokenizer.token_to_id(name) for name in SPECIAL_TOKENS}
    missing = [name for name, value in ids.items() if value is None]
    if missing:
        raise ValueError(f"tokenizer 缺少 special tokens: {missing}")
    return {name: int(value) for name, value in ids.items()}


def encode_record(tokenizer: Tokenizer, text: str, max_len: int = 128) -> list[int]:
    """一条记录一条样本：<bos> + tokens + <eos>，超长截断，不足 pad。"""
    special = special_ids(tokenizer)
    body = tokenizer.encode(text, add_special_tokens=False).ids
    if len(body) > max_len - 2:
        body = body[: max_len - 2]
    out = [special["<bos>"]] + body + [special["<eos>"]]
    out.extend([special["<pad>"]] * (max_len - len(out)))
    return out


def to_example(ids: Sequence[int]) -> tuple[list[int], list[int]]:
    """输入与目标错一位；pad 目标保留，训练时用 ignore_index 忽略。"""
    if len(ids) < 2:
        raise ValueError("序列至少 2 个 token")
    return list(ids[:-1]), list(ids[1:])


def decode_ids(tokenizer: Tokenizer, ids: Sequence[int], skip_special: bool = True) -> str:
    return tokenizer.decode(list(ids), skip_special_tokens=skip_special)


def token_stats(tokenizer: Tokenizer, texts: Sequence[str], max_len: int = 128) -> dict[str, float]:
    total_tokens = 0
    total_chars = 0
    unk = special_ids(tokenizer)["<unk>"]
    unknown = 0
    for text in texts:
        ids = tokenizer.encode(text, add_special_tokens=False).ids
        total_tokens += len(ids)
        total_chars += len(text)
        unknown += sum(1 for token in ids if token == unk)
    return {
        "documents": float(len(texts)),
        "tokens": float(total_tokens),
        "chars": float(total_chars),
        "tokens_per_char": (total_tokens / total_chars) if total_chars else 0.0,
        "unk_rate": (unknown / total_tokens) if total_tokens else 0.0,
        "vocab_size": float(tokenizer.get_vocab_size()),
        "vocab_with_added": float(vocab_size(tokenizer)),
        "max_len": float(max_len),
    }
