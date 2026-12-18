"""第 9 章数据：合成商品标题与工单文本。

所有文本都是运行时构造的教学数据：不是拾光集市真实商品/工单，不含真实
用户文本、真实订单号或个人信息。型号 K87/K104/TWS-1/TWS-2/MECH-87/
MECH-104 是教学虚构编号，与 `docs/case-shiguang.md` §6.8 的
K0001–K0120 listing_id 无关，不对应真实品牌。
"""

from __future__ import annotations

import random
from typing import Sequence

TITLE_SEED = 909
TICKET_SEED = 707
SUBSET_SEED = 717
N_TITLES = 400
N_TICKETS = 240

CONDITIONS: tuple[str, ...] = ("全新", "九成新", "八成新")
SWITCHES: tuple[str, ...] = ("青轴", "红轴", "茶轴", "静音红轴")
KEY_COUNTS: tuple[int, ...] = (61, 68, 87, 104)
MODELS: tuple[str, ...] = ("K87", "K104", "TWS-1", "TWS-2", "MECH-87", "MECH-104")
KEYBOARD_MODELS: tuple[str, ...] = ("K87", "K104", "MECH-87", "MECH-104")
EARBUD_MODELS: tuple[str, ...] = ("TWS-1", "TWS-2")

# 与第 7 章同源的工单模板；只复制文本生成逻辑，不跨章 import。
INTENTS: tuple[str, ...] = ("物流", "质量", "退款")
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

COUNT_SENTENCES: tuple[str, ...] = (
    "K87 机械键盘 九成新 青轴 箱说全 RGB 背光",
    "The mechanical keyboard is in like-new condition with original packaging.",
    "def add(a, b): return a + b",
    "✨九成新✨ 键盘无划痕",
)


def make_titles(n: int = N_TITLES, seed: int = TITLE_SEED) -> list[str]:
    """生成 n 条合成商品标题：键盘 75%、耳机 15%、不粘锅 10%。"""
    rng = random.Random(seed)
    titles: list[str] = []
    for index in range(n):
        bucket = index % 20
        if bucket < 15:
            model = rng.choice(KEYBOARD_MODELS)
            condition = rng.choice(CONDITIONS)
            switch = rng.choice(SWITCHES)
            keys = rng.choice(KEY_COUNTS)
            box = rng.choice(("箱说全", "单主机"))
            rgb = " RGB 背光" if rng.random() < 0.35 else ""
            title = f"{model} {keys} 键机械键盘 {condition} {switch} {box}{rgb}"
        elif bucket < 18:
            model = rng.choice(EARBUD_MODELS)
            condition = rng.choice(CONDITIONS)
            box = rng.choice(("箱说全", "单耳机"))
            title = f"{model} 蓝牙耳机 {condition} {box}"
        else:
            condition = rng.choice(CONDITIONS)
            size = rng.choice((24, 26, 28, 30))
            shipping = rng.choice(("包邮", "自提"))
            title = f"不粘锅 {condition} {size}cm {shipping}"
        if rng.random() < 0.12:
            title = f"✨{title}✨"
        titles.append(title)

    # 开场句固定出现 K87 与 87 键；其余标题仍由 seed 决定。
    titles[0] = "K87 87 键机械键盘 九成新 青轴 箱说全 RGB 背光"
    return titles


def make_tickets(
    n: int = N_TICKETS,
    seed: int = TICKET_SEED,
    subset_seed: int = SUBSET_SEED,
) -> list[str]:
    """复制第 7 章工单生成器：720 条文本，按 subset_seed（默认 717）洗牌后取前 n 条。"""
    rng = random.Random(seed)
    tickets: list[str] = []
    order_no = 1
    for intent in INTENTS:
        for _ in range(240):
            product = rng.choice(PRODUCTS)
            when = rng.choice(TIMES)
            issue = rng.choice(ISSUES)
            if intent in NEGATED_REQUESTS and rng.random() < 0.25:
                request = rng.choice(NEGATED_REQUESTS[intent])
            else:
                request = rng.choice(REQUESTS[intent])
            order_id = f"SP{order_no:04d}"
            order_no += 1
            tickets.append(f"订单 {order_id} 的{product}{when}到货，{issue}，{request}。")
    random.Random(subset_seed).shuffle(tickets)
    return tickets[:n]


def make_corpus() -> list[str]:
    """400 条标题 + 240 条工单，共 640 条短文本。"""
    return make_titles() + make_tickets()


def make_count_sentences() -> tuple[str, ...]:
    """固定四句，用于字符数/token 数对照；改动后要同步正文表 9.3。"""
    return COUNT_SENTENCES


def corpus_summary(corpus: Sequence[str]) -> str:
    """一行摘要，方便 README 与 `main.py bpe` 输出核对。"""
    chars = sorted({ch for text in corpus for ch in text})
    return f"texts={len(corpus)} chars={len(chars)}"
