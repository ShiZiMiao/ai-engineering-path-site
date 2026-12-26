"""基础·下第 12 章：合成 SFT 教学指令数据。

设计口径见 `docs/case-shiguang.md` §6.16：
- 新商品池 G0001–G0375，item 级过滤（设计上约 300 items，以 summary.json 为准）；
- 4 类任务，每 item 每类 1 条主样本；
- 原始/过滤后的示例数按设计值生成，按 item_id 80/10/10 切分；
- `gen_seed=2051`、`split_seed=2052`、`train_seed=2053`；
- 合成数据、`license=教学示例`，不含真实用户信息。

本模块只依赖标准库；不下载模型、不联网。
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Iterable, Sequence

CATEGORIES = ("数码", "图书", "生活用品", "家具")
CONDITIONS = ("全新", "九成新", "八成新")
TASK_ORDER = ("title_rewrite", "selling_points", "desc_compress", "tone_rewrite")
TASK_PREFIX = {
    "title_rewrite": "标题：",
    "selling_points": "卖点：",
    "desc_compress": "描述：",
    "tone_rewrite": "改写：",
}
TEMPLATE_PREFIX = {
    "title_rewrite": "TR",
    "selling_points": "SP",
    "desc_compress": "DC",
    "tone_rewrite": "TN",
}
SPLIT_ORDER = {"train": 0, "val": 1, "test": 2}
FIELDS = (
    "example_id",
    "task_type",
    "template_id",
    "item_id",
    "instruction",
    "input",
    "response",
    "source",
    "license",
    "split",
)
LICENSE = "教学示例"
SOURCE = "synthetic"

NOUNS = {
    "数码": ("机械键盘", "蓝牙耳机", "移动电源", "显示器", "鼠标", "平板支架"),
    "图书": ("高等数学", "考研英语", "现代汉语词典", "推理小说", "专业教材", "四六级真题"),
    "生活用品": ("台灯", "保温杯", "收纳箱", "电饭煲", "吹风机", "衣架"),
    "家具": ("书桌", "椅子", "衣柜", "置物架", "床头柜", "折叠桌"),
}
# 卖点按具体商品给，避免“衣架省电”“无笔记 + 少量笔记”这类自相矛盾。
NOUN_POINTS = {
    "数码": {
        "机械键盘": ("青轴", "箱说全", "手感好", "无划痕", "成色好"),
        "蓝牙耳机": ("续航长", "箱说全", "轻便", "无划痕", "成色好"),
        "移动电源": ("续航长", "配件齐", "轻便", "无划痕", "成色好"),
        "显示器": ("显示正常", "配件齐", "无划痕", "成色好", "尺寸合适"),
        "鼠标": ("手感好", "轻便", "无划痕", "成色好"),
        "平板支架": ("轻便", "结构稳", "无划痕", "成色好"),
    },
    "图书": {
        "高等数学": ("无笔记", "封面完好", "无缺页", "正版", "字迹清晰"),
        "考研英语": ("无笔记", "封面完好", "无缺页", "正版", "字迹清晰"),
        "现代汉语词典": ("无笔记", "封面完好", "无缺页", "正版", "字迹清晰"),
        "推理小说": ("无笔记", "封面完好", "无缺页", "正版", "字迹清晰"),
        "专业教材": ("少量笔记", "封面完好", "无缺页", "正版", "字迹清晰"),
        "四六级真题": ("少量笔记", "封面完好", "无缺页", "正版", "字迹清晰"),
    },
    "生活用品": {
        "台灯": ("功能正常", "无破损", "省电", "成色好"),
        "保温杯": ("保温好", "无破损", "易清洗", "容量大", "成色好"),
        "收纳箱": ("容量大", "无破损", "易清洗", "成色好"),
        "电饭煲": ("功能正常", "省电", "易清洗", "成色好"),
        "吹风机": ("功能正常", "省电", "轻便", "成色好"),
        "衣架": ("无破损", "结实", "易搬动", "成色好"),
    },
    "家具": {
        "书桌": ("实木", "无磕碰", "尺寸合适", "成色好"),
        "椅子": ("实木", "结构稳", "无磕碰", "成色好"),
        "衣柜": ("实木", "尺寸合适", "无磕碰", "成色好"),
        "置物架": ("结构稳", "尺寸合适", "易搬动", "成色好"),
        "床头柜": ("实木", "无磕碰", "尺寸合适", "成色好"),
        "折叠桌": ("可折叠", "结构稳", "易搬动", "成色好"),
    },
}
SELLING_POINTS = {
    category: tuple(
        dict.fromkeys(point for points in NOUN_POINTS[category].values() for point in points)
    )
    for category in CATEGORIES
}
COLORS = (
    "黑色",
    "白色",
    "灰色",
    "蓝色",
    "粉色",
    "银色",
    "木色",
    "米色",
    "绿色",
    "棕色",
    "红色",
    "紫色",
    "金色",
    "橙色",
    "青色",
    "深灰",
    "浅灰",
    "藏蓝",
    "卡其",
    "原木色",
)
USES = (
    "适合宿舍",
    "适合办公",
    "搬家出",
    "自用",
    "送人",
    "适合考研",
    "小户型可用",
    "刚保养过",
    "同城自提",
    "适合新手",
    "适合学生",
    "家里闲置",
    "换新出",
    "可小刀",
    "周末可看",
    "放在书房",
    "适合租房",
    "配件在",
    "功能正常",
    "可当面验",
)
SHORT_USES = (
    "宿舍",
    "办公",
    "搬家",
    "自用",
    "送人",
    "考研",
    "小户型",
    "保养",
    "自提",
    "新手",
    "学生",
    "闲置",
    "换新",
    "小刀",
    "周末",
    "书房",
    "租房",
    "配件",
    "正常",
    "面交",
)
DETAILS = tuple(f"{color}款，{use}" for color in COLORS for use in USES)
TITLE_DETAILS = tuple(f"{color}{short}" for color in COLORS for short in SHORT_USES)

INSTRUCTIONS = {
    "title_rewrite": (
        "把原标题改写成 20 字以内，保留品类、成色和一个卖点。",
        "为这条商品写一个 20 字以内的标题，必须包含成色。",
        "把标题改短，保留成色和至少一个卖点。",
        "根据商品信息重写标题，20 字以内，不要编造。",
        "写一个适合二手平台的标题，20 字以内，保留关键信息。",
    ),
    "selling_points": (
        "从描述中提取 3 个卖点，逐行输出，不要编造。",
        "列出这件商品的 3 个卖点，每行一个。",
        "把描述里的卖点整理成 3 条，按行输出。",
        "提取 3 个可核对的卖点，不要添加描述里没有的信息。",
        "用 3 行列出卖点，每行以 - 开头。",
    ),
    "desc_compress": (
        "把描述压缩到 60 字以内，保留成色和至少一个卖点。",
        "写一段 60 字以内的描述，保留成色和关键卖点。",
        "压缩描述，60 字以内，不要编造。",
        "把描述改短到 60 字以内，保留成色。",
        "写一条简洁描述，60 字以内，保留成色和一个卖点。",
    ),
    "tone_rewrite": (
        "把这句话改得更口语，保留原意。",
        "把这句话改得更正式，保留原意。",
        "用更口语的说法改写，不要改变事实。",
        "用更正式的说法改写，不要改变事实。",
        "改写这句话，让它更口语，事实不变。",
    ),
}
TONE_TARGETS = ("口语", "正式", "口语", "正式", "口语")

INVENTED_TERM = "支持太阳能充电"
PII_RE = re.compile(r"1[3-9]\d{9}|某小区|身份证")
NUMBER_RE = re.compile(r"\d+")
BAD_TERMS = (
    "蓝牙",
    "全新",
    "九成新",
    "八成新",
    "七成新",
    "数码",
    "图书",
    "生活用品",
    "家具",
    "元",
    "折",
    "太阳能",
)
DEFECT_CYCLE = ("short", "invented", "mismatch", "pii", "exact_dup", "near_dup")


@dataclass(frozen=True)
class Product:
    item_id: str
    category: str
    condition: str
    noun: str
    selling_points: tuple[str, ...]
    title: str
    description: str
    detail: str
    title_detail: str
    defect: str | None = None


@dataclass(frozen=True)
class Example:
    example_id: str
    task_type: str
    template_id: str
    item_id: str
    instruction: str
    input: str
    response: str
    source: str = SOURCE
    license: str = LICENSE
    split: str = ""


def read_jsonl(path: str | Path) -> list[dict]:
    records: list[dict] = []
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def write_jsonl(records: Iterable[dict], path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def make_products(n_items: int, seed: int = 2051) -> list[Product]:
    """生成商品池；detail/title_detail 按唯一索引分配，降低自然重复。"""
    rng = random.Random(seed)
    detail_indices = list(range(len(DETAILS)))
    rng.shuffle(detail_indices)
    products: list[Product] = []
    for index in range(n_items):
        category = rng.choice(CATEGORIES)
        noun = rng.choice(NOUNS[category])
        condition = rng.choice(CONDITIONS)
        points = tuple(rng.sample(NOUN_POINTS[category][noun], k=rng.choice((3, 4))))
        detail_index = detail_indices[index % len(detail_indices)]
        detail = DETAILS[detail_index]
        title_detail = TITLE_DETAILS[detail_index]
        title = f"{condition}{noun}"
        description = f"{noun}，{condition}，{'、'.join(points)}，{detail}。"
        products.append(
            Product(
                item_id=f"G{index + 1:04d}",
                category=category,
                condition=condition,
                noun=noun,
                selling_points=points,
                title=title,
                description=description,
                detail=detail,
                title_detail=title_detail,
            )
        )
    return products


def inject_defects(products: Sequence[Product], n_bad: int, seed: int = 2051) -> list[Product]:
    """按周期注入缺陷；G0001 始终保持干净，作为重复过滤的参照。"""
    if n_bad > len(products) - 1:
        raise ValueError("n_bad 不能大于商品数减一")
    rng = random.Random(seed + 1)
    indices = rng.sample(range(1, len(products)), n_bad)
    out = list(products)
    for offset, index in enumerate(indices):
        out[index] = replace(out[index], defect=DEFECT_CYCLE[offset % len(DEFECT_CYCLE)])
    return out


def _tone_subject(product: Product) -> str:
    if product.category == "图书":
        return f"这本{product.noun}"
    return f"这个{product.noun}"


def _tone_sentence(product: Product) -> str:
    subject = _tone_subject(product)
    if product.category == "图书":
        return f"{subject}是{product.condition}，内容不错，{product.detail}"
    return f"{subject}是{product.condition}，用着不错，{product.detail}"


def _title_response(product: Product) -> str:
    base = f"{product.condition}{product.noun}，{product.selling_points[0]}"
    color = product.detail.split("款")[0]
    if len(base) + 1 + len(product.detail) <= 20:
        return f"标题：{base}，{product.detail}"
    if len(base) + 1 + len(product.title_detail) <= 20:
        return f"标题：{base}，{product.title_detail}"
    if len(base) + 1 + len(color) <= 20:
        return f"标题：{base}，{color}"
    return f"标题：{base}"


def _selling_points_response(product: Product) -> str:
    points = list(product.selling_points[:2]) + [product.detail]
    return "卖点：\n" + "\n".join(f"- {point}" for point in points)


def _desc_response(product: Product) -> str:
    return (
        f"描述：{product.condition}{product.noun}，{product.selling_points[0]}，{product.detail}。"
    )


def _tone_response(product: Product, target: str) -> str:
    subject = _tone_subject(product)
    if target == "口语":
        if product.category == "图书":
            body = f"{subject}是{product.condition}，内容挺好，{product.detail}。"
        else:
            body = f"{subject}是{product.condition}，用着挺好，{product.detail}。"
    else:
        if product.category == "图书":
            body = f"{subject}为{product.condition}，内容良好，{product.detail}。"
        else:
            body = f"{subject}为{product.condition}，使用正常，{product.detail}。"
    return f"改写：{body}"


def _template_index(split: str, split_pos: int) -> int:
    """train/val 只用前 3 个模板；test 一半见过、一半只进 test。"""
    if split == "test":
        if split_pos % 2 == 0:
            return split_pos % 3
        return 3 + ((split_pos // 2) % 2)
    return split_pos % 3


def make_examples_for_product(
    product: Product,
    split: str,
    split_pos: int,
    seed: int = 2051,
) -> list[Example]:
    _ = seed  # 保留参数，模板扩展时可用
    examples: list[Example] = []
    for task_type in TASK_ORDER:
        template_index = _template_index(split, split_pos)
        instruction = INSTRUCTIONS[task_type][template_index]
        template_id = f"{TEMPLATE_PREFIX[task_type]}{template_index + 1:02d}"
        if task_type == "title_rewrite":
            input_text = (
                f"品类：{product.category}；成色：{product.condition}；"
                f"卖点：{'、'.join(product.selling_points)}；细节：{product.detail}；"
                f"原标题：{product.title}"
            )
            response = _title_response(product)
        elif task_type == "selling_points":
            input_text = f"描述：{product.description}"
            response = _selling_points_response(product)
        elif task_type == "desc_compress":
            input_text = f"描述：{product.description}"
            response = _desc_response(product)
        else:
            input_text = f"原句：{_tone_sentence(product)}。"
            response = _tone_response(product, TONE_TARGETS[template_index])
        examples.append(
            Example(
                example_id="",
                task_type=task_type,
                template_id=template_id,
                item_id=product.item_id,
                instruction=instruction,
                input=input_text,
                response=response,
                split=split,
            )
        )
    return examples


def _apply_defect(
    examples: list[Example],
    defect: str | None,
    source_examples: Sequence[Example] | None,
) -> list[Example]:
    if defect is None:
        return examples
    out = list(examples)
    if defect == "short":
        first = out[0]
        out[0] = replace(first, response=TASK_PREFIX[first.task_type])
    elif defect == "invented":
        first = out[0]
        out[0] = replace(first, response=first.response + INVENTED_TERM)
    elif defect == "mismatch":
        first = out[0]
        wrong = "描述：" if first.task_type != "desc_compress" else "标题："
        body = first.response.split("：", 1)[-1]
        out[0] = replace(first, response=wrong + body)
    elif defect == "pii":
        first = out[0]
        out[0] = replace(first, response=first.response + "电话13800001234")
    elif defect in ("exact_dup", "near_dup") and source_examples:
        copied: list[Example] = []
        for source in source_examples:
            response = source.response
            if defect == "near_dup":
                response = response + "。"
            copied.append(
                replace(
                    source,
                    example_id="",
                    item_id=out[0].item_id,
                    response=response,
                    split=out[0].split,
                )
            )
        out = copied
    return out


def split_items(text: str) -> list[str]:
    first_line = text.split(chr(10), 1)[0]
    body = text.split("：", 1)[1] if "：" in first_line else text
    cleaned = re.sub(r"[-；;/]", "、", body.replace(chr(10), "、"))
    items = [part.strip(" 。：") for part in cleaned.split("、")]
    return [item for item in items if item]


def _has_invented_fact(example: Example) -> bool:
    for term in BAD_TERMS:
        if term in example.response and term not in example.input:
            return True
    for number in NUMBER_RE.findall(example.response):
        if number not in example.input:
            return True
    return False


def _check_schema(example: Example) -> str | None:
    if not example.instruction.strip() or not example.input.strip():
        return "schema"
    markers = {
        "title_rewrite": ("品类：", "成色：", "卖点：", "原标题："),
        "selling_points": ("描述：",),
        "desc_compress": ("描述：",),
        "tone_rewrite": ("原句：",),
    }
    if any(marker not in example.input for marker in markers[example.task_type]):
        return "schema"
    return None


def _input_condition(input_text: str) -> str | None:
    for condition in ("全新", "九成新", "八成新", "七成新"):
        if condition in input_text:
            return condition
    return None


def _check_condition(example: Example) -> str | None:
    if example.task_type in ("title_rewrite", "desc_compress", "tone_rewrite"):
        condition = _input_condition(example.input)
        if condition is not None and condition not in example.response:
            return "condition"
    return None


def _check_length(example: Example) -> str | None:
    body = example.response.split("：", 1)[-1].strip()
    if example.task_type == "title_rewrite" and len(body) > 20:
        return "length"
    if example.task_type == "desc_compress" and len(body) > 60:
        return "length"
    if example.task_type == "tone_rewrite" and len(body) > 60:
        return "length"
    if example.task_type == "selling_points":
        items = split_items(body)
        if len(items) < 3:
            return "short"
    return None


def check_example(example: Example) -> str | None:
    """返回第一个不合格原因；None 表示通过。"""
    schema_reason = _check_schema(example)
    if schema_reason is not None:
        return schema_reason
    prefix = TASK_PREFIX[example.task_type]
    if not example.response.startswith(prefix):
        return "format"
    body = example.response.split("：", 1)[-1].strip()
    if len(body) < 4:
        return "short"
    if PII_RE.search(example.response):
        return "pii"
    if _has_invented_fact(example):
        return "invented"
    condition_reason = _check_condition(example)
    if condition_reason is not None:
        return condition_reason
    return _check_length(example)


def _char_shingles(text: str, n: int = 3) -> set[str]:
    text = re.sub(r"\s+", "", text)
    if len(text) < n:
        return {text}
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def jaccard(left: str, right: str) -> float:
    a = _char_shingles(left)
    b = _char_shingles(right)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _duplicate_reason(
    examples: Sequence[Example],
    seen_exact: set[tuple[str, str]],
    prior_by_task: dict[str, list[str]],
) -> str | None:
    for example in examples:
        key = (example.task_type, example.response)
        if key in seen_exact:
            return "exact_dup"
        for previous in prior_by_task[example.task_type]:
            if jaccard(example.response, previous) >= 0.9:
                return "near_dup"
    return None


def _remember(
    examples: Sequence[Example],
    seen_exact: set[tuple[str, str]],
    prior_by_task: dict[str, list[str]],
) -> None:
    for example in examples:
        seen_exact.add((example.task_type, example.response))
        prior_by_task[example.task_type].append(example.response)


def filter_items(
    products: Sequence[Product],
    base_examples: dict[str, list[Example]],
) -> tuple[list[Product], list[tuple[Product, str]], Counter]:
    """item 级过滤：一个 item 的 4 条任务同进同出；重复对全部 item 检查。"""
    kept: list[Product] = []
    dropped: list[tuple[Product, str]] = []
    reasons: Counter = Counter()
    seen_exact: set[tuple[str, str]] = set()
    prior_by_task: dict[str, list[str]] = {task: [] for task in TASK_ORDER}
    for product in products:
        examples = base_examples[product.item_id]
        reason: str | None = None
        if product.defect in ("exact_dup", "near_dup"):
            # 注入重复先查重，避免“超长”把 near_dup 记成 length。
            reason = _duplicate_reason(examples, seen_exact, prior_by_task)
        if reason is None:
            reason = next(
                (result for result in (check_example(example) for example in examples) if result),
                None,
            )
        if reason is None:
            reason = _duplicate_reason(examples, seen_exact, prior_by_task)
        if reason is not None:
            dropped.append((product, reason))
            reasons[reason] += 1
        else:
            kept.append(product)
            _remember(examples, seen_exact, prior_by_task)
    return kept, dropped, reasons


def assign_splits(
    products: Sequence[Product], split_seed: int = 2052
) -> dict[str, tuple[str, int]]:
    rng = random.Random(split_seed)
    ids = [product.item_id for product in products]
    rng.shuffle(ids)
    total = len(ids)
    n_train = int(total * 0.8)
    n_val = int(total * 0.1)
    mapping: dict[str, tuple[str, int]] = {}
    for index, item_id in enumerate(ids):
        if index < n_train:
            mapping[item_id] = ("train", index)
        elif index < n_train + n_val:
            mapping[item_id] = ("val", index - n_train)
        else:
            mapping[item_id] = ("test", index - n_train - n_val)
    return mapping


def _ordered_examples(examples: Sequence[Example]) -> list[Example]:
    return sorted(
        examples,
        key=lambda item: (
            SPLIT_ORDER[item.split],
            item.item_id,
            TASK_ORDER.index(item.task_type),
        ),
    )


def build_dataset(
    raw_items: int = 375,
    bad_items: int = 75,
    seed: int = 2051,
    split_seed: int = 2052,
    out_dir: str | Path | None = None,
) -> dict:
    """生成并过滤数据；返回 summary（同时可写入 out_dir）。"""
    products = inject_defects(make_products(raw_items, seed), bad_items, seed)
    clean_product = products[0]  # inject_defects 保证 G0001 干净
    clean_source = make_examples_for_product(clean_product, "train", 0, seed)
    base_examples: dict[str, list[Example]] = {}
    for index, product in enumerate(products):
        examples = make_examples_for_product(product, "train", index, seed)
        base_examples[product.item_id] = _apply_defect(examples, product.defect, clean_source)

    kept, dropped, reasons = filter_items(products, base_examples)
    split_map = assign_splits(kept, split_seed)
    examples: list[Example] = []
    for product in kept:
        split, position = split_map[product.item_id]
        examples.extend(make_examples_for_product(product, split, position, seed))
    examples = _ordered_examples(examples)
    examples = [
        replace(example, example_id=f"X{index:04d}")
        for index, example in enumerate(examples, start=1)
    ]

    split_counts = Counter(example.split for example in examples)
    task_counts = Counter(example.task_type for example in examples)
    defect_counts = Counter(product.defect for product in products if product.defect)
    template_counts = Counter(example.template_id for example in examples)
    train_keys = {
        (example.task_type, example.response) for example in examples if example.split == "train"
    }
    test_keys = {
        (example.task_type, example.response) for example in examples if example.split == "test"
    }
    all_keys = [(example.task_type, example.response) for example in examples]
    summary = {
        "raw_items": raw_items,
        "bad_items_designed": bad_items,
        "dropped_items": len(dropped),
        "kept_items": len(kept),
        "raw_examples": raw_items * len(TASK_ORDER),
        "kept_examples": len(examples),
        "split_counts": dict(split_counts),
        "task_counts": dict(task_counts),
        "defect_counts": dict(defect_counts),
        "drop_reasons": dict(reasons),
        "template_counts": dict(sorted(template_counts.items())),
        "cross_split_exact": len(train_keys & test_keys),
        "final_exact_duplicates": len(all_keys) - len(set(all_keys)),
        "seeds": {"gen_seed": seed, "split_seed": split_seed, "train_seed": 2053},
        "fields": list(FIELDS),
        "source": SOURCE,
        "license": LICENSE,
        "task_order": list(TASK_ORDER),
        "note": "设计值；以本文件复跑结果为准；不是平台真实商品/用户数据。",
    }

    if out_dir is not None:
        path = Path(out_dir)
        path.mkdir(parents=True, exist_ok=True)
        for split in ("train", "val", "test"):
            rows = [example.__dict__ for example in examples if example.split == split]
            write_jsonl(rows, path / f"{split}.jsonl")
        (path / "summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    _ = dropped  # 保留给调试/报告
    return summary
