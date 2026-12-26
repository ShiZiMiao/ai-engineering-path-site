"""第 10 章数据：三领域合成语料（教学构造）。

语料是运行时生成的“已分词”短文档：键盘、耳机、不粘锅三个领域，每个领域
有自己的词和固定搭配。它不是拾光集市真实商品/工单，不含真实用户文本、
订单号或个人信息；也不登记为正式数据卡（P2 再建卡）。

开场句、领域词与模板沿用第 9 章的三品类合成标题，成色/轴体/键数口径
参照 `docs/case-shiguang.md` §6.9；本文件就地生成，不跨章 import。
"""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Sequence

PAD = "<pad>"
UNK = "<unk>"
BOS = "<bos>"
EOS = "<eos>"
PAD_ID, UNK_ID, BOS_ID, EOS_ID = 0, 1, 2, 3
SPECIALS: tuple[str, ...] = (PAD, UNK, BOS, EOS)

SEED = 1010
SPLIT_SEED = 1011
DOMAINS: tuple[str, ...] = ("keyboard", "earbud", "cookware")

CONDITIONS: tuple[str, ...] = ("全新", "九成新", "八成新")
SWITCHES: tuple[str, ...] = ("青轴", "红轴", "茶轴", "静音红轴")
KEY_COUNTS: tuple[int, ...] = (61, 68, 87, 104)
KEYBOARD_MODELS: tuple[str, ...] = ("K87", "K104", "MECH-87", "MECH-104")
EARBUD_MODELS: tuple[str, ...] = ("TWS-1", "TWS-2")
CITIES: tuple[str, ...] = ("北京", "上海", "广州", "深圳", "杭州")
DISTRICTS: tuple[str, ...] = ("朝阳", "浦东", "天河", "南山", "西湖")
SHIPPING: tuple[str, ...] = ("包邮", "自提", "同城")
NOTES: tuple[str, ...] = ("可小刀", "不议价", "支持验货", "介意慎拍")

# 只进 train 的“元文档”：让 heldout 连接词在词表里可见，但不与 heldout 的
# 3-gram 重叠。heldout 文档用不同语序和连接词，保证内容级 held-out。
META_TEXTS: tuple[str, ...] = (
    "heldout 的 在 交易",
    "heldout 的 在 交易 说明",
    "heldout 的 在 交易 备注",
    "heldout 的 在 交易 提示",
)


def _keyboard_document(rng: random.Random) -> str:
    model = rng.choice(KEYBOARD_MODELS)
    keys = rng.choice(KEY_COUNTS)
    condition = rng.choice(CONDITIONS)
    switch = rng.choice(SWITCHES)
    box = rng.choice(("箱说全", "单主机"))
    # 固定空格切分后，box 的下一个 token 是 RGB 或 无背光（不是“背光”）。
    rgb = "RGB 背光" if rng.random() < 0.45 else "无背光"
    note = rng.choice(NOTES)
    city = rng.choice(CITIES)
    district = rng.choice(DISTRICTS)
    return (
        f"{model} {keys} 键 机械 键盘 {condition} {switch} {box} {rgb} "
        f"{rng.choice(SHIPPING)} {city} {district} {note} 实物 拍摄"
    )


def _earbud_document(rng: random.Random) -> str:
    model = rng.choice(EARBUD_MODELS)
    condition = rng.choice(CONDITIONS)
    box = rng.choice(("箱说全", "单耳机"))
    color = rng.choice(("白色", "黑色", "蓝色"))
    battery = rng.choice(("续航 正常", "续航 一般", "电池 健康"))
    note = rng.choice(NOTES)
    city = rng.choice(CITIES)
    district = rng.choice(DISTRICTS)
    return (
        f"{model} 蓝牙 耳机 {condition} {box} {color} {battery} "
        f"{rng.choice(SHIPPING)} {city} {district} {note} 实物 拍摄"
    )


def _cookware_document(rng: random.Random) -> str:
    size = rng.choice((24, 26, 28, 30))
    condition = rng.choice(CONDITIONS)
    coating = rng.choice(("涂层 完好", "涂层 轻微 划痕", "不粘 正常"))
    note = rng.choice(NOTES)
    city = rng.choice(CITIES)
    district = rng.choice(DISTRICTS)
    return (
        f"不粘锅 {size}cm {condition} {coating} "
        f"{rng.choice(SHIPPING)} {city} {district} {note} 实物 拍摄"
    )


