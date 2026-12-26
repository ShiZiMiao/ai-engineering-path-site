"""C2 复现清单核对器：只检查构造复现清单字段完整性与 skip 原因，不跑训练、不调模型。

构造示例/测试夹具，不是数据集；不新增数据登记、不写业务读数。
退出码：0 字段完整且 skip 原因齐全；1 有缺失或 skip 无原因；2 输入/参数错误。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

BASE = Path(__file__).resolve().parent
DEFAULT_MANIFEST = BASE / "fixtures" / "constructed_repro_complete.json"
DEFAULT_OUT = BASE / "out" / "repro_check.json"

REQUIRED_TOP = [
    "code_version",
    "data_version",
    "model_card",
    "hyperparams",
    "seed",
    "environment",
    "command",
    "result_record",
]
REQUIRED_RESULT = ["path", "metric_summary"]
BANNED_TERMS = ["模型回归评测"]  # 统一用“模型能力回归评测”/“退化评测”


def check_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    """返回 status、missing_fields、warnings；不修改输入。"""
    missing: list[str] = []
    warnings: list[str] = []
    for key in REQUIRED_TOP:
        if key not in manifest or manifest[key] in (None, "", [], {}):
            missing.append(key)
    result = manifest.get("result_record")
    if isinstance(result, dict):
        for key in REQUIRED_RESULT:
            if key not in result or result[key] in (None, "", [], {}):
                missing.append(f"result_record.{key}")
    elif "result_record" not in missing:
        missing.append("result_record")
    skip_checks = manifest.get("skip_checks")
    if skip_checks is not None:
        if not isinstance(skip_checks, list):
            missing.append("skip_checks")
        else:
            for idx, item in enumerate(skip_checks):
                if not isinstance(item, dict):
                    missing.append(f"skip_checks[{idx}]")
                    continue
                if item.get("status") != "skip":
                    warnings.append(f"skip_checks[{idx}] 的 status 不是 skip，复现清单只登记跳过项")
                if not isinstance(item.get("reason"), str) or not item["reason"].strip():
                    missing.append(f"skip_checks[{idx}].reason")
    text = json.dumps(manifest, ensure_ascii=False)
    for term in BANNED_TERMS:
        if term in text:
            warnings.append(f"出现禁用术语：{term}；统一用“模型能力回归评测”或“退化评测”")
    status = "fail" if missing else "pass"
    return {
        "status": status,
        "missing_fields": missing,
        "warnings": warnings,
        "source": "构造示例/测试夹具，不是数据集",
    }


def load_manifest(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="核对构造复现清单字段完整性（不跑训练）")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args(argv)
    try:
        manifest = load_manifest(args.manifest)
        if not isinstance(manifest, dict):
            raise ValueError("复现清单顶层必须是 JSON 对象")
        result = check_manifest(manifest)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
