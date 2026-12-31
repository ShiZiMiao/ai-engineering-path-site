from collections import defaultdict
from dataclasses import replace

from data import (
    TASK_PREFIX,
    build_dataset,
    check_example,
    filter_items,
    jaccard,
    make_examples_for_product,
    make_products,
    read_jsonl,
    split_items,
)


def test_smoke_design_counts():
    summary = build_dataset(raw_items=40, bad_items=8)
    assert summary["raw_items"] == 40
    assert summary["dropped_items"] == 8
    assert summary["kept_items"] == 32
    assert summary["raw_examples"] == 160
    assert summary["kept_examples"] == 128
    assert sum(summary["split_counts"].values()) == 128
    assert sum(summary["task_counts"].values()) == 128
    assert sum(summary["drop_reasons"].values()) == 8
    assert summary["cross_split_exact"] == 0
    assert summary["final_exact_duplicates"] == 0


def test_full_design_counts():
    summary = build_dataset(raw_items=375, bad_items=75)
    assert summary["raw_items"] == 375
    assert summary["dropped_items"] == 75
    assert summary["kept_items"] == 300
    assert summary["raw_examples"] == 1500
    assert summary["kept_examples"] == 1200
    assert summary["split_counts"] == {"train": 960, "val": 120, "test": 120}
    assert summary["task_counts"] == {
        "title_rewrite": 300,
        "selling_points": 300,
        "desc_compress": 300,
        "tone_rewrite": 300,
    }
    assert sum(summary["drop_reasons"].values()) == 75
    assert summary["kept_examples"] == summary["kept_items"] * 4
    assert sum(summary["split_counts"].values()) == summary["kept_examples"]
    assert sum(summary["task_counts"].values()) == summary["kept_examples"]
    assert sum(summary["drop_reasons"].values()) == summary["raw_items"] - summary["kept_items"]
    assert summary["cross_split_exact"] == 0
    assert summary["final_exact_duplicates"] == 0
    assert summary["drop_reasons"].get("near_dup", 0) > 0


def test_item_level_filter_and_prefixes(tmp_path):
    summary = build_dataset(raw_items=40, bad_items=8, out_dir=tmp_path)
    records = []
    for split in ("train", "val", "test"):
        records.extend(read_jsonl(tmp_path / f"{split}.jsonl"))
    assert len(records) == summary["kept_examples"] == 128
    by_item: dict[str, list[dict]] = defaultdict(list)
    for record in records:
        by_item[record["item_id"]].append(record)
        assert record["response"].startswith(TASK_PREFIX[record["task_type"]])
    assert len(by_item) == summary["kept_items"] == 32
    for rows in by_item.values():
        assert len(rows) == 4
        assert len({row["split"] for row in rows}) == 1
        assert len({row["task_type"] for row in rows}) == 4
    assert any(template.endswith("04") for template in summary["template_counts"])
    assert any(template.endswith("05") for template in summary["template_counts"])
    for record in records:
        if record["task_type"] == "title_rewrite":
            condition = next(
                term for term in ("全新", "九成新", "八成新", "七成新") if term in record["input"]
            )
            assert condition in record["response"]


def test_short_response_is_rejected():
    product = make_products(1)[0]
    examples = make_examples_for_product(product, "train", 0)
    target = examples[0]
    broken = target.__class__(
        example_id="",
        task_type=target.task_type,
        template_id=target.template_id,
        item_id=target.item_id,
        instruction=target.instruction,
        input=target.input,
        response=TASK_PREFIX[target.task_type],
    )
    assert check_example(broken) == "short"


def test_general_duplicate_filter_catches_natural_duplicate():
    products = make_products(2)
    first = make_examples_for_product(products[0], "train", 0)
    second = make_examples_for_product(products[1], "train", 0)
    copied = [
        replace(
            example,
            item_id=products[1].item_id,
            instruction=first[index].instruction,
            input=first[index].input,
            response=first[index].response,
        )
        for index, example in enumerate(second)
    ]
    kept, dropped, reasons = filter_items(
        products,
        {products[0].item_id: first, products[1].item_id: copied},
    )
    assert len(kept) == 1
    assert len(dropped) == 1
    assert reasons["exact_dup"] == 1


def test_near_duplicate_filter_catches_punctuation_variant():
    products = make_products(2)
    products[1] = replace(products[1], defect="near_dup")
    first = make_examples_for_product(products[0], "train", 0)
    second = make_examples_for_product(products[1], "train", 0)
    copied = [
        replace(
            example,
            item_id=products[1].item_id,
            instruction=first[index].instruction,
            input=first[index].input,
            response=first[index].response + "。",
        )
        for index, example in enumerate(second)
    ]
    kept, dropped, reasons = filter_items(
        products,
        {products[0].item_id: first, products[1].item_id: copied},
    )
    assert len(kept) == 1
    assert len(dropped) == 1
    assert reasons["near_dup"] == 1


def test_schema_rejects_missing_input():
    product = make_products(1)[0]
    example = make_examples_for_product(product, "train", 0)[0]
    broken = replace(example, input="")
    assert check_example(broken) == "schema"


def test_jaccard_and_split_items():
    assert jaccard("九成新机械键盘，青轴", "九成新机械键盘，青轴") == 1.0
    assert jaccard("九成新机械键盘，青轴", "全新图书，包邮") < 0.5
    assert split_items("卖点：\n- 青轴\n- 箱说全\n- 适合宿舍使用") == [
        "青轴",
        "箱说全",
        "适合宿舍使用",
    ]