def _heldout_keyboard_document(rng: random.Random) -> str:
    condition = rng.choice(CONDITIONS)
    model = rng.choice(KEYBOARD_MODELS)
    city = rng.choice(CITIES)
    district = rng.choice(DISTRICTS)
    shipping = rng.choice(SHIPPING)
    note = rng.choice(NOTES)
    return f"heldout 的 {condition} {model} 键盘 在 {city} {district} {shipping} {note} 交易"


def _heldout_earbud_document(rng: random.Random) -> str:
    condition = rng.choice(CONDITIONS)
    model = rng.choice(EARBUD_MODELS)
    city = rng.choice(CITIES)
    district = rng.choice(DISTRICTS)
    shipping = rng.choice(SHIPPING)
    note = rng.choice(NOTES)
    return f"heldout 的 {condition} {model} 耳机 在 {city} {district} {shipping} {note} 交易"


def _heldout_cookware_document(rng: random.Random) -> str:
    condition = rng.choice(CONDITIONS)
    size = rng.choice((24, 26, 28, 30))
    city = rng.choice(CITIES)
    district = rng.choice(DISTRICTS)
    shipping = rng.choice(SHIPPING)
    note = rng.choice(NOTES)
    return f"heldout 的 {condition} {size}cm 不粘锅 在 {city} {district} {shipping} {note} 交易"


def _unique_documents(
    domain: str,
    maker: Callable[[random.Random], str],
    n: int,
    rng: random.Random,
) -> list[tuple[str, str]]:
    """生成 n 条文本互不相同的文档；避免模板重复造成“假 held-out”。"""
    seen: set[str] = set()
    documents: list[tuple[str, str]] = []
    attempts = 0
    while len(documents) < n:
        attempts += 1
        if attempts > max(1000, n * 200):
            raise RuntimeError(f"{domain} 无法生成 {n} 条不重复文档")
        text = maker(rng)
        if text in seen:
            continue
        seen.add(text)
        documents.append((domain, text))
    return documents


def make_domain_documents(domain: str, n: int, seed: int = SEED) -> list[tuple[str, str]]:
    """生成一个领域的 n 条不重复文档；返回 (domain, text) 列表。"""
    rng = random.Random(seed + DOMAINS.index(domain) * 17)
    makers = {
        "keyboard": _keyboard_document,
        "earbud": _earbud_document,
        "cookware": _cookware_document,
    }
    if domain not in makers:
        raise ValueError(f"未知领域：{domain}")
    return _unique_documents(domain, makers[domain], n, rng)


def make_heldout_documents(
    domain: str,
    n: int,
    seed: int = SEED + 400,
) -> list[tuple[str, str]]:
    """生成 held-out 领域文档：不同语序/连接词，3-gram 与 train 不重叠。"""
    rng = random.Random(seed + 10000 + DOMAINS.index(domain) * 19)
    makers = {
        "keyboard": _heldout_keyboard_document,
        "earbud": _heldout_earbud_document,
        "cookware": _heldout_cookware_document,
    }
    if domain not in makers:
        raise ValueError(f"未知领域：{domain}")
    return _unique_documents(domain, makers[domain], n, rng)


def make_heldout_corpus(n_docs: int = 1200, seed: int = SEED + 400) -> list[tuple[str, str]]:
    """三领域等权的 held-out 语料；用于 val/test，不参与训练。"""
    quotient, remainder = divmod(n_docs, len(DOMAINS))
    documents: list[tuple[str, str]] = []
    for index, domain in enumerate(DOMAINS):
        count = quotient + (1 if index < remainder else 0)
        documents.extend(make_heldout_documents(domain, count, seed=seed))
    random.Random(seed + 777).shuffle(documents)
    return documents


def make_corpus(
    weights: dict[str, float] | None = None,
    n_docs: int = 6000,
    seed: int = SEED,
) -> list[tuple[str, str]]:
    """按领域权重生成混合语料；默认三领域等权。"""
    if weights is None:
        weights = {domain: 1.0 for domain in DOMAINS}
    missing = set(DOMAINS) - set(weights)
    if missing:
        raise ValueError(f"权重缺少领域：{sorted(missing)}")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("权重之和必须为正")
    probabilities = [weights[domain] / total for domain in DOMAINS]
    rng = random.Random(seed + 999)
    chosen = rng.choices(DOMAINS, weights=probabilities, k=n_docs)
    # 每个领域用独立生成器，保证换权重时同一领域的文本不变。
    pools = {domain: make_domain_documents(domain, n_docs, seed=seed) for domain in DOMAINS}
    offsets = {domain: 0 for domain in DOMAINS}
    documents: list[tuple[str, str]] = []
    for domain in chosen:
        documents.append(pools[domain][offsets[domain]])
        offsets[domain] += 1
    return documents


