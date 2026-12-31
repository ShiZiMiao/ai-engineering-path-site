"""C1 只读派生切片清单：从基础册第 47 章《P2 小 GPT》的 P2 语料生成清单。

产出 manifest/stats/checks/DATA_CARD；只读源语料，不生成后续继续预训练与对齐实验包；
临时语料写入系统临时目录并在退出前清理。
退出码：0 无 fail；1 有数据测试 fail；2 参数或输入错误（如找不到基础册 ch47/corpus.py、
--raw-docs 太小、阈值不在 (0, 1)）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import c1_checks
from p2_readonly import NEAR_DUP_THRESHOLD, RAW_DOCS, SEED, load_p2

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE / "out"
SOURCE_NOTE = "基础册第 47 章《P2 小 GPT》的 P2 教学语料（只读）"
MANIFEST_NOTE = "只读派生切片清单；不是后续继续预训练与对齐实验包，不修改源语料与源读数"
CARD_LICENSE_LABEL = "数据许可：待确认 / 教学示例"
DATA_CARD_NAME = "DATA_CARD.md"


class InputError(ValueError):
    """调用方输入或环境错误：统一映射为退出码 2。"""


def _record_dicts(records: list[Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        data = record.as_dict() if hasattr(record, "as_dict") else dict(record)
        rows.append(data)
    return rows


def _write_jsonl(rows: list[dict[str, Any]], path: Path) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_json(data: dict[str, Any], path: Path) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def data_card_text(stats: dict[str, Any], checks: dict[str, Any]) -> str:
    statuses = "；".join(f"{k}={v['status']}" for k, v in checks["checks"].items())
    skipped_items = list(checks.get("skipped") or [])
    skipped = "；".join(skipped_items) or "无"
    if checks["ok"] and skipped_items:
        skipped_short = "；".join(
            item.split(": ", 1)[0] if ": " in item else item for item in skipped_items
        )
        verdict = f"无 fail（含 {len(skipped_items)} 项 skip：{skipped_short}）"
    elif checks["ok"]:
        verdict = "无 fail（无 skip）"
    else:
        verdict = "存在未通过项"
    threshold = stats.get("near_dup_threshold", NEAR_DUP_THRESHOLD)
    lines = [
        "# C1 数据卡（只读派生自基础册第 47 章《P2 小 GPT》的 P2 教学语料）",
        "",
        "- **名称**：C1 切片清单与数据卡（P2 教学语料只读派生）",
        (
            "- **来源**："
            f"{SOURCE_NOTE}；基础册第 47 章《P2 小 GPT》的 "
            "`code/shiguang/foundation/ch47/corpus.py`"
            "（seed=2041，运行时生成，不真实抓取）"
        ),
        "- **用途**：C1 数据准入、数据测试与数据卡教学；只读派生切片清单；"
        "不是模型训练数据交付、不是后续继续预训练与对齐实验包",
        (
            "- **字段**：`doc_id, source, license, category, condition, selling_points, "
            "title, description, raw_text, near_of`"
        ),
        (
            "- **行字段许可**：`license` 取值为 `synthetic-a`、`synthetic-b`"
            "（`unknown` 来源已整源排除）"
        ),
        (
            f"- **许可/隐私**：{CARD_LICENSE_LABEL}；合成数据，无第三方许可，"
            "无真实个人信息，不写具体许可证名；“许可不明”源是教学构造"
        ),
        (
            "- **规模（本机复跑 stats）**："
            f"raw={stats['raw']}；许可掉量={stats['license_dropped']}；"
            f"清洗掉量={stats['clean_dropped']}；精确去重掉量={stats['exact_dropped']}；"
            f"近重复掉量={stats['near_dropped']}；final={stats['final']}"
        ),
        (
            f"- **切分**：train/val/test = {stats['train']}/{stats['val']}/{stats['test']}"
            "（80/10/10，按记录；`split_seed=2041`）"
        ),
        f"- **去重口径**：精确哈希；近重复字符 5-gram Jaccard，阈值 {threshold}；先去重、后切分",
        "- **已知偏差**：模板化合成文本，不代表平台真实商品文本与分布；n-gram 重叠可能来自模板",
        f"- **数据测试**：{verdict}；{statuses}",
        f"- **显式跳过**：{skipped}",
        (
            "- **不适用**：平台真实商品文本/规模；SFT 指令数据（基础册第 48 章）；"
            "评测集（基础册第 50 章）；后续继续预训练与对齐实验包；"
            "平台业务结论"
        ),
        (
            "- **维护**：`python slice_manifest.py --out-dir out` 复跑；"
            "计数以 `out/stats.json` 与本机输出为准；临时语料不落仓库、不发布"
        ),
        "",
    ]
    return "\n".join(lines)


def validate_inputs(raw_docs: int, near_threshold: float) -> None:
    if raw_docs < 100:
        raise InputError(f"--raw-docs 太小（{raw_docs}），至少 100")
    if not 0.0 < near_threshold <= 1.0:
        raise InputError(f"--near-threshold 必须在 (0, 1] 内，收到 {near_threshold}")


def build(
    out_dir: Path,
    raw_docs: int,
    seed: int,
    near_threshold: float,
    eval_texts: list[str] | None = None,
) -> dict[str, Any]:
    validate_inputs(raw_docs, near_threshold)
    try:
        bundle = load_p2(raw_docs=raw_docs, seed=seed, near_dup_threshold=near_threshold)
    except (FileNotFoundError, ImportError, RuntimeError) as exc:
        raise InputError(str(exc)) from exc
    stats: dict[str, Any] = dict(bundle["stats"])
    splits = {name: _record_dicts(bundle[name]) for name in ("train", "val", "test")}
    # 临时目录用于快照与哈希；退出 with 即清理，不写入仓库。
    with tempfile.TemporaryDirectory(prefix="c01-p2-") as tmp:
        tmp_dir = Path(tmp)
        _write_jsonl(_record_dicts(bundle["raw"]), tmp_dir / "raw.jsonl")
        _write_jsonl(_record_dicts(bundle["clean"]), tmp_dir / "clean.jsonl")
        split_hashes: dict[str, str] = {}
        for name, rows in splits.items():
            part = tmp_dir / f"{name}.jsonl"
            _write_jsonl(rows, part)
            split_hashes[name] = _sha256_file(part)
    cleanup_ok = not tmp_dir.exists()
    checks = c1_checks.run_checks(
        splits, stats, eval_texts=eval_texts, near_threshold=near_threshold
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "name": "C1 P2 只读派生切片清单",
        "source": SOURCE_NOTE,
        "seed": stats["seed"],
        "near_dup_threshold": stats.get("near_dup_threshold", near_threshold),
        "counts": {
            "raw": stats["raw"],
            "license_dropped": stats["license_dropped"],
            "clean_dropped": stats["clean_dropped"],
            "exact_dropped": stats["exact_dropped"],
            "near_dropped": stats["near_dropped"],
            "final": stats["final"],
        },
        "split_counts": {name: len(rows) for name, rows in splits.items()},
        "split_sha256": split_hashes,
        "generated_by": "python slice_manifest.py",
        "temp_cleaned": cleanup_ok,
        "note": MANIFEST_NOTE,
    }
    _write_json(stats, out_dir / "stats.json")
    _write_json(manifest, out_dir / "manifest.json")
    _write_json(checks, out_dir / "checks.json")
    (out_dir / DATA_CARD_NAME).write_text(data_card_text(stats, checks), encoding="utf-8")
    return {"manifest": manifest, "stats": stats, "checks": checks}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="C1 只读派生切片清单与数据测试")
    parser.add_argument("--out-dir", default=str(DEFAULT_OUT))
    parser.add_argument("--raw-docs", type=int, default=RAW_DOCS)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--near-threshold", type=float, default=NEAR_DUP_THRESHOLD)
    args = parser.parse_args(argv)
    try:
        result = build(Path(args.out_dir), args.raw_docs, args.seed, args.near_threshold)
    except InputError as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    stats = result["stats"]
    checks = result["checks"]
    print(
        "raw={raw} license_dropped={license_dropped} clean_dropped={clean_dropped} "
        "exact_dropped={exact_dropped} near_dropped={near_dropped} final={final} "
        "train/val/test={train}/{val}/{test}".format(**stats)
    )
    print("checks: " + ", ".join(f"{k}={v['status']}" for k, v in checks["checks"].items()))
    if checks.get("skipped"):
        print("skipped: " + "；".join(checks["skipped"]))
    print(f"out_dir: {args.out_dir}")
    return 0 if checks["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
