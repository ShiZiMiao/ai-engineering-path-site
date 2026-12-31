"""生成三份构造档案（p2/p3/diffusion），缺陷是人为植入的。

这三份档案是第 22 章的审计副本，不是第 11/20/21 章的数据复用；
数字只用于演示证据链、数据质量、成本与结论强度，不回写原章节。
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from common import ARCHIVE_DIR, PROJECTS, write_csv, write_json

P2_TEXTS = 60
GENERATOR_SEED = 2201


def _p2_texts() -> list[str]:
    """60 条文本：8 条完全重复（含 2 对跨 split），2 对近重复。

    正文用编号和不同主语/问题拉开距离；只有 13/14、15/16 是近重复。
    """
    subjects = (
        "机械键盘",
        "蓝牙耳机",
        "不粘锅",
        "护眼台灯",
        "实木书架",
        "双肩包",
        "保温杯",
        "无线鼠标",
        "显示器",
        "折叠桌",
    )
    issues = (
        "按键正常 无拆修",
        "电池健康 配件齐",
        "锅底有轻微划痕",
        "灯罩无破损",
        "层板齐全 无松动",
        "拉链顺滑 无破损",
    )
    conditions = ("九成新", "八成新", "全新")
    texts: list[str] = []
    for i in range(1, 61):
        if i <= 6:
            text = (
                f"{subjects[(i - 1) % 10]} {conditions[(i - 1) % 3]} "
                f"{issues[((i - 1) // 10) % 6]} 编号{i:02d}"
            )
        elif i <= 12:
            text = texts[i - 7]
        elif i == 13:
            text = "复古黄铜台灯 九成新 灯罩有一道细痕 编号13"
        elif i == 14:
            text = "复古黄铜台灯 九成新 灯罩有一道细痕 编号13。"
        elif i == 15:
            text = "折叠露营桌 八成新 桌面有浅色水渍 编号15"
        elif i == 16:
            text = "折叠露营桌 八成新 桌面有浅色水渍 编号15。"
        elif i <= 54:
            text = (
                f"{subjects[(i - 1) % 10]} {conditions[(i - 1) % 3]} "
                f"{issues[((i - 1) // 10) % 6]} 编号{i:02d}"
            )
        elif i == 55:
            text = texts[0]
        elif i == 56:
            text = texts[1]
        else:
            text = (
                f"{subjects[(i - 1) % 10]} {conditions[(i - 1) % 3]} "
                f"{issues[((i - 1) // 10) % 6]} 编号{i:02d}"
            )
        texts.append(text)
    return texts


def _write_p2(project_dir: Path) -> None:
    project_dir.mkdir(parents=True, exist_ok=True)
    texts = _p2_texts()
    missing_license = {20, 21, 22, 30, 40}
    rows = []
    for index, text in enumerate(texts, start=1):
        split = "train" if index <= 48 else ("val" if index <= 54 else "test")
        rows.append(
            {
                "doc_id": f"D{index:03d}",
                "text": text,
                "split": split,
                "license": "" if index in missing_license else "教学示例",
                "source": "synthetic",
            }
        )
    write_csv(
        project_dir / "corpus.csv",
        rows,
        ["doc_id", "text", "split", "license", "source"],
    )

    write_csv(
        project_dir / "metrics.csv",
        [
            {"epoch": 10, "train_loss": 3.90, "val_loss": 3.95},
            {"epoch": 20, "train_loss": 3.55, "val_loss": 3.60},
            {"epoch": 30, "train_loss": 3.20, "val_loss": 3.25},
        ],
        ["epoch", "train_loss", "val_loss"],
    )
    write_csv(
        project_dir / "bench_log.csv",
        [
            {
                "run_id": "p2-2201-a",
                "stage": "inference",
                "value": 0.85,
                "unit": "second_per_1000_tokens",
            },
            {
                "run_id": "p2-2201-a",
                "stage": "inference",
                "value": 0.041,
                "unit": "second_per_batch",
            },
        ],
        ["run_id", "stage", "value", "unit"],
    )

    (project_dir / "DATA_CARD.md").write_text(
        "# 数据卡：p2 文本语料（构造）\n\n"
        "## 来源\n`synthetic`；由 `archive.py` 运行时生成。\n\n"
        "## 许可\n教学示例。\n\n"
        "## 规模\n60 条文档。\n\n"
        "## 切分\n48/6/6；按文档切分。\n\n"
        "## seed\n2201。\n",
        encoding="utf-8",
    )
    (project_dir / "MODEL_CARD.md").write_text(
        "# 模型卡：p2 小 GPT（构造）\n\n"
        "## 用途\n商品描述续写教学。\n\n"
        "## 限制\n10M 参数；单 seed；只在本语料上训练。\n\n"
        "## 评测\nval loss；无 test。\n\n"
        "## 许可\n教学示例。\n",
        encoding="utf-8",
    )
    (project_dir / "RUNS.md").write_text(
        "# 运行记录\n\n"
        "- run_id: p2-2201-a\n"
        "- command: python main.py train --config config.json --steps 600\n"
        "- seed: 未记录\n",
        encoding="utf-8",
    )
    write_json(
        project_dir / "run.json",
        {
            "run_id": "p2-2201-a",
            "command": "python main.py train --config config.json --steps 600",
            "seed": None,
            "config": "config.json",
            "environment": "python 3.12; cpu",
        },
    )
    write_json(
        project_dir / "config.json",
        {"steps": 600, "batch_size": 16, "context": 128, "lr": 0.0003},
    )
    write_json(
        project_dir / "claims.json",
        {
            "claims": [
                {
                    "claim_id": "P2-C1",
                    "text": "模型学到了商品描述分布。",
                    "claim_type": "generalization",
                    "claimed_level": "实测",
                    "metric_file": "metrics.csv",
                    "metric_key": "val_loss",
                    "split": "val",
                    "n": 6,
                    "seeds": [],
                    "baseline": None,
                    "same_protocol": False,
                    "slices": [],
                    "scope": "本语料",
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.csv",
                    ],
                },
                {
                    "claim_id": "P2-C2",
                    "text": "生成质量已达到可用水平。",
                    "claim_type": "quality",
                    "claimed_level": "实测",
                    "metric_file": "metrics.csv",
                    "metric_key": "val_loss",
                    "split": "val",
                    "n": 6,
                    "seeds": [],
                    "baseline": None,
                    "same_protocol": False,
                    "slices": [],
                    "scope": "本语料",
                    "human_eval": False,
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.csv",
                        "samples.jsonl",
                    ],
                },
                {
                    "claim_id": "P2-C3",
                    "text": "在本语料、本配置下，val loss 从 3.95 降到 3.25。",
                    "claim_type": "reading",
                    "claimed_level": "实测",
                    "metric_file": "metrics.csv",
                    "metric_key": "val_loss",
                    "expected_value": 3.25,
                    "split": "val",
                    "n": 6,
                    "seeds": [],
                    "baseline": None,
                    "same_protocol": False,
                    "slices": ["epoch"],
                    "scope": "本语料、本配置、这一次运行",
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.csv",
                    ],
                },
            ]
        },
    )
    write_json(
        project_dir / "cost.json",
        {
            "entries": [
                {
                    "stage": "training",
                    "value": 96.40,
                    "unit": "second",
                    "basis": "measured",
                    "source": "run.json",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "inference",
                    "value": 0.85,
                    "unit": "second_per_1000_tokens",
                    "basis": "measured",
                    "source": "bench_log.csv",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "inference",
                    "value": 0.041,
                    "unit": "second_per_batch",
                    "basis": "measured",
                    "source": "bench_log.csv",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "evaluation",
                    "value": 0.0,
                    "unit": "count",
                    "basis": "measured",
                    "source": "metrics.csv",
                    "shared": True,
                    "extra": False,
                },
            ]
        },
    )


def _p3_items() -> list[dict[str, object]]:
    categories = ("keyboard", "headphone", "pot")
    colors = ("red", "blue", "gray")
    conditions = ("nine", "eight")
    items: list[dict[str, object]] = []
    for index in range(1, 61):
        split = "train" if index <= 36 else ("val" if index <= 48 else "test")
        items.append(
            {
                "item_id": f"IT{index:03d}",
                "category": categories[(index - 1) % 3],
                "color": colors[((index - 1) // 3) % 3],
                "condition": conditions[(index - 1) % 2],
                "split": split,
                "has_text": "yes" if index % 5 == 0 else "no",
            }
        )
    return items


def _wrong_label(dimension: str, label: str) -> str:
    choices = {
        "category": ["keyboard", "headphone", "pot"],
        "color": ["red", "blue", "gray"],
        "condition": ["nine", "eight"],
    }[dimension]
    index = choices.index(label)
    return choices[(index + 1) % len(choices)]


def _write_p3(project_dir: Path) -> None:
    project_dir.mkdir(parents=True, exist_ok=True)
    items = _p3_items()
    write_csv(
        project_dir / "items.csv",
        items,
        ["item_id", "category", "color", "condition", "split", "has_text"],
    )

    image_rows: list[dict[str, str]] = []
    image_index = 1
    for item in items:
        item_id = str(item["item_id"])
        count = 3 if int(item_id[2:]) <= 30 else 2
        for image_number in range(1, count + 1):
            split = str(item["split"])
            if item_id == "IT010" and image_number == 2:
                split = "val"
            elif item_id == "IT011" and image_number == 2:
                split = "val"
            elif item_id == "IT012" and image_number == 2:
                split = "val"  # IT012 的 item split 是 train；这里改 val，制造跨 split
            elif item_id == "IT013" and image_number == 2:
                split = "val"
            image_rows.append(
                {
                    "image_id": f"IM{image_index:04d}",
                    "item_id": item_id,
                    "split": split,
                    "path": f"images/{image_index:04d}.png",
                }
            )
            image_index += 1
    write_csv(
        project_dir / "images.csv",
        image_rows,
        ["image_id", "item_id", "split", "path"],
    )

    annotation_rows: list[dict[str, str]] = []
    row_index = 0
    for item in items:
        item_id = str(item["item_id"])
        for dimension in ("category", "color", "condition"):
            true_label = str(item[dimension])
            a1 = true_label
            a2 = true_label if row_index < 148 else _wrong_label(dimension, true_label)
            gold = "" if 31 <= int(item_id[2:]) <= 36 else true_label
            annotation_rows.append(
                {
                    "item_id": item_id,
                    "split": str(item["split"]),
                    "dimension": dimension,
                    "a1": a1,
                    "a2": a2,
                    "gold": gold,
                }
            )
            row_index += 1
    write_csv(
        project_dir / "annotation.csv",
        annotation_rows,
        ["item_id", "split", "dimension", "a1", "a2", "gold"],
    )
    write_json(
        project_dir / "annotation_summary.json",
        {"reported_kappa": 0.61, "reported_raw_agreement": 0.82},
    )
    write_csv(
        project_dir / "annotation_log.csv",
        [{"item_id": f"IT{index:03d}", "person_hour": 0.156} for index in range(1, 61)],
        ["item_id", "person_hour"],
    )
    write_csv(
        project_dir / "bench_log.csv",
        [
            {
                "run_id": "p3-2201-a",
                "stage": "inference",
                "value": 1.58,
                "unit": "second_per_1000_images",
            },
            {
                "run_id": "p3-2201-a",
                "stage": "inference",
                "value": 1.06,
                "unit": "second_per_1000_images",
            },
        ],
        ["run_id", "stage", "value", "unit"],
    )

    write_json(
        project_dir / "metrics.json",
        {
            "routes": [
                {"name": "hand_fill", "joint_exact": 0.50, "n": 24, "split": "test", "seeds": []},
                {"name": "cnn", "joint_exact": 0.5833, "n": 24, "split": "test", "seeds": [2004]},
                {
                    "name": "cnn_ocr",
                    "joint_exact": 0.5417,
                    "n": 24,
                    "split": "test",
                    "seeds": [2004],
                },
            ]
        },
    )

    (project_dir / "DATA_CARD.md").write_text(
        "# 数据卡：p3 图片标注集（构造）\n\n"
        "## 来源\n`synthetic`；由 `archive.py` 运行时生成。\n\n"
        "## 许可\n教学示例。\n\n"
        "## 规模\n60 个 item / 150 条图像记录。\n\n"
        "## 切分\n按 item 36/12/12；共 150 条图像记录。\n\n"
        "## seed\n2201。\n\n"
        "## 偏差\n构造标注模拟；4 个 item 的图跨 split；6 个 item 缺 gold。\n",
        encoding="utf-8",
    )
    (project_dir / "MODEL_CARD.md").write_text(
        "# 模型卡：p3 属性分类器（构造）\n\n"
        "## 用途\n商品属性预填教学。\n\n"
        "## 评测\n24 张 test 的 joint exact；单 seed。\n\n"
        "## 许可\n教学示例。\n",
        encoding="utf-8",
    )
    (project_dir / "RUNS.md").write_text(
        "# 运行记录\n\n"
        "- run_id: p3-2201-a\n"
        "- command: python main.py train --config config.json\n"
        "- seed: 2004\n",
        encoding="utf-8",
    )
    write_json(
        project_dir / "run.json",
        {
            "run_id": "p3-2201-a",
            "command": "python main.py train --config config.json",
            "seed": 2004,
            "config": "config.json",
            "test_metrics": "metrics.json",
        },
    )
    write_json(
        project_dir / "config.json",
        {"epochs": 5, "batch_size": 8, "lr": 0.001},
    )
    write_json(
        project_dir / "claims.json",
        {
            "claims": [
                {
                    "claim_id": "P3-C1",
                    "text": "CNN 全面优于手填。",
                    "claim_type": "comparison",
                    "claimed_level": "受控对比",
                    "metric_file": "metrics.json",
                    "metric_key": "routes.cnn.joint_exact",
                    "expected_value": 0.5833,
                    "split": "test",
                    "n": 24,
                    "seeds": [2004],
                    "baseline": "hand_fill",
                    "same_protocol": True,
                    "slices": ["route"],
                    "scope": "本标注集",
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.json",
                    ],
                },
                {
                    "claim_id": "P3-C2",
                    "text": "CNN 在 24 张 test 上 joint exact 为 0.58。",
                    "claim_type": "reading",
                    "claimed_level": "实测",
                    "metric_file": "metrics.json",
                    "metric_key": "routes.cnn.joint_exact",
                    "expected_value": 0.5833,
                    "split": "test",
                    "n": 24,
                    "seeds": [2004],
                    "baseline": None,
                    "same_protocol": False,
                    "slices": ["route"],
                    "scope": "本标注集",
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.json",
                    ],
                },
                {
                    "claim_id": "P3-C3",
                    "text": "这套路线可直接上线。",
                    "claim_type": "generalization",
                    "claimed_level": "实测",
                    "metric_file": "metrics.json",
                    "metric_key": "routes.cnn.joint_exact",
                    "expected_value": 0.5833,
                    "split": "test",
                    "n": 24,
                    "seeds": [2004],
                    "baseline": None,
                    "same_protocol": False,
                    "slices": ["route"],
                    "scope": "本标注集",
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.json",
                    ],
                },
            ]
        },
    )
    write_json(
        project_dir / "cost.json",
        {
            "entries": [
                {
                    "stage": "labeling",
                    "value": 9.36,
                    "unit": "person_hour",
                    "basis": "measured",
                    "source": "annotation_log.csv",
                    "shared": True,
                    "extra": False,
                },
                {
                    "stage": "training",
                    "value": 0.27,
                    "unit": "minute",
                    "basis": "measured",
                    "source": "run.json",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "inference",
                    "value": 1.58,
                    "unit": "second_per_1000_images",
                    "basis": "measured",
                    "source": "bench_log.csv",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "inference",
                    "value": 1.06,
                    "unit": "second_per_1000_images",
                    "basis": "measured",
                    "source": "bench_log.csv",
                    "shared": False,
                    "extra": True,
                },
                {
                    "stage": "evaluation",
                    "value": 9.36,
                    "unit": "person_hour",
                    "basis": "measured",
                    "source": "annotation_log.csv",
                    "shared": True,
                    "extra": False,
                },
            ]
        },
    )


def _diffusion_combos() -> list[dict[str, str]]:
    categories = ("包", "鞋", "杯", "书")
    colors = ("红", "蓝", "灰")
    backgrounds = ("白", "桌")
    combos: list[dict[str, str]] = []
    index = 1
    for category in categories:
        for color in colors:
            for background in backgrounds:
                combos.append(
                    {
                        "combo_id": f"C{index:02d}",
                        "category": category,
                        "color": color,
                        "background": background,
                    }
                )
                index += 1
    return combos


def _write_diffusion(project_dir: Path) -> None:
    project_dir.mkdir(parents=True, exist_ok=True)
    combos = _diffusion_combos()
    train_combos = [combo for combo in combos if combo["category"] != "书"]
    book_combos = [combo for combo in combos if combo["category"] == "书"]
    val_combos = book_combos[:3]
    test_combos = book_combos[3:]

    rows: list[dict[str, str]] = []
    image_index = 1
    for combo in train_combos + val_combos + test_combos:
        if combo in train_combos:
            split = "train"
        elif combo in val_combos:
            split = "val"
        else:
            split = "test"
        for _ in range(25):
            rows.append(
                {
                    "image_id": f"DF{image_index:04d}",
                    "combo_id": combo["combo_id"],
                    "category": combo["category"],
                    "color": combo["color"],
                    "background": combo["background"],
                    "split": split,
                }
            )
            image_index += 1
    write_csv(
        project_dir / "images.csv",
        rows,
        ["image_id", "combo_id", "category", "color", "background", "split"],
    )

    write_json(
        project_dir / "metrics.json",
        {
            "split": "val",
            "n": 75,
            "seeds": [2103],
            "cfg": 1.0,
            "steps": 200,
            "conditional": {
                "category": 0.42,
                "color": 0.58,
                "background": 0.33,
                "joint": 0.08,
            },
            "unconditional": {
                "category": 0.33,
                "color": 0.33,
                "background": 0.33,
                "joint": 0.0,
            },
            "unique_rate": {"conditional": 0.12, "unconditional": 0.08},
            "entropy": {"conditional": 0.11, "unconditional": 0.03},
            "cfg_sweep": {
                "cfg1": {"color": 0.33},
                "cfg7": {"color": 0.61},
            },
        },
    )

    (project_dir / "DATA_CARD.md").write_text(
        "# 数据卡：diffusion 合成图集（构造）\n\n"
        "## 来源\n`synthetic`；由 `archive.py` 运行时生成。\n\n"
        "## 许可\n教学示例。\n\n"
        "## 规模\n600 条 32×32 图像记录（尺寸是元数据）；24 个组合。\n\n"
        "## 切分\n按组合 18/3/3；train 不含“书”类。\n\n"
        "## seed\n2201。\n\n"
        "## 偏差\ntest 只含“书”类；val/test 与 train 的类别覆盖不同。\n",
        encoding="utf-8",
    )
    (project_dir / "MODEL_CARD.md").write_text(
        "# 模型卡：diffusion 小去噪器（构造）\n\n"
        "## 用途\n条件生成机制教学。\n\n"
        "## 限制\n单 seed；只有 val；没有 test。\n\n"
        "## 评测\n属性代理指标；无 FID/CLIPScore。\n\n"
        "## 许可\n教学示例。\n",
        encoding="utf-8",
    )
    (project_dir / "RUNS.md").write_text(
        "# 运行记录\n\n"
        "- run_id: diffusion-2201-a\n"
        "- command: python main.py train --seed 2103 --config config.json\n"
        "- seed: 2103\n",
        encoding="utf-8",
    )
    write_json(
        project_dir / "run.json",
        {
            "run_id": "diffusion-2201-a",
            "command": "python main.py train --seed 2103 --config config.json",
            "seed": 2103,
            "config": "config.json",
        },
    )
    write_json(
        project_dir / "config.json",
        {"steps": 200, "batch_size": 16, "lr": 0.0002},
    )
    write_csv(
        project_dir / "bench_log.csv",
        [
            {
                "run_id": "diffusion-2201-a",
                "stage": "inference",
                "value": 0.95,
                "unit": "second_per_16_samples",
            },
            {
                "run_id": "diffusion-2201-a",
                "stage": "inference",
                "value": 0.0048,
                "unit": "second_per_step",
            },
        ],
        ["run_id", "stage", "value", "unit"],
    )
    write_json(
        project_dir / "claims.json",
        {
            "claims": [
                {
                    "claim_id": "D-C1",
                    "text": "条件普遍生效。",
                    "claim_type": "generalization",
                    "claimed_level": "受控对比",
                    "metric_file": "metrics.json",
                    "metric_key": "conditional.joint",
                    "expected_value": 0.08,
                    "split": "val",
                    "n": 75,
                    "seeds": [2103],
                    "baseline": "unconditional",
                    "same_protocol": True,
                    "slices": ["color"],
                    "scope": "val 的 3 个组合",
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.json",
                    ],
                },
                {
                    "claim_id": "D-C2",
                    "text": "CFG=7 比 CFG=1 更跟提示。",
                    "claim_type": "comparison",
                    "claimed_level": "受控对比",
                    "metric_file": "metrics.json",
                    "metric_key": "cfg_sweep.cfg7.color",
                    "expected_value": 0.61,
                    "split": "val",
                    "n": 75,
                    "seeds": [2103],
                    "baseline": "cfg1",
                    "same_protocol": True,
                    "slices": ["cfg"],
                    "scope": "val 的 3 个组合",
                    "source_files": [
                        "DATA_CARD.md",
                        "MODEL_CARD.md",
                        "run.json",
                        "config.json",
                        "metrics.json",
                    ],
                },
            ]
        },
    )
    write_json(
        project_dir / "cost.json",
        {
            "entries": [
                {
                    "stage": "training",
                    "value": 58.30,
                    "unit": "second",
                    "basis": "measured",
                    "source": "run.json",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "inference",
                    "value": 0.95,
                    "unit": "second_per_16_samples",
                    "basis": "measured",
                    "source": "bench_log.csv",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "inference",
                    "value": 0.0048,
                    "unit": "second_per_step",
                    "basis": "measured",
                    "source": "bench_log.csv",
                    "shared": False,
                    "extra": False,
                },
                {
                    "stage": "evaluation",
                    "value": 1.0,
                    "unit": "count",
                    "basis": "estimated",
                    "source": "",
                    "shared": True,
                    "extra": False,
                },
            ]
        },
    )


def build_archive(root: Path = ARCHIVE_DIR) -> dict:
    """重建三份构造档案；返回清单，方便 CLI 与测试核对。"""
    if root.exists():
        shutil.rmtree(root)
    root.mkdir(parents=True, exist_ok=True)
    writers = {"p2": _write_p2, "p3": _write_p3, "diffusion": _write_diffusion}
    for project in PROJECTS:
        writers[project](root / project)
    summary = {
        "projects": list(PROJECTS),
        "gen_seed": GENERATOR_SEED,
        "p2_docs": P2_TEXTS,
        "p3_items": 60,
        "p3_images": 150,
        "diffusion_images": 600,
        "note": "构造审计副本；缺陷人为植入；不引用第 11/20/21 章读数。",
    }
    (root / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return summary