def split_documents(
    documents: Sequence[tuple[str, str]],
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = SPLIT_SEED,
) -> tuple[list[tuple[str, str]], list[tuple[str, str]], list[tuple[str, str]]]:
    """按文档随机切分 train/val/test；三者文档不重叠；和可为 1（train 为空）。

    注意：生成器是模板化的，val/test 与 train 共享模板框架（只换槽位），
    所以这是**同分布 held-out**，不是新领域泛化；新领域泛化用
    `make_heldout_corpus()` 单独构造。
    """
    if not 0 < val_ratio < 1 or not 0 < test_ratio < 1 or val_ratio + test_ratio > 1:
        raise ValueError("val_ratio/test_ratio 必须为正且和不超过 1")
    shuffled = list(documents)
    random.Random(seed).shuffle(shuffled)
    n = len(shuffled)
    n_val = int(n * val_ratio)
    n_test = int(n * test_ratio)
    train = shuffled[: n - n_val - n_test]
    val = shuffled[n - n_val - n_test : n - n_test]
    test = shuffled[n - n_test :]
    return train, val, test


def texts(documents: Sequence[tuple[str, str]]) -> list[str]:
    return [text for _, text in documents]


def build_vocab(documents: Sequence[tuple[str, str]], min_freq: int = 1) -> "Vocab":
    """只用训练文档建词表；special tokens 固定在前四个 id。"""
    counter: Counter[str] = Counter()
    for _, text in documents:
        counter.update(text.split())
    words = sorted(
        word for word, count in counter.items() if count >= min_freq and word not in SPECIALS
    )
    return Vocab(SPECIALS + tuple(words))


@dataclass(frozen=True)
class Vocab:
    itos: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "stoi", {token: index for index, token in enumerate(self.itos)})

    def __len__(self) -> int:
        return len(self.itos)

    def encode(self, text: str, add_bos: bool = True, add_eos: bool = True) -> list[int]:
        ids: list[int] = []
        if add_bos:
            ids.append(BOS_ID)
        for word in text.split():
            ids.append(self.stoi.get(word, UNK_ID))
        if add_eos:
            ids.append(EOS_ID)
        return ids

    def decode(self, ids: Sequence[int]) -> str:
        words: list[str] = []
        for index in ids:
            token = self.itos[index] if 0 <= index < len(self.itos) else UNK
            if token in SPECIALS:
                if token == EOS:
                    words.append("。")
                continue
            words.append(token)
        return " ".join(words)


def encode_documents(vocab: Vocab, documents: Sequence[tuple[str, str]]) -> list[list[int]]:
    return [vocab.encode(text) for _, text in documents]


def flatten_ids(encoded: Sequence[Sequence[int]]) -> list[int]:
    """把文档拼成一条长序列；每篇文档自带 <eos>，窗口可以跨文档。"""
    return [token for document in encoded for token in document]


def make_leaky_train(
    train: Sequence[tuple[str, str]],
    val: Sequence[tuple[str, str]],
    n: int = 80,
) -> list[tuple[str, str]]:
    """污染演示：把前 n 条验证文档混进训练集。只用于 §7 的对照实验。"""
    if n < 0 or n > len(val):
        raise ValueError("n 必须在 0 到 len(val) 之间")
    return list(train) + list(val[:n])


def n_gram_overlap(train_texts: Sequence[str], val_texts: Sequence[str], n: int = 3) -> float:
    """验证集 n-gram 中出现在训练集的比例；用于污染检查。"""
    if n <= 0:
        raise ValueError("n 必须为正")
    train_ngrams: set[tuple[str, ...]] = set()
    for text in train_texts:
        words = text.split()
        for index in range(len(words) - n + 1):
            train_ngrams.add(tuple(words[index : index + n]))
    total = 0
    hit = 0
    for text in val_texts:
        words = text.split()
        for index in range(len(words) - n + 1):
            total += 1
            if tuple(words[index : index + n]) in train_ngrams:
                hit += 1
    return hit / total if total else 0.0


def corpus_summary(documents: Sequence[tuple[str, str]]) -> str:
    counts = Counter(domain for domain, _ in documents)
    tokens = sum(len(text.split()) for _, text in documents)
    return (
        f"documents={len(documents)} tokens={tokens} "
        f"keyboard={counts['keyboard']} earbud={counts['earbud']} "
        f"cookware={counts['cookware']}"
    )
