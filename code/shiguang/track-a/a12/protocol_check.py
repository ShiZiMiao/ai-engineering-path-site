"""A12 评测协议自检：只核对评测协议的必填字段与禁用/混用术语。

这不是指标实现，也不是模型能力门禁：不计算任何指标，不替代公共包
``code/shiguang/common/evaluation/`` 的 metrics / agreement / interval /
calibration / gate / judge。

输入是构造示例/测试夹具（`fixtures/constructed_protocol_*.json`），不是数据集；
不用于正文读数、不进入案例圣经。

退出码：0 字段齐全且无禁用术语；1 字段缺失或出现禁用术语；2 参数/输入错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
DEFAULT_PROTOCOL = FIXTURES / "constructed_protocol_complete.json"
DEFAULT_OUT = BASE / "out" / "protocol_check.json"

# 评测协议必填字段（缺一即 fail；README 与 EVAL_PROTOCOL.md 同步说明）
REQUIRED_TOP = [
    "eval_set_version",
    "split",
    "seed",
    "main_metric",
    "guardrail_metrics",
    "slice_sample_sizes",
    "interval",
    "cost_latency",
    "rerun_command",
]

# 禁用或容易混用的术语：只禁混用短语，不禁合法术语“回归任务（regression task）”
BANNED_TERMS = [
    ("模型回归评测", "统一用“模型能力回归评测”或“退化评测”"),
    ("回归任务评测", "混用短语；回归任务（regression task）不是评测，请改写"),
    ("软件回归评测", "混用短语；软件回归测试不是模型评测，请改写"),
]


def _non_empty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict, tuple)):
        return len(value) > 0
    return True


def check_protocol(protocol: dict[str, Any]) -> dict[str, Any]:
    """返回 status、missing_fields、banned_terms、warnings；不计算指标、不改输入。"""
    missing: list[str] = []
    warnings: list[str] = []
    banned: list[str] = []

    for key in REQUIRED_TOP:
        if key not in protocol or not _non_empty(protocol[key]):
            missing.append(key)

    # seed 是显式配置：0 是合法 seed，不能当空值；缺失或 None 才算缺
    if "seed" in protocol and protocol["seed"] is None and "seed" not in missing:
        missing.append("seed")

    # 切片样本量：要求给出每片 n，且不能只有整体 all
    slices = protocol.get("slice_sample_sizes")
    if isinstance(slices, dict):
        if "all" not in slices:
            missing.append("slice_sample_sizes.all")
        if len(slices) < 2:
            warnings.append("slice_sample_sizes 只有一片：看涨点时要拆切片并写 n")
        for name, n in slices.items():
            if not isinstance(n, int) or isinstance(n, bool) or n <= 0:
                missing.append(f"slice_sample_sizes.{name}")
    elif "slice_sample_sizes" not in missing:
        missing.append("slice_sample_sizes")

    # 区间必须带 seed（只校验存在性，不计算区间）
    interval = protocol.get("interval")
    if isinstance(interval, dict):
        if "type" not in interval or not _non_empty(interval.get("type")):
            missing.append("interval.type")
        if "seed" not in interval or interval.get("seed") is None:
            missing.append("interval.seed")
    elif "interval" not in missing:
        missing.append("interval")

    # 主指标与护栏：字符串/对象/列表均可，但护栏不能为空
    main_metric = protocol.get("main_metric")
    if isinstance(main_metric, dict) and not main_metric.get("name"):
        missing.append("main_metric.name")
    guardrails = protocol.get("guardrail_metrics")
    if isinstance(guardrails, list):
        for idx, item in enumerate(guardrails):
            if not _non_empty(item):
                missing.append(f"guardrail_metrics[{idx}]")
    elif isinstance(guardrails, dict) and not _non_empty(guardrails):
        missing.append("guardrail_metrics")

    # 成本与延迟护栏：至少给一项
    cost_latency = protocol.get("cost_latency")
    if isinstance(cost_latency, dict) and not any(_non_empty(v) for v in cost_latency.values()):
        missing.append("cost_latency")

    text = json.dumps(protocol, ensure_ascii=False)
    for term, advice in BANNED_TERMS:
        if term in text:
            banned.append(term)
            warnings.append(f"出现禁用或易混术语：{term}；{advice}")

    status = "fail" if (missing or banned) else "pass"
    return {
        "status": status,
        "missing_fields": missing,
        "banned_terms": banned,
        "warnings": warnings,
        "source": "构造示例/测试夹具，不是数据集；只核对协议字段与术语，不计算指标、不是模型能力门禁",
    }


def load_protocol(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"协议文件不存在：{p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("协议顶层必须是 JSON 对象")
    return data


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="A12 评测协议自检（只核对字段与术语，不算指标）")
    ap.add_argument("--protocol", default=str(DEFAULT_PROTOCOL), help="协议 JSON 路径（构造示例）")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="可选：结果 JSON 写到该路径")
    args = ap.parse_args(argv)
    try:
        protocol = load_protocol(args.protocol)
        result = check_protocol(protocol)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
