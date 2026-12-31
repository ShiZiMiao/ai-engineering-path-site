"""C2 judge 偏差演示：只读调用公共包 `judge_stub.judge_pair` 的确定性偏差模式。

默认公共包 `judge` 子命令不启用 position_bias/length_bias（翻转数为 0）；本脚本用构造夹具
显式打开两类偏差模式各跑一组对照组，便于必做 5 复现。
所有文本都是**构造示例/测试夹具，不是数据集，也不是真实模型输出**；不调用真实 API。
退出码：0 通过；2 输入/参数错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_FIXTURE = BASE / "fixtures" / "constructed_judge_pairs.json"


def _common_dir() -> Path:
    return BASE.parents[1] / "common" / "evaluation"


def _import_judge_stub():
    common = _common_dir()
    if not (common / "judge_stub.py").exists():
        raise FileNotFoundError(f"未找到公共模块 evaluation：{common}；请确认在仓库内运行且公共源已落地")
    if str(common) not in sys.path:
        sys.path.insert(0, str(common))
    import judge_stub  # type: ignore[import-not-found]

    return judge_stub


def run_bias(pairs: list[dict[str, str]]) -> dict[str, Any]:
    """对每个构造对子各跑默认、position_bias、length_bias 三组；只返回计数与明细。"""
    js = _import_judge_stub()
    rows: list[dict[str, str]] = []
    for pair in pairs:
        v1, v2 = pair["v1_text"], pair["v2_text"]
        rows.append(
            {
                "fx_id": pair["fx_id"],
                "default_ab": js.judge_pair(v1, v2, order="ab"),
                "default_ba": js.judge_pair(v1, v2, order="ba"),
                "pos_ab": js.judge_pair(v1, v2, order="ab", position_bias=True),
                "pos_ba": js.judge_pair(v1, v2, order="ba", position_bias=True),
                "len_ab": js.judge_pair(v1, v2, order="ab", length_bias=True),
                "len_ba": js.judge_pair(v1, v2, order="ba", length_bias=True),
            }
        )
    n = len(rows)
    out = {
        "status": "ok",
        "n": n,
        "default_flip_count": sum(1 for r in rows if r["default_ab"] != r["default_ba"]),
        "position_bias_first_ab": sum(1 for r in rows if r["pos_ab"] == "v1"),
        "position_bias_first_ba": sum(1 for r in rows if r["pos_ba"] == "v2"),
        "length_bias_longer_ab": sum(
            1 for r, p in zip(rows, pairs) if r["len_ab"] == ("v1" if len(p["v1_text"]) > len(p["v2_text"]) else "v2")
        ),
        "rows": rows,
        "note": "构造桩 judge 的确定性偏差模式，不是真实 LLM，不产出模型能力结论；夹具不是数据集",
    }
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="C2 judge 偏差模式演示（构造桩，不是真实 LLM）")
    ap.add_argument("--input", default=str(DEFAULT_FIXTURE))
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        if not isinstance(data, list) or not data:
            raise ValueError("输入必须是构造对子的非空 JSON 列表")
        out = run_bias(data)
    except (FileNotFoundError, ValueError, json.JSONDecodeError, KeyError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
