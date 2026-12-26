"""Generate DATA_CARD.md and MODEL_CARD.md drafts from result files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import CATEGORIES, COLORS, CONDITIONS, SEEDS


def _read(path: Path) -> dict[str, Any]:
    if not Path(path).exists():
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _fmt(value: Any, digits: int = 4) -> str:
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    if value is None:
        return "按本机复跑回填"
    return str(value)


def write_data_card(data_dir: Path, results_dir: Path, out_path: Path) -> None:
    summary = _read(Path(data_dir) / "summary.json")
    agreement = _read(Path(results_dir) / "agreement.json")
    dims = agreement.get("dims", {})
    lines = [
        "# 数据卡：第 20 章 P3 图片理解教学标注集",
        "",
        "> 教学示例，不是平台真实数据。A1/A2 是构造标注模拟，不是真实人工标注；",
        "> 一致率/kappa 只作流水线演示，不写成真实 IAA。",
        "",
        "## 1. 来源与许可",
        "",
        "- 来源：`code/shiguang/foundation/ch56/data.py` 运行时生成；不抓取、不下载图片、不调用外部模型。",
        (
            f"- 生成 seed：`gen_seed={SEEDS['gen']}`；标注模拟 seed：`label_seed={SEEDS['label']}`；"
            f"训练 seed：{', '.join(str(seed) for seed in SEEDS['train'])}。"
            "切分是确定性分层构造，不用随机种子。"
        ),
        "- 许可：`教学示例`；无第三方数据许可；无真实个人信息、真实品牌/型号。",
        "- 文字串 `M42`/`T08`/`305` 为虚构；`305` 只作序列串，不进价格字段。",
        "",
        "## 2. 规模与切分",
        "",
        (
            f"- 规模：{_fmt(summary.get('items'))} 个 item；"
            f"{_fmt(summary.get('images'))} 张 96×96 图；"
            f"文字子集 {_fmt(summary.get('text_items'))} item / "
            f"{_fmt(summary.get('text_images'))} 图。"
        ),
        "- 切分：按 item 72/24/24 = 180/60/60 图；同一 item 的 2–3 张图不跨 split；test 60 图/24 item。",
        f"- 类别：{'、'.join(CATEGORIES)}；颜色：{'、'.join(COLORS)}；成色：{'、'.join(CONDITIONS)}。",
        "- `category` 是教学对象类别；平台品类只做映射表（键盘/耳机→数码，锅具→生活用品，图书→图书），不写进主 schema。",
        "",
        "## 3. 字段",
        "",
        "- `item_id`、`image_id`、`category`、`color`、`condition`、`text`、`view`、`lighting`、`blur`、`occlusion`、`split`。",
        "- `seller_*` 是构造的卖家手填基线，不是平台真实填写准确率。",
        "- 不设 `price`、品牌、真实型号。",
        "",
        "## 4. 标注与 gold",
        "",
        "- 标注指南见 `ANNOTATION_GUIDE.md`；A1/A2 全量双标 300 张；边界样例注入可控分歧；争议仲裁 → `gold`。",
        "- `truth` 是生成参数，只用于审计标注质量；`gold` 是仲裁产物。训练/评测读 `annotation.csv` 的 gold，不读 `items.csv` 的 truth。",
        f"- 争议：{_fmt(agreement.get('disputes'))} 张；争议率 {_fmt(agreement.get('dispute_rate'))}。",
    ]
    for dim in ("category", "color", "condition", "text"):
        info = dims.get(dim, {})
        lines.append(
            (
                f"- {dim}：raw agreement {_fmt(info.get('raw_agreement'))}；"
                f"kappa {_fmt(info.get('kappa'))}；n={_fmt(info.get('n'))}。"
            )
        )
    lines += [
        "",
        "## 5. 已知偏差与不适用",
        "",
        "- 合成图只模拟视角/光照/背景/模糊/遮挡，不代表真实商品拍摄条件。",
        "- 300 张/120 item 不是平台规模；60 图 test 的区间很宽，不报显著性。",
        "- 不适用：平台真实商品/规模；真实标注团队一致性；CNN/CLIP/VLM 能力评测/榜单；生产选型；P1/P4/客服。",
        "",
        "## 6. 维护",
        "",
        "- `python main.py data` / `python main.py annotate` 复跑；计数以 `results/summary.json` 为准。",
        "- 换参数/实现要重跑并同步 `docs/case-shiguang.md` §6.24、本卡与正文表。",
        "",
    ]
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")


def write_model_card(results_dir: Path, out_path: Path) -> None:
    train = _read(Path(results_dir) / "train.json")
    eval_data = _read(Path(results_dir) / "eval.json")
    runs = train.get("runs", [])
    first = runs[0] if runs else {}
    lines = [
        "# 模型卡：第 20 章 P3 属性分类（多任务 CNN）",
        "",
        "> 教学示例；许可 `待确认`。模型只在合成教学图上训练/评测，不外推为平台能力。",
        "",
        "## 1. 任务与数据",
        "",
        "- 任务：从 96×96 商品图预测 `category` / `color` / `condition` 三个属性；OCR 路线单独读文字子集。",
        "- 训练数据：120 item / 300 图中的 train split（72 item / 180 图）；标签读 `annotation.csv` 的 gold。",
        "- 数据卡：见 `DATA_CARD.md`。",
        "",
        "## 2. 架构与训练",
        "",
        "- 架构：3 个卷积块（16/32/64）+ BatchNorm + ReLU + MaxPool + GAP；3 个线性头。",
        (
            f"- 训练 seed：{', '.join(str(seed) for seed in train.get('seeds', SEEDS['train']))}；"
            f"epochs={_fmt(train.get('epochs'))}。"
        ),
        "- 增强：亮度/对比度/裁剪；不做水平翻转（文字会反）。",
        "- 复现：`python main.py data && python main.py annotate && python main.py train && python main.py eval`。",
        "- `train` 默认单 seed；`train --seeds 2004,2005,2006` 跑 3 个 seed 的 val 范围。",
        "",
        "## 3. 评测",
        "",
    ]
    if eval_data:
        ci = eval_data.get("joint_ci", [None, None])
        lines += [
            (
                f"- test 联合 exact：{_fmt(eval_data.get('joint'))}"
                f"（95% Wilson {_fmt(ci[0])}–{_fmt(ci[1])}）。"
            ),
            f"- 逐维准确率：{json.dumps(eval_data.get('per_dim', {}), ensure_ascii=False)}。",
            f"- best val 联合 exact：{_fmt(first.get('best_val_joint'))}；test n={_fmt(eval_data.get('n'))}。",
        ]
    else:
        lines.append("- 读数按本机复跑回填（`results/eval.json`）。")
    lines += [
        "",
        "## 4. 路线与限制",
        "",
        "- 路线对比见 `results/routes.json`；成本见 `results/cost.json`。",
        "- VLM 未实测：只有成本模型 + 构造失败示例 + 决策表，不写准确率数字。",
        "- 限制：合成图、样本小、test 60 图/24 item；不能外推为真实商品/规模；不用于生产选型。",
        "- 许可：`待确认`；复用前请向作者确认。",
        "",
    ]
    Path(out_path).write_text("\n".join(lines), encoding="utf-8")
