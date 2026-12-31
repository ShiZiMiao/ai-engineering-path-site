"""A2 RAG 教学文档集：只读复用 A1 的 60 篇 KB 与 30 条 RQ。

与 A1 同一口径：商品字段沿用 8 件教学商品，政策只写 4 条退换货规则。
全部 60 篇 KB 入检索索引；KB.split 只作元数据/统计，不作索引过滤；
评测切分只按 RQ.split（dev 20 / test 10），dev 调参、test 只评一次。
本章不新增数据事实、schema、ID、seed 或 gold；结构夹具由 parse.py 在运行期派生，
不写入 kb.jsonl、不计数、不当 gold。
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import TypedDict

GEN_SEED = 3001
SPLIT_SEED = 3002
LICENSE = "教学示例"
VERSION = "v1"

DATA_DIR = Path(__file__).with_name("data")
KB_PATH = DATA_DIR / "kb.jsonl"
RQ_PATH = DATA_DIR / "rq.jsonl"
SUMMARY_PATH = DATA_DIR / "summary.json"

ITEMS: tuple[dict[str, str], ...] = (
    {
        "item_id": "SP001",
        "title": "机械键盘 87键 箱说齐全",
        "price": "300元",
        "condition": "九成新",
        "category": "数码",
    },
    {
        "item_id": "SP002",
        "title": "家用厨具 非管制刀具",
        "price": "80元",
        "condition": "九成新",
        "category": "生活用品",
    },
    {
        "item_id": "SP003",
        "title": "降噪耳机",
        "price": "450元",
        "condition": "八成新",
        "category": "数码",
    },
    {
        "item_id": "SP004",
        "title": "高等数学教材",
        "price": "25元",
        "condition": "八成新",
        "category": "图书",
    },
    {
        "item_id": "SP005",
        "title": "护眼台灯",
        "price": "45元",
        "condition": "全新",
        "category": "生活用品",
    },
    {
        "item_id": "SP006",
        "title": "折叠书桌",
        "price": "120元",
        "condition": "八成新",
        "category": "家具",
    },
    {
        "item_id": "SP007",
        "title": "布艺沙发",
        "price": "面议",
        "condition": "八成新",
        "category": "家具",
    },
    {
        "item_id": "SP008",
        "title": "蓝牙耳机",
        "price": "199元",
        "condition": "全新",
        "category": "数码",
    },
)

POLICY_RULES: tuple[tuple[str, str], ...] = (
    ("7 天无理由退货", "规则：7 天无理由退货。"),
    ("质量问题 15 天内可退换，需检测", "规则：质量问题 15 天内可退换，需检测。"),
    ("退换货计时起点", "规则：计时起点以物流签收时间为准。"),
    ("无签收记录时的口径", "规则：无签收记录时按平台规则兜底。"),
)

PRODUCT_FAQ: tuple[tuple[str, str, str], ...] = (
    ("成色", "{item_id} 的成色怎么样？", "{title}（{item_id}）的成色为{condition}。"),
    ("挂牌价", "{item_id} 挂牌价多少？", "{title}（{item_id}）的挂牌价为{price}。"),
    ("品类", "{item_id} 属于哪个品类？", "{title}（{item_id}）属于{category}品类。"),
)

POLICY_FAQ: tuple[tuple[int, str, str], ...] = (
    (0, "签收后几天内可以无理由退货？", "7 天无理由退货。"),
    (0, "7 天无理由退货是什么意思？", "平台规则：7 天无理由退货。"),
    (0, "买了不想要，几天内能无理由退？", "7 天无理由退货。"),
    (0, "无理由退货有几天？", "7 天无理由退货。"),
    (1, "商品有质量问题，15 天内能退换吗？", "质量问题 15 天内可退换，需检测。"),
    (1, "质量问题怎么退换？", "质量问题 15 天内可退换，需检测。"),
    (1, "多少天内可以因质量问题退换？", "质量问题 15 天内可退换，需检测。"),
    (1, "质量问题退换需要检测吗？", "质量问题 15 天内可退换，需检测。"),
    (2, "退换货的计时从哪天开始？", "计时起点以物流签收时间为准。"),
    (2, "计时起点是签收时间吗？", "计时起点以物流签收时间为准。"),
    (2, "退货期限从什么时候算？", "计时起点以物流签收时间为准。"),
    (2, "为什么按物流签收时间算？", "计时起点以物流签收时间为准。"),
    (3, "没有签收记录怎么办？", "无签收记录时按平台规则兜底。"),
    (3, "查不到签收记录时怎么算？", "无签收记录时按平台规则兜底。"),
    (3, "无签收记录怎么处理？", "无签收记录时按平台规则兜底。"),
    (3, "没有签收记录还能退货吗？", "无签收记录时按平台规则兜底。"),
)


class KBDocument(TypedDict):
    doc_id: str
    title: str
    body: str
    doc_type: str
    source_ref: str
    version: str
    license: str
    split: str


class RQQuery(TypedDict):
    query_id: str
    query: str
    gold_doc_ids: list[str]
    answer_span: str
    split: str


def _make_doc(
    doc_id: str,
    title: str,
    body: str,
    doc_type: str,
    source_ref: str,
) -> KBDocument:
    return {
        "doc_id": doc_id,
        "title": title,
        "body": body,
        "doc_type": doc_type,
        "source_ref": source_ref,
        "version": VERSION,
        "license": LICENSE,
        "split": "",
    }


def generate_documents() -> list[KBDocument]:
    """生成 60 篇 KB：16 篇商品 + 4 篇政策 + 40 篇 FAQ（24 商品 + 16 政策）。"""
    docs: list[KBDocument] = []

    for item in ITEMS:
        item_id = item["item_id"]
        title = item["title"]
        condition = item["condition"]
        category = item["category"]
        price = item["price"]
        price_line = "挂牌价：面议" if price == "面议" else f"挂牌价：{price}"
        price_sentence = (
            f"{title}（{item_id}）的挂牌价写“面议”。"
            if price == "面议"
            else f"{title}（{item_id}）的挂牌价为{price}。"
        )

        body_one = "\n".join(
            (
                f"商品编号：{item_id}",
                f"商品标题：{title}",
                f"成色：{condition}",
                f"品类：{category}",
                price_line,
            )
        )
        docs.append(
            _make_doc(
                f"KB{len(docs) + 1:04d}",
                f"{title}（{item_id}）",
                body_one,
                "product",
                f"商品 {item_id}",
            )
        )

        body_two = "\n".join(
            (
                f"{item_id}《{title}》是拾光集市教学商品表中的一件商品。",
                f"它的成色是{condition}，属于{category}品类，{price_sentence}",
            )
        )
        docs.append(
            _make_doc(
                f"KB{len(docs) + 1:04d}",
                f"{title} 买家速览",
                body_two,
                "product",
                f"商品 {item_id}",
            )
        )

    for title, rule in POLICY_RULES:
        body = f"{rule}\n来源：退换货规则。"
        docs.append(
            _make_doc(
                f"KB{len(docs) + 1:04d}",
                title,
                body,
                "policy",
                "退换货规则",
            )
        )

    for item in ITEMS:
        item_id = item["item_id"]
        title = item["title"]
        condition = item["condition"]
        category = item["category"]
        price = item["price"]
        price_sentence = (
            f"{title}（{item_id}）的挂牌价写“面议”。"
            if price == "面议"
            else f"{title}（{item_id}）的挂牌价为{price}。"
        )
        for label, question_tpl, answer_tpl in PRODUCT_FAQ:
            question = question_tpl.format(item_id=item_id)
            if label == "挂牌价":
                answer = price_sentence
            else:
                answer = answer_tpl.format(
                    item_id=item_id,
                    title=title,
                    condition=condition,
                    category=category,
                    price=price,
                )
            body = f"问：{question}\n答：{answer}"
            docs.append(
                _make_doc(
                    f"KB{len(docs) + 1:04d}",
                    f"FAQ：{item_id} {label}",
                    body,
                    "faq",
                    f"商品 {item_id}",
                )
            )

    for rule_index, question, answer in POLICY_FAQ:
        rule_title = POLICY_RULES[rule_index][0]
        body = f"问：{question}\n答：{answer}"
        docs.append(
            _make_doc(
                f"KB{len(docs) + 1:04d}",
                f"FAQ：{rule_title}",
                body,
                "faq",
                "退换货规则",
            )
        )

    assert len(docs) == 60
    split_ids = [doc["doc_id"] for doc in docs]
    rng = random.Random(SPLIT_SEED)
    rng.shuffle(split_ids)
    split_by_id = {}
    for index, doc_id in enumerate(split_ids):
        if index < 36:
            split_by_id[doc_id] = "train"
        elif index < 48:
            split_by_id[doc_id] = "dev"
        else:
            split_by_id[doc_id] = "test"
    for doc in docs:
        doc["split"] = split_by_id[doc["doc_id"]]
    return docs


def _product_faq_id(item_index: int, template_index: int) -> str:
    """商品 FAQ 从 KB0021 起，每个商品 3 篇。"""
    return f"KB{21 + item_index * 3 + template_index:04d}"


def _policy_doc_id(rule_index: int) -> str:
    return f"KB{17 + rule_index:04d}"


def _policy_faq_id(rule_index: int, variant_index: int) -> str:
    """政策 FAQ 从 KB0045 起，每条规则 4 篇。"""
    return f"KB{45 + rule_index * 4 + variant_index:04d}"


def _product_doc_ids(item_index: int) -> list[str]:
    return [f"KB{1 + item_index * 2:04d}", f"KB{2 + item_index * 2:04d}"]


def generate_queries(docs: list[KBDocument]) -> list[RQQuery]:
    """生成 30 条 RQ：商品 FAQ / 商品文档 / 政策规则 / 政策 FAQ 混合。"""
    docs_by_id = {doc["doc_id"]: doc for doc in docs}
    queries: list[RQQuery] = []

    def add(query: str, gold_doc_ids: list[str], answer_span: str) -> None:
        queries.append(
            {
                "query_id": f"RQ{len(queries) + 1:04d}",
                "query": query,
                "gold_doc_ids": gold_doc_ids,
                "answer_span": answer_span,
                "split": "",
            }
        )

    # 1–8：每个商品一条 FAQ 问法（轮换成色/挂牌价/品类）。
    for item_index, item in enumerate(ITEMS):
        item_id = item["item_id"]
        title = item["title"]
        price = item["price"]
        template_index = item_index % 3
        if template_index == 0:
            add(
                f"{item_id} 的成色怎么样？",
                [_product_faq_id(item_index, 0)],
                f"{title}（{item_id}）的成色为{item['condition']}。",
            )
        elif template_index == 1:
            answer = (
                f"{title}（{item_id}）的挂牌价写“面议”。"
                if price == "面议"
                else f"{title}（{item_id}）的挂牌价为{price}。"
            )
            add(f"{item_id} 挂牌价多少？", [_product_faq_id(item_index, 1)], answer)
        else:
            add(
                f"{item_id} 属于哪个品类？",
                [_product_faq_id(item_index, 2)],
                f"{title}（{item_id}）属于{item['category']}品类。",
            )

    # 9–10：商品文档里的成色/挂牌价组合问法。
    add(
        "SP001 商品的成色和挂牌价是什么？",
        [_product_doc_ids(0)[0]],
        "成色：九成新",
    )
    add(
        "SP003 的成色和挂牌价是什么？",
        [_product_doc_ids(2)[0]],
        "成色：八成新",
    )

    # 11–16：四条政策规则 + 两条细节变体。
    policy_specs = (
        (0, 0, "7 天无理由退货"),
        (1, 0, "质量问题 15 天内可退换，需检测"),
        (2, 0, "计时起点以物流签收时间为准"),
        (3, 0, "无签收记录时按平台规则兜底"),
        (1, 3, "质量问题 15 天内可退换，需检测"),
        (2, 1, "计时起点以物流签收时间为准"),
    )
    for rule_index, variant_index, answer_span in policy_specs:
        question = POLICY_FAQ[rule_index * 4 + variant_index][1]
        add(
            question,
            [_policy_doc_id(rule_index), _policy_faq_id(rule_index, variant_index)],
            answer_span,
        )

    # 17–24：每个商品一条商品文档标题问法。
    for item_index, item in enumerate(ITEMS):
        add(
            f"{item['item_id']} 的商品标题是什么？",
            _product_doc_ids(item_index),
            item["title"],
        )

    # 25–28：政策 FAQ 的其它问法。
    extra_policy = ((0, 2), (1, 2), (2, 3), (3, 3))
    policy_span = {
        0: "7 天无理由退货",
        1: "质量问题 15 天内可退换，需检测",
        2: "计时起点以物流签收时间为准",
        3: "无签收记录时按平台规则兜底",
    }
    for rule_index, variant_index in extra_policy:
        question = POLICY_FAQ[rule_index * 4 + variant_index][1]
        add(
            question,
            [_policy_doc_id(rule_index), _policy_faq_id(rule_index, variant_index)],
            policy_span[rule_index],
        )

    # 29–30：商品 FAQ 补充：面议与成色。
    add(
        "SP007 挂牌价多少？",
        [_product_faq_id(6, 1)],
        "布艺沙发（SP007）的挂牌价写“面议”。",
    )
    add(
        "SP005 的成色怎么样？",
        [_product_faq_id(4, 0)],
        "护眼台灯（SP005）的成色为全新。",
    )

    assert len(queries) == 30
    for query in queries:
        for doc_id in query["gold_doc_ids"]:
            doc = docs_by_id[doc_id]
            assert query["answer_span"] in doc["body"], (query["query_id"], doc_id)

    query_ids = [query["query_id"] for query in queries]
    rng = random.Random(SPLIT_SEED)
    rng.shuffle(query_ids)
    split_by_id = {}
    for index, query_id in enumerate(query_ids):
        split_by_id[query_id] = "dev" if index < 20 else "test"
    for query in queries:
        query["split"] = split_by_id[query["query_id"]]
    return queries


def generate() -> tuple[list[KBDocument], list[RQQuery]]:
    docs = generate_documents()
    queries = generate_queries(docs)
    return docs, queries


def make_summary(docs: list[KBDocument], queries: list[RQQuery]) -> dict[str, object]:
    doc_split = {"train": 0, "dev": 0, "test": 0}
    query_split = {"dev": 0, "test": 0}
    doc_type = {"product": 0, "policy": 0, "faq": 0}
    for doc in docs:
        doc_split[doc["split"]] += 1
        doc_type[doc["doc_type"]] += 1
    for query in queries:
        query_split[query["split"]] += 1
    return {
        "gen_seed": GEN_SEED,
        "split_seed": SPLIT_SEED,
        "docs": len(docs),
        "queries": len(queries),
        "doc_split": doc_split,
        "query_split": query_split,
        "doc_type": doc_type,
        "index_scope": "all 60 KB docs; KB.split is metadata only",
        "eval_split_source": "RQ.split (dev 20 / test 10)",
        "license": LICENSE,
        "source": "synthetic",
    }


def write_dataset() -> dict[str, object]:
    docs, queries = generate()
    summary = make_summary(docs, queries)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    kb_text = "".join(json.dumps(doc, ensure_ascii=False) + "\n" for doc in docs)
    rq_text = "".join(json.dumps(query, ensure_ascii=False) + "\n" for query in queries)
    KB_PATH.write_text(kb_text, encoding="utf-8")
    RQ_PATH.write_text(rq_text, encoding="utf-8")
    SUMMARY_PATH.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return summary


def load_docs(path: Path = KB_PATH) -> list[KBDocument]:
    if not path.exists():
        raise FileNotFoundError("找不到 data/kb.jsonl；先运行 python main.py data")
    docs: list[KBDocument] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            docs.append(json.loads(line))
    return docs


def load_queries(path: Path = RQ_PATH) -> list[RQQuery]:
    if not path.exists():
        raise FileNotFoundError("找不到 data/rq.jsonl；先运行 python main.py data")
    queries: list[RQQuery] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            queries.append(json.loads(line))
    return queries
