"""C2 污染/泄漏检查薄脚本：用字符 5-gram 包含率或精确子串判断评测题是否进入训练文本。

公共模块未提供污染检查命令；本脚本只做 C 侧最小演示，夹具是**构造示例/测试夹具，不是数据集**。
语义：
- 未提供 `--train` 或训练文本为空 → status=skip，写明原因，退出码 0（不伪装成 pass）；
- 有命中 → status=fail，退出码 1；
- 无命中 → status=pass，退出码 0；
- 文件缺失/非法 JSON → 退出码 2，错误带 `input_error:`。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_EVAL = BASE / "fixtures" / "constructed_eval_texts.json"
DEFAULT_TRAIN = BASE / "fixtures" / "constructed_train_clean.json"
THRESHOLD = 0.7


def _char_ngrams(text: str, n: int = 5) -> set[str]:
    if len(text) < n:
        return {text}
    return {text[i : i + n] for i in range(len(text) - n + 1)}


def containment(item_text: str, doc_text: str, n: int = 5) -> float:
    grams = _char_ngrams(item_text, n)
    return len(grams & _char_ngrams(doc_text, n)) / len(grams)


def check_contamination(
    eval_texts: dict[str, str],
    train_texts: list[str] | None,
    threshold: float = THRESHOLD,
) -> dict[str, Any]:
    """返回 status(pass/fail/skip)、hits 与 reasons；不修改输入。"""
    if not isinstance(threshold, (int, float)) or isinstance(threshold, bool) or not 0 < threshold <= 1:
        raise ValueError("threshold 必须在 (0, 1] 内")
    if not eval_texts:
        return {"status": "skip", "reason": "评测文本为空，未执行污染检查", "hits": []}
    if train_texts is None or not train_texts:
        return {"status": "skip", "reason": "未提供训练文本（--train），跳过污染检查", "hits": []}
    hits: list[dict[str, Any]] = []
    train_grams = [_char_ngrams(text) for text in train_texts]
    for item_id, item_text in sorted(eval_texts.items()):
        item_grams = _char_ngrams(item_text)
        best = 0.0
        exact = False
        for doc, grams in zip(train_texts, train_grams):
            if item_text in doc:
                exact = True
            best = max(best, len(item_grams & grams) / len(item_grams))
        if exact or best >= threshold:
            hits.append({"eval_id": item_id, "exact": exact, "containment": round(best, 4)})
    status = "fail" if hits else "pass"
    return {
        "status": status,
        "threshold": threshold,
        "n_eval": len(eval_texts),
        "n_train": len(train_texts),
        "hits": hits,
        "note": "字符 5-gram 包含率是教学口径；真实语料需做长度与假阳性复核；夹具不是数据集",
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="C2 评测集—训练文本污染/泄漏最小检查（构造夹具）")
    ap.add_argument("--eval", default=str(DEFAULT_EVAL))
    ap.add_argument("--train", default=None)
    ap.add_argument("--threshold", type=float, default=THRESHOLD)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    try:
        eval_data = json.loads(Path(args.eval).read_text(encoding="utf-8"))
        if not isinstance(eval_data, dict):
            raise ValueError("--eval 必须是 {评测题 ID: 文本} 的 JSON 对象")
        eval_texts = {str(k): str(v) for k, v in eval_data.items() if not str(k).startswith("_")}
        train_texts: list[str] | None = None
        if args.train is not None:
            train_data = json.loads(Path(args.train).read_text(encoding="utf-8"))
            if not isinstance(train_data, list):
                raise ValueError("--train 必须是文本 JSON 列表")
            train_texts = [str(x) for x in train_data]
        result = check_contamination(eval_texts, train_texts, threshold=args.threshold)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["status"] == "fail" else 0


if __name__ == "__main__":
    raise SystemExit(main())
