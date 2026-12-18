"""第 7 章数据：合成客服工单、字符级词表、padding/mask 与摘要文档。

所有文本都是运行时构造的教学数据：不是拾光集市真实工单，不含真实用户
文本、真实订单号或个人信息。三类意图与 BIO 实体只是本章教学标签。
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Sequence

import torch
from torch.utils.data import DataLoader, Dataset

INTENTS: tuple[str, ...] = ("物流", "质量", "退款")
ENTITY_TYPES: tuple[str, ...] = ("ORDER_ID", "PRODUCT", "TIME")
BIO_TAGS: tuple[str, ...] = ("O",) + tuple(
    f"{prefix}-{entity}" for entity in ENTITY_TYPES for prefix in ("B", "I")
)
TAG_TO_ID: dict[str, int] = {tag: index for index, tag in enumerate(BIO_TAGS)}
PAD_TAG_ID = -100

PRODUCTS: tuple[str, ...] = ("机械键盘", "蓝牙耳机", "不粘锅")
TIMES: tuple[str, ...] = ("昨天", "今天", "上周")
ISSUES: tuple[str, ...] = (
    "按键失灵",
    "续航明显变短",
    "涂层开始脱落",
    "外壳有划痕",
    "连接偶尔断开",
)
REQUESTS: dict[str, tuple[str, ...]] = {
    "物流": ("想查一下物流到哪了", "什么时候能发货", "麻烦帮我催一下快递"),
    "质量": ("想问这样正常吗", "想问问怎么保养", "这个情况还能继续用吗"),
    "退款": ("想申请退款", "要退货", "希望换货"),
}
NEGATED_REQUESTS: dict[str, tuple[str, ...]] = {
    "物流": ("不用退款，只想知道什么时候发货",),
    "质量": ("不用退款，只想问怎么保养",),
}


@dataclass(frozen=True)
class Ticket:
    """一条合成工单：文本、意图标签、实体 span。"""

    text: str
    intent: str
    spans: tuple[tuple[int, int, str], ...]


@dataclass(frozen=True)
class Split:
    """按意图分层切分后的工单。"""

    train: tuple[Ticket, ...]
    val: tuple[Ticket, ...]
    test: tuple[Ticket, ...]


@dataclass(frozen=True)
class SummaryDoc:
    """一篇多句工单描述；reference 是其中的关键句。"""

    sentences: tuple[str, ...]
    reference: str


def _span(text: str, value: str) -> tuple[int, int, str]:
    start = text.index(value)
    return start, start + len(value), ""


def make_tickets(n_per_class: int = 240, seed: int = 707) -> list[Ticket]:
    """生成三类工单；标签由最后的请求短语决定，不由问题词决定。"""
    rng = random.Random(seed)
    tickets: list[Ticket] = []
    order_no = 1

    for intent in INTENTS:
        for _ in range(n_per_class):
            product = rng.choice(PRODUCTS)
            when = rng.choice(TIMES)
            issue = rng.choice(ISSUES)
            if intent in NEGATED_REQUESTS and rng.random() < 0.25:
                request = rng.choice(NEGATED_REQUESTS[intent])
            else:
                request = rng.choice(REQUESTS[intent])

            order_id = f"SP{order_no:04d}"
            order_no += 1
            text = f"订单 {order_id} 的{product}{when}到货，{issue}，{request}。"

            spans = (
                (*_span(text, order_id)[:2], "ORDER_ID"),
                (*_span(text, product)[:2], "PRODUCT"),
                (*_span(text, when)[:2], "TIME"),
            )
            tickets.append(Ticket(text=text, intent=intent, spans=spans))

    rng.shuffle(tickets)
    return tickets


def split_tickets(tickets: Sequence[Ticket], seed: int = 717) -> Split:
    """按意图 60/20/20 分层切分；240/类 时得到 432/144/144。"""
    rng = random.Random(seed)
    by_intent: dict[str, list[Ticket]] = {intent: [] for intent in INTENTS}
    for ticket in tickets:
        by_intent[ticket.intent].append(ticket)

    train: list[Ticket] = []
    val: list[Ticket] = []
    test: list[Ticket] = []
    for items in by_intent.values():
        rng.shuffle(items)
        n_train = int(len(items) * 0.6)
        n_val = int(len(items) * 0.2)
        train.extend(items[:n_train])
        val.extend(items[n_train : n_train + n_val])
        test.extend(items[n_train + n_val :])

    rng.shuffle(train)
    rng.shuffle(val)
    rng.shuffle(test)
    return Split(tuple(train), tuple(val), tuple(test))


@dataclass(frozen=True)
class CharVocab:
    """字符级词表；只用 train 构建。0 是 <pad>，1 是 <unk>。"""

    chars: tuple[str, ...]
    stoi: dict[str, int]

    @classmethod
    def build(cls, texts: Sequence[str]) -> "CharVocab":
        seen = sorted(set("".join(texts)))
        chars = ("<pad>", "<unk>", *seen)
        return cls(chars=chars, stoi={ch: i for i, ch in enumerate(chars)})

    def encode(self, text: str) -> list[int]:
        return [self.stoi.get(ch, 1) for ch in text]

    def __len__(self) -> int:
        return len(self.chars)


def pad_batch(
    seqs: Sequence[Sequence[int]], pad_id: int = 0
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """把变长 id 序列补成 (B,T)，同时返回 lengths 与 bool mask。"""
    lengths = torch.tensor([len(seq) for seq in seqs], dtype=torch.long)
    max_len = int(lengths.max().item()) if len(seqs) else 0
    ids = torch.full((len(seqs), max_len), pad_id, dtype=torch.long)
    mask = torch.zeros((len(seqs), max_len), dtype=torch.bool)
    for row, seq in enumerate(seqs):
        if seq:
            ids[row, : len(seq)] = torch.tensor(seq, dtype=torch.long)
            mask[row, : len(seq)] = True
    return ids, lengths, mask


class TicketDataset(Dataset):
    def __init__(self, tickets: Sequence[Ticket], vocab: CharVocab) -> None:
        self.tickets = tuple(tickets)
        self.vocab = vocab

    def __len__(self) -> int:
        return len(self.tickets)

    def __getitem__(self, index: int) -> tuple[list[int], int]:
        ticket = self.tickets[index]
        return self.vocab.encode(ticket.text), INTENTS.index(ticket.intent)


def make_ticket_collate(vocab: CharVocab):
    pad_id = vocab.stoi["<pad>"]

    def collate(batch: Sequence[tuple[list[int], int]]):
        seqs = [item[0] for item in batch]
        labels = torch.tensor([item[1] for item in batch], dtype=torch.long)
        ids, lengths, mask = pad_batch(seqs, pad_id=pad_id)
        return ids, lengths, mask, labels

    return collate


def make_ticket_loader(
    tickets: Sequence[Ticket],
    vocab: CharVocab,
    batch_size: int = 32,
    shuffle: bool = False,
) -> DataLoader:
    return DataLoader(
        TicketDataset(tickets, vocab),
        batch_size=batch_size,
        shuffle=shuffle,
        collate_fn=make_ticket_collate(vocab),
    )


def tags_for_ticket(ticket: Ticket) -> list[str]:
    """把实体 span 展开成字符级 BIO 标签。"""
    tags = ["O"] * len(ticket.text)
    for start, end, entity in ticket.spans:
        tags[start] = f"B-{entity}"
        for index in range(start + 1, end):
            tags[index] = f"I-{entity}"
    return tags


class NerDataset(Dataset):
    def __init__(self, tickets: Sequence[Ticket], vocab: CharVocab) -> None:
        self.tickets = tuple(tickets)
        self.vocab = vocab

    def __len__(self) -> int:
        return len(self.tickets)

    def __getitem__(self, index: int) -> tuple[list[int], list[int]]:
        ticket = self.tickets[index]
        ids = self.vocab.encode(ticket.text)
        tags = [TAG_TO_ID[tag] for tag in tags_for_ticket(ticket)]
        return ids, tags


def make_ner_collate(vocab: CharVocab):
    pad_id = vocab.stoi["<pad>"]

    def collate(batch: Sequence[tuple[list[int], list[int]]]):
        seqs = [item[0] for item in batch]
        tag_seqs = [item[1] for item in batch]
        ids, lengths, mask = pad_batch(seqs, pad_id=pad_id)
        tags = torch.full(ids.shape, PAD_TAG_ID, dtype=torch.long)
        for row, tag_seq in enumerate(tag_seqs):
            if tag_seq:
                tags[row, : len(tag_seq)] = torch.tensor(tag_seq, dtype=torch.long)
        return ids, lengths, mask, tags

    return collate


def make_ner_loader(
    tickets: Sequence[Ticket],
    vocab: CharVocab,
    batch_size: int = 32,
    shuffle: bool = False,
) -> DataLoader:
    return DataLoader(
        NerDataset(tickets, vocab),
        batch_size=batch_size,
        shuffle=shuffle,
        collate_fn=make_ner_collate(vocab),
    )


REQUEST_WORDS: tuple[str, ...] = (
    "退款",
    "退货",
    "换货",
    "发货",
    "物流",
    "保养",
    "正常",
    "催",
)
ISSUE_WORDS: tuple[str, ...] = (
    "失灵",
    "续航",
    "涂层",
    "划痕",
    "断开",
    "到货",
    "包装",
)


def make_summary_docs(n: int = 240, seed: int = 707) -> list[SummaryDoc]:
    """生成 240 篇多句描述；reference 是请求句，且不出现在首句。"""
    rng = random.Random(seed)
    docs: list[SummaryDoc] = []

    for index in range(n):
        product = rng.choice(PRODUCTS)
        when = rng.choice(TIMES)
        issue = rng.choice(ISSUES)
        intent = rng.choice(INTENTS)
        request = rng.choice(REQUESTS[intent])
        order_id = f"SP{index + 1:04d}"

        filler = f"订单 {order_id} 的{product}{when}到货。"
        issue_sentence = f"买家说{issue}，已经试过清理和检查。"
        request_sentence = f"买家{request}。"
        sentences = [
            filler,
            issue_sentence,
            request_sentence,
            "买家补充说包装完好，没有磕碰。",
            "买家希望今天给个回复。",
        ]
        rng.shuffle(sentences)
        if sentences[0] == request_sentence:
            sentences[0], sentences[-1] = sentences[-1], sentences[0]

        docs.append(SummaryDoc(sentences=tuple(sentences), reference=request_sentence))

    return docs
