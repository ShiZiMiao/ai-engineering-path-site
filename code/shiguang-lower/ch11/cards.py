"""第 11 章：数据卡/模型卡/运行记录的必填项检查。

按表格行标签检查，而不是全文子串；占位读数（未跑/待回填）只提示，不伪装成通过。
"""

from __future__ import annotations

import re
from pathlib import Path

REQUIRED = {
    "DATA_CARD.md": (
        "名称",
        "用途",
        "不适用",
        "来源",
        "生成脚本",
        "许可",
        "字段",
        "规模",
        "划分",
        "seed",
    ),
    "MODEL_CARD.md": (
        "名称",
        "架构",
        "参数",
        "tokenizer",
        "训练数据",
        "训练配置",
        "评测",
        "用途",
        "不适用",
        "限制",
        "许可",
        "复现",
        "引用",
    ),
}
RUN_HEADER = (
    "run_id",
    "command",
    "seed",
    "config",
    "train_loss",
    "val_loss",
    "val_ppl",
    "grad_norm",
)


def _row_value(text: str, label: str) -> str | None:
    match = re.search(rf"(?m)^\|\s*{re.escape(label)}\s*\|\s*(.*?)\s*\|", text)
    return match.group(1).strip() if match else None


def check_file(path: Path, required: tuple[str, ...]) -> list[str]:
    if not path.exists():
        return [f"{path} 不存在"]
    text = path.read_text(encoding="utf-8")
    problems: list[str] = []
    for item in required:
        value = _row_value(text, item)
        if value is None:
            problems.append(f"{path} 缺少表格行：{item}")
        elif not value:
            problems.append(f"{path} 的 {item} 行为空")
        elif item == "引用" and value in {"无", "未跑", "待回填"}:
            problems.append(f"{path} 的 引用 仍是占位：{value}")
    return problems


def check_runs(path: Path) -> list[str]:
    if not path.exists():
        return [f"{path} 不存在"]
    text = path.read_text(encoding="utf-8")
    header = next((line for line in text.splitlines() if line.startswith("| run_id |")), None)
    if header is None:
        return [f"{path} 缺少 run 表头"]
    missing = [item for item in RUN_HEADER if item not in header]
    return [f"{path} 表头缺少：{item}" for item in missing]


def check_cards(root: str | Path) -> list[str]:
    root = Path(root)
    problems: list[str] = []
    for name, required in REQUIRED.items():
        problems.extend(check_file(root / name, required))
    problems.extend(check_runs(root / "RUNS.md"))
    return problems


def placeholder_warnings(root: str | Path) -> list[str]:
    root = Path(root)
    warnings: list[str] = []
    for name in ("DATA_CARD.md", "MODEL_CARD.md", "RUNS.md"):
        path = root / name
        if path.exists() and (
            "未跑" in path.read_text(encoding="utf-8")
            or "待回填" in path.read_text(encoding="utf-8")
        ):
            warnings.append(f"{name} 仍有未跑/待回填读数，待调度方实跑后回填")
    return warnings


def print_check(root: str | Path) -> int:
    problems = check_cards(root)
    if problems:
        print("卡片检查未通过：")
        for problem in problems:
            print(f"- {problem}")
        return 1
    for warning in placeholder_warnings(root):
        print(f"提示：{warning}")
    print("卡片检查通过：DATA_CARD.md / MODEL_CARD.md / RUNS.md 必填行齐全。")
    return 0
