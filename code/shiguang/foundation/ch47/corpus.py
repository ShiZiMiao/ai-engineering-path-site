"""第 11 章 P2 教学语料的生成、清洗、去重与切分。

数据是运行时生成的合成商品记录，不是拾光集市真实商品文本；不真实抓取，
不含真实个人信息。字段沿用 `docs/case-shiguang.md` §6.1 的四类商品语义。
"""

from __future__ import annotations

import hashlib
import json
import random
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Iterable, Sequence

SEED = 2041
CATEGORIES = ("数码", "图书", "生活用品", "家具")
CONDITIONS = ("全新", "九成新", "八成新")
CATEGORY_ALIASES = {
    "3C": "数码",
    "电子产品": "数码",
    "书籍": "图书",
    "日用品": "生活用品",
    "家居": "家具",
}
ITEMS = {
    "数码": ("机械键盘", "蓝牙耳机", "充电宝", "显示器", "鼠标"),
    "图书": ("教材", "小说", "考研资料", "画册", "词典"),
    "生活用品": ("不粘锅", "台灯", "收纳箱", "保温杯", "电水壶"),
    "家具": ("书桌", "椅子", "书架", "衣柜", "沙发"),
}
PREFIXES = {
    "数码": ("K", "TWS", "PB", "MON", "MS"),
    "图书": ("BK", "NV", "EX", "AL", "DIC"),
    "生活用品": ("PAN", "LAMP", "BOX", "CUP", "KET"),
    "家具": ("DESK", "CHR", "SHELF", "WARD", "SOFA"),
}
SELLING_POINTS = {
    "数码": (
        "青轴",
        "红轴",
        "箱说全",
        "无背光",
        "RGB 背光",
        "降噪",
        "续航久",
        "快充",
        "无划痕",
        "包邮",
    ),
    "图书": ("无笔记", "少量笔记", "正版", "无缺页", "包邮", "塑封未拆"),
    "生活用品": ("全新未拆", "九成新", "无划痕", "易清洗", "包邮", "容量大"),
    "家具": ("自提", "可拆装", "无破损", "九成新", "包邮", "送配件"),
}
# 让 8,400 条 base 记录在 5-gram 上有足够差异；否则模板会互相判成近重复。
TAIL_WORDS = (
    "成色干净",
    "功能正常",
    "配件齐全",
    "无拆修",
    "手感稳定",
    "续航正常",
    "屏幕完好",
    "运行流畅",
    "包装完整",
    "说明在",
    "无划痕",
    "清洗干净",
    "结构稳固",
    "尺寸合适",
    "颜色耐看",
    "做工扎实",
    "使用次数少",
    "无磕碰",
    "支持验货",
    "细节见图",
    "可试用",
    "可小刀",
    "自提优先",
    "包邮",
    "当天发货",
    "周末自提",
    "同城面交",
    "可邮寄",
    "多件优惠",
    "急出",
    "慢出",
    "换新出手",
    "闲置转卖",
    "毕业清仓",
    "搬家出清",
    "朋友送的",
    "多买了一件",
    "家里放不下",
    "升级换代",
    "抽奖所得",
    "公司礼品",
    "尾货处理",
    "样品展示",
    "自用闲置",
    "九成新入手",
    "全新未用",
    "只用过几次",
    "一直闲置",
    "可拆装",
    "送配件",
)
USES = {
    "数码": "适合办公和游戏",
    "图书": "适合复习和阅读",
    "生活用品": "适合日常使用",
    "家具": "适合出租屋和书房",
}
SOURCE_SPECS = (
    ("campus_notes", "synthetic-a", 2),
    ("public_notes", "synthetic-b", 1),
)
SPECIAL_KEYS = ("品类", "成色", "卖点", "标题", "描述")
PII_MARKERS = ("[手机号]", "[微信号]", "身份证", "银行卡")


@dataclass(frozen=True)
class Record:
    """一条教学商品记录；raw_text 是训练时真正看到的文本。"""

    doc_id: str
    source: str
    license: str
    category: str
    condition: str
    selling_points: str
    title: str
    description: str
    raw_text: str
    near_of: str | None = None

    def as_dict(self) -> dict[str, str | None]:
        return asdict(self)


