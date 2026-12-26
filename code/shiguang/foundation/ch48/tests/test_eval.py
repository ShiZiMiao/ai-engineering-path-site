from evaluate import (
    check_coverage,
    check_fact,
    check_format,
    check_length,
    evaluate_records,
)
from sft_format import parse_response


def test_parse_response_strips_prompt_and_next_marker():
    text = "### 指令\n写标题\n### 回答\n标题：九成新机械键盘，青轴\n### 指令\n下一题"
    assert parse_response(text) == "标题：九成新机械键盘，青轴"


def test_format_checks():
    assert check_format("title_rewrite", "标题：九成新机械键盘，青轴")
    assert check_format("selling_points", "卖点：\n- 青轴\n- 箱说全\n- 适合宿舍使用")
    assert not check_format("desc_compress", "标题：九成新机械键盘")
    assert not check_format("tone_rewrite", "改写：")


def test_fact_and_length_checks():
    input_text = (
        "品类：数码；成色：九成新；卖点：青轴、箱说全；细节：适合宿舍使用；原标题：机械键盘"
    )
    assert check_fact("title_rewrite", "标题：九成新机械键盘，青轴", input_text)
    assert not check_fact("title_rewrite", "标题：全新机械键盘，支持蓝牙", input_text)
    assert not check_fact("title_rewrite", "标题：九成新机械键盘，电话13800001234", input_text)
    assert check_fact(
        "desc_compress",
        "描述：60 字以内，九成新机械键盘，青轴",
        input_text,
        "压到 60 字以内",
    )
    assert not check_fact(
        "desc_compress",
        "描述：九成新机械键盘，手感好",
        input_text,
    )
    assert not check_fact("title_rewrite", "标题：书桌，青轴", input_text)
    assert not check_fact(
        "tone_rewrite",
        "改写：这个机械键盘很新，用着挺好，黑色款，适合宿舍。",
        "原句：这个机械键盘是九成新，用着不错，黑色款，适合宿舍。",
    )
    assert check_length("title_rewrite", "标题：九成新机械键盘，青轴")
    assert not check_length("title_rewrite", "标题：" + "很长" * 12)
    assert not check_length("selling_points", "卖点：\n- 青轴\n- 箱说全")


def test_coverage_checks():
    assert check_coverage("title_rewrite", "标题：九成新机械键盘，青轴")
    assert check_coverage("desc_compress", "描述：九成新机械键盘，青轴，适合宿舍使用。")
    assert check_coverage("selling_points", "卖点：\n- 青轴\n- 箱说全\n- 适合宿舍使用")
    assert not check_coverage("selling_points", "卖点：\n- 手感好\n- 适合办公\n- 低价出")


def test_template_groups_split_seen_unseen():
    base = {
        "task_type": "title_rewrite",
        "split": "test",
        "instruction": "写标题",
        "input": "品类：数码；成色：九成新；卖点：青轴、箱说全；细节：黑色款，适合宿舍；原标题：机械键盘",
        "response": "标题：九成新机械键盘，青轴",
    }
    records = [
        {**base, "example_id": "X0001", "template_id": "TR01"},
        {**base, "example_id": "X0002", "template_id": "TR04"},
    ]
    generated = [
        ("prompt", "标题：九成新机械键盘，青轴"),
        ("prompt", "标题：九成新机械键盘，青轴"),
    ]
    result, samples = evaluate_records(records, generated, {"TR01"})
    assert result["template_groups"]["seen"]["n"] == 1
    assert result["template_groups"]["unseen"]["n"] == 1
    assert result["template_groups"]["seen"]["all"] == 1.0
    assert result["template_groups"]["unseen"]["all"] == 1.0
    assert samples[1]["template_group"] == "unseen"


def test_evaluate_records_aggregates_per_task():
    records = [
        {
            "example_id": "X0001",
            "task_type": "title_rewrite",
            "template_id": "TR01",
            "split": "test",
            "instruction": "写标题",
            "input": "品类：数码；成色：九成新；卖点：青轴、箱说全；细节：适合宿舍使用；原标题：机械键盘",
            "response": "标题：九成新机械键盘，青轴",
        },
        {
            "example_id": "X0002",
            "task_type": "desc_compress",
            "template_id": "DC01",
            "split": "test",
            "instruction": "压缩描述",
            "input": "描述：机械键盘，九成新，青轴、箱说全，适合宿舍使用。",
            "response": "描述：九成新机械键盘，青轴，适合宿舍使用。",
        },
    ]
    generated = [
        ("prompt", "标题：九成新机械键盘，青轴"),
        ("prompt", "标题：九成新机械键盘"),
    ]
    result, samples = evaluate_records(records, generated)
    assert result["n"] == 2
    assert result["per_task"]["title_rewrite"]["n"] == 1
    assert result["per_task"]["title_rewrite"]["all"] == 1.0
    assert result["per_task"]["desc_compress"]["format"] == 0.0
    assert len(samples) == 2
