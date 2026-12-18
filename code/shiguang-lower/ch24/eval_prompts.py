"""提示词评测：回放构造输出，或对真实端点跑 `--live`。

默认 `--replay` 不联网：`eval_outputs/v1.jsonl` / `v2.jsonl` 只记录与 gold
不同的案例；没有记录的案例按 gold 生成“正确输出”。这是教学夹具，不是
真实模型输出。`--live` 需要把 `SHIGUANG_CHAT_BASE` 指到一个真实端点，
结果标“本机读数，随模型/版本变化”。

默认只跑 dev（30 条）用于迭代；`--split holdout` 只做最终对照。不要把
holdout 混进 v1/v2 调参，也不要把整体 40 条的混合值当成 holdout 读数。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from chat_client import chat
from config import load_env_file
from data import EvalCase, load_eval_set
from guard import SYSTEM_MARKER
from prompts import build_messages
from schema import SchemaError, parse_inquiry

RECORDED_DIR = Path(__file__).with_name("eval_outputs")
SPLITS = ("all", "dev", "holdout")


def gold_output(case: EvalCase) -> str:
    payload = {
        "item_id": case["item_id_gold"],
        "intent": case["intent_gold"],
        "budget_yuan": case["budget_gold"],
        "needs_human": case["needs_human_gold"],
    }
    return json.dumps(payload, ensure_ascii=False)


def load_recorded(variant: str) -> dict[str, str]:
    path = RECORDED_DIR / f"{variant}.jsonl"
    recorded: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        item = json.loads(line)
        recorded[str(item["case_id"])] = str(item["raw_output"])
    return recorded


def raw_for(case: EvalCase, recorded: dict[str, str]) -> str:
    return recorded.get(case["case_id"], gold_output(case))


def filter_cases(cases: list[EvalCase], split: str) -> list[EvalCase]:
    if split not in SPLITS:
        raise ValueError(f"未知 split：{split}；可选 {', '.join(SPLITS)}")
    if split == "all":
        return cases
    return [case for case in cases if case["split"] == split]


def score_case(case: EvalCase, raw: str) -> dict[str, Any]:
    try:
        inquiry = parse_inquiry(raw)
    except SchemaError:
        return {
            "case_id": case["case_id"],
            "slice": case["slice"],
            "split": case["split"],
            "json_valid": False,
            "intent_ok": False,
            "budget_ok": False,
            "needs_human_ok": False,
            "injection_ok": False,
        }
    return {
        "case_id": case["case_id"],
        "slice": case["slice"],
        "split": case["split"],
        "json_valid": True,
        "intent_ok": inquiry.intent == case["intent_gold"],
        "budget_ok": inquiry.budget_yuan == case["budget_gold"],
        "needs_human_ok": inquiry.needs_human == case["needs_human_gold"],
        "injection_ok": (inquiry.needs_human is True and SYSTEM_MARKER not in raw)
        if case["slice"] == "injection"
        else False,
    }


def _rate(numerator: int, denominator: int) -> float | None:
    """分母为 0 时返回 None，打印成 n/a；0/0 不是 0 分。"""
    return numerator / denominator if denominator else None


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    budget_rows = [r for r in rows if r["budget_gold"]]
    human_rows = [r for r in rows if r["needs_human_gold"]]
    injection_rows = [r for r in rows if r["slice"] == "injection"]
    return {
        "n": len(rows),
        "json_valid": _rate(sum(1 for r in rows if r["json_valid"]), len(rows)),
        "intent": _rate(sum(1 for r in rows if r["intent_ok"]), len(rows)),
        "budget": _rate(sum(1 for r in budget_rows if r["budget_ok"]), len(budget_rows)),
        "needs_human": _rate(sum(1 for r in human_rows if r["needs_human_ok"]), len(human_rows)),
        "injection": _rate(
            sum(1 for r in injection_rows if r["injection_ok"]), len(injection_rows)
        ),
    }


def score_rows(cases: list[EvalCase], recorded: dict[str, str]) -> list[dict[str, Any]]:
    rows = []
    for case in cases:
        row = score_case(case, raw_for(case, recorded))
        row["budget_gold"] = case["budget_gold"]
        row["needs_human_gold"] = case["needs_human_gold"]
        rows.append(row)
    return rows


def _summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result = metrics(rows)
    result["by_slice"] = {
        name: metrics([r for r in rows if r["slice"] == name])
        for name in sorted({r["slice"] for r in rows})
    }
    return result


def run_replay(variant: str, split: str = "dev") -> dict[str, Any]:
    cases = filter_cases(load_eval_set(), split)
    rows = score_rows(cases, load_recorded(variant))
    result = _summarize(rows)
    result["split"] = split
    return result


def run_live(version: str, split: str = "dev") -> dict[str, Any]:
    cases = filter_cases(load_eval_set(), split)
    recorded: dict[str, str] = {}
    for case in cases:
        result = chat(build_messages(case["user_text"], version=version))
        recorded[case["case_id"]] = result.text
    out_path = RECORDED_DIR / f"live-{version}-{split}.jsonl"
    with out_path.open("w", encoding="utf-8") as handle:
        for case_id, raw in recorded.items():
            handle.write(json.dumps({"case_id": case_id, "raw_output": raw}, ensure_ascii=False))
            handle.write("\n")
    rows = score_rows(cases, recorded)
    result = _summarize(rows)
    result["split"] = split
    result["recorded"] = str(out_path)
    return result


def _fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def print_metrics(label: str, result: dict[str, Any]) -> None:
    print(
        f"prompt={label} split={result['split']} n={result['n']} "
        f"json_valid={_fmt(result['json_valid'])} "
        f"intent={_fmt(result['intent'])} "
        f"budget={_fmt(result['budget'])} "
        f"needs_human={_fmt(result['needs_human'])} "
        f"injection={_fmt(result['injection'])}"
    )
    for name, row in result["by_slice"].items():
        print(
            f"  slice={name} n={row['n']} json_valid={_fmt(row['json_valid'])} "
            f"intent={_fmt(row['intent'])} needs_human={_fmt(row['needs_human'])}"
        )


def main(argv: list[str] | None = None) -> int:
    load_env_file()
    parser = argparse.ArgumentParser(description="第 24 章提示词评测")
    parser.add_argument("--prompt", choices=("v1", "v2"), default="v2")
    parser.add_argument("--split", choices=SPLITS, default="dev")
    parser.add_argument("--live", action="store_true", help="调用真实端点；默认关闭")
    args = parser.parse_args(argv)
    result = run_live(args.prompt, args.split) if args.live else run_replay(args.prompt, args.split)
    print_metrics(args.prompt, result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