def _tail(index: int, seed: int = SEED) -> str:
    """用独立随机流生成 8 个描述词，拉开 base 记录的 5-gram 距离。"""
    rng = random.Random(seed * 100_000 + index)
    return "、".join(rng.choice(TAIL_WORDS) for _ in range(8))


def _make_doc(
    index: int,
    source: str,
    license_name: str,
    *,
    doc_id: str | None = None,
    noise: bool = True,
) -> Record:
    category = CATEGORIES[index % len(CATEGORIES)]
    item_index = (index // len(CATEGORIES)) % 5
    item = ITEMS[category][item_index]
    prefix = PREFIXES[category][item_index]
    model = f"{prefix}{index:04d}"
    condition = CONDITIONS[(index // 20) % len(CONDITIONS)]
    points = SELLING_POINTS[category]
    sp1 = points[index % len(points)]
    sp2 = points[(index * 3 + 1) % len(points)]
    if sp2 == sp1:
        sp2 = points[(index * 3 + 2) % len(points)]
    shipping = "包邮" if index % 3 else "自提"
    title = f"{model} {item} {condition} {sp1} {sp2} {shipping}"
    description = (
        f"{model} {item}，{condition}，{sp1}，{sp2}。{USES[category]}。卖家补充：{_tail(index)}。"
    )
    raw_text = (
        f"品类：{category}｜成色：{condition}｜卖点：{sp1}、{sp2}"
        f"｜标题：{title}｜描述：{description}"
    )
    if noise and index % 17 == 0:
        raw_text = f"<p>{raw_text}</p>"
    if noise and index % 11 == 0:
        alias = {"数码": "3C", "图书": "书籍", "生活用品": "日用品", "家具": "家居"}[category]
        raw_text = raw_text.replace(f"品类：{category}", f"品类：{alias}", 1)
    if noise and index % 13 == 0:
        raw_text = raw_text.replace("｜", " ｜ ", 1)
    return Record(
        doc_id=doc_id or f"P{index:05d}",
        source=source,
        license=license_name,
        category=category,
        condition=condition,
        selling_points=f"{sp1}、{sp2}",
        title=title,
        description=description,
        raw_text=raw_text,
    )


def _series(n: int, source: str, license_name: str, offset: int) -> list[Record]:
    return [_make_doc(offset + i, source, license_name) for i in range(n)]


NEAR_SUFFIXES = (
    "，可小刀",
    "，可包邮",
    "，可小刀，可包邮",
    "，可小刀，支持验货",
    "，可包邮，当天发货",
    "，可包邮，送配件",
)


def _near_variant(record: Record, index: int) -> Record:
    text = record.raw_text + NEAR_SUFFIXES[index % len(NEAR_SUFFIXES)]
    return replace(record, doc_id=f"P{index:05d}", raw_text=text, near_of=record.doc_id)


def _dirty_doc(index: int, source: str, license_name: str) -> Record:
    category = CATEGORIES[index % len(CATEGORIES)]
    if index % 3 == 0:
        raw_text = ""
    elif index % 3 == 1:
        raw_text = "包邮"
    else:
        raw_text = f"品类：{category}｜成色：九成新｜卖点：[手机号]｜标题：｜描述："
    return Record(
        doc_id=f"P{index:05d}",
        source=source,
        license=license_name,
        category=category,
        condition="九成新",
        selling_points="[手机号]",
        title="",
        description="",
        raw_text=raw_text,
    )


def build_corpus(
    raw_docs: int = 12000,
    seed: int = SEED,
    near_dup_threshold: float = 0.9,
    split: Sequence[float] = (0.8, 0.1, 0.1),
    leaky: bool = False,
) -> dict[str, object]:
    """生成原始语料并切分；`seed` 只控制切分，原始语料生成固定 SEED。"""
    if raw_docs < 100:
        raise ValueError("raw_docs 太小，至少 100")
    base_n = raw_docs * 7 // 10
    exact_n = raw_docs * 5 // 100
    near_n = raw_docs * 10 // 100
    dirty_n = raw_docs * 5 // 100
    unknown_n = raw_docs - base_n - exact_n - near_n - dirty_n

    base_campus = base_n * 2 // 3
    base_public = base_n - base_campus
    exact_campus = exact_n * 2 // 3
    exact_public = exact_n - exact_campus
    near_campus = near_n * 2 // 3
    near_public = near_n - near_campus
    dirty_campus = dirty_n * 2 // 3

    campus = _series(base_campus, "campus_notes", "synthetic-a", 0)
    public = _series(base_public, "public_notes", "synthetic-b", base_campus)
    base = campus + public

    exact = [
        replace(record, doc_id=f"P{raw_docs - unknown_n - exact_n - near_n - dirty_n + i:05d}")
        for i, record in enumerate(campus[:exact_campus] + public[:exact_public])
    ]
    near_start = raw_docs - unknown_n - near_n - dirty_n
    near = [
        _near_variant(record, near_start + i)
        for i, record in enumerate(
            campus[exact_campus : exact_campus + near_campus]
            + public[exact_public : exact_public + near_public]
        )
    ]
    dirty_start = raw_docs - unknown_n - dirty_n
    dirty = [
        _dirty_doc(
            dirty_start + i,
            "campus_notes" if i < dirty_campus else "public_notes",
            "synthetic-a" if i < dirty_campus else "synthetic-b",
        )
        for i in range(dirty_n)
    ]
    unknown_start = raw_docs - unknown_n
    unknown = _series(unknown_n, "unknown_source", "unknown", unknown_start)

    raw = base + exact + near + dirty + unknown
    if len(raw) != raw_docs:
        raise AssertionError(f"raw={len(raw)} != {raw_docs}")

    known = [record for record in raw if record.license != "unknown"]
    license_dropped = len(raw) - len(known)
    cleaned: list[Record] = []
    clean_dropped = 0
    for record in known:
        item = clean_record(record)
        if item is None:
            clean_dropped += 1
        else:
            cleaned.append(item)

    if leaky:
        # 诊断用：先切分再在各自 split 内去重，允许近重复/重复跨 split。
        train, val, test = split_records(cleaned, ratios=split, seed=seed)
        train, exact_train = exact_dedup(train)
        val, exact_val = exact_dedup(val)
        test, exact_test = exact_dedup(test)
        train, near_train = near_dedup(train, threshold=near_dup_threshold)
        val, near_val = near_dedup(val, threshold=near_dup_threshold)
        test, near_test = near_dedup(test, threshold=near_dup_threshold)
        exact_dropped = exact_train + exact_val + exact_test
        near_dropped = near_train + near_val + near_test
        final_kept = train + val + test
    else:
        exact_kept, exact_dropped = exact_dedup(cleaned)
        near_kept, near_dropped = near_dedup(exact_kept, threshold=near_dup_threshold)
        train, val, test = split_records(near_kept, ratios=split, seed=seed)
        final_kept = near_kept

    stats = {
        "raw": len(raw),
        "license_dropped": license_dropped,
        "clean_dropped": clean_dropped,
        "exact_dropped": exact_dropped,
        "near_dropped": near_dropped,
        "final": len(final_kept),
        "train": len(train),
        "val": len(val),
        "test": len(test),
        "seed": seed,
        "near_dup_threshold": near_dup_threshold,
        "exact_overlap": split_exact_overlap(train, val, test),
        "ngram_overlap_train_val": ngram_overlap(train, val, k=5),
        "ngram_overlap_train_test": ngram_overlap(train, test, k=5),
        "leaky": leaky,
    }
    return {
        "raw": raw,
        "clean": final_kept,
        "train": train,
        "val": val,
        "test": test,
        "stats": stats,
    }


def clean_record(record: Record) -> Record | None:
    """清洗一条记录；返回 None 表示该记录被丢弃。"""
    text = strip_html(record.raw_text)
    text = normalize_ws(text)
    if not text:
        return None
    if any(marker in text for marker in PII_MARKERS):
        return None
    fields = parse_fields(text)
    if fields is None:
        return None
    category = CATEGORY_ALIASES.get(fields["品类"], fields["品类"])
    if category not in CATEGORIES:
        return None
    condition = fields["成色"].strip()
    points = fields["卖点"].strip()
    title = normalize_ws(fields["标题"])
    description = normalize_ws(fields["描述"])
    if len(title) < 4 or len(description) < 8:
        return None
    if not points:
        return None
    raw_text = (
        f"品类：{category}｜成色：{condition}｜卖点：{points}｜标题：{title}｜描述：{description}"
    )
    return replace(
        record,
        category=category,
        condition=condition,
        selling_points=points,
        title=title,
        description=description,
        raw_text=raw_text,
    )


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text)


def normalize_ws(text: str) -> str:
    text = text.replace("\u3000", " ")
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"\s*([｜，。、])\s*", r"\1", text)
    return text.strip()


def parse_fields(text: str) -> dict[str, str] | None:
    fields: dict[str, str] = {}
    for part in text.split("｜"):
        if "：" not in part:
            return None
        key, value = part.split("：", 1)
        fields[key.strip()] = value.strip()
    if any(key not in fields for key in SPECIAL_KEYS):
        return None
    return fields


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def exact_dedup(records: Iterable[Record]) -> tuple[list[Record], int]:
    seen: set[str] = set()
    kept: list[Record] = []
    dropped = 0
    for record in records:
        digest = text_hash(record.raw_text)
        if digest in seen:
            dropped += 1
            continue
        seen.add(digest)
        kept.append(record)
    return kept, dropped


def shingles(text: str, k: int = 5) -> set[str]:
    """字符级 k-gram：去掉空白后取连续 k 个字符。"""
    compact = re.sub(r"\s+", "", text)
    if len(compact) < k:
        return {compact} if compact else set()
    return {compact[i : i + k] for i in range(len(compact) - k + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def near_dedup(
    records: Sequence[Record], threshold: float = 0.9, k: int = 5
) -> tuple[list[Record], int]:
    """教学语料的近重复去重：生成器给注入副本打 `near_of`，只验证这一对。

    真实语料没有 `near_of` 标记时，应改用 LSH/MinHash 找候选，避免全量两两比较。
    """
    kept: list[Record] = []
    by_id: dict[str, Record] = {}
    dropped = 0
    for record in records:
        if record.near_of:
            original = by_id.get(record.near_of)
            if (
                original is not None
                and jaccard(shingles(original.raw_text, k=k), shingles(record.raw_text, k=k))
                >= threshold
            ):
                dropped += 1
                continue
        kept.append(record)
        by_id[record.doc_id] = record
    return kept, dropped


def split_records(
    records: Sequence[Record], ratios: Sequence[float] = (0.8, 0.1, 0.1), seed: int = SEED
) -> tuple[list[Record], list[Record], list[Record]]:
    if len(ratios) != 3 or abs(sum(ratios) - 1.0) > 1e-6:
        raise ValueError("ratios 必须是三个数且和为 1")
    shuffled = list(records)
    random.Random(seed).shuffle(shuffled)
    n = len(shuffled)
    n_train = int(n * ratios[0])
    n_val = int(n * ratios[1])
    return shuffled[:n_train], shuffled[n_train : n_train + n_val], shuffled[n_train + n_val :]


def split_exact_overlap(
    train: Sequence[Record], val: Sequence[Record], test: Sequence[Record]
) -> int:
    hashes = [text_hash(record.raw_text) for record in train]
    others = [text_hash(record.raw_text) for record in list(val) + list(test)]
    return len(set(hashes) & set(others))


def ngram_overlap(a: Sequence[Record], b: Sequence[Record], k: int = 5) -> float:
    def grams(records: Sequence[Record]) -> set[str]:
        out: set[str] = set()
        for record in records:
            compact = re.sub(r"\s+", "", record.raw_text)
            out.update(compact[i : i + k] for i in range(max(0, len(compact) - k + 1)))
        return out

    ga, gb = grams(a), grams(b)
    return jaccard(ga, gb)


def write_jsonl(records: Sequence[Record], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record.as_dict(), ensure_ascii=False) + "\n")


def read_jsonl(path: str | Path) -> list[Record]:
    records: list[Record] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                records.append(Record(**json.loads(line)))
    return records
