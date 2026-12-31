"""C8《预训练数据工程（大规模）》参考实现 CLI。

命令：plan / dedup / quality / synthetic / manifest / decontaminate / check / figures。
只用 Python 3.12 标准库，CPU-only、离线；不联网、不调用 GPU、不调用外部模型；
不读取、不生成、不修改任何已登记的实验包清单；夹具全是测试夹具，不是数据集。
所有阈值、k/bands/rows/seed 必须显式传入，没有默认值；缺参退 2 并在 stderr 打 error:。
退出码：ok → 0；ok_with_skip 或 fail → 1；参数/输入/夹具错误 → 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import decontaminate
import dedup
import manifest
import plan_model
import quality
import synthetic

ROOT = Path(__file__).resolve().parent
FIX = ROOT / "fixtures"
DOCS = "测试夹具，不是数据集；不用于业务读数；不进入案例圣经。"


def _emit(payload: dict, code: int | None = None, declared: str | None = None) -> int:
    """统一输出：JSON 到 stdout；退出码按 status 约定。"""
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    status = declared or payload.get("status", "ok")
    if code is not None:
        return code
    return 0 if status == "ok" else 1


def cmd_plan(args: argparse.Namespace) -> int:
    try:
        data = manifest.load_fixture(Path(args.fixture))
        result = plan_model.evaluate_plan(data)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_dedup(args: argparse.Namespace) -> int:
    try:
        result = dedup.run(
            Path(args.docs),
            Path(args.pairs),
            threshold=args.threshold,
            k=args.k,
            bands=args.b,
            rows=args.r,
            seed=args.seed,
        )
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_quality(args: argparse.Namespace) -> int:
    try:
        result = quality.run(
            Path(args.docs),
            Path(args.labels),
            threshold=args.threshold,
            seed=args.seed,
            min_len=args.min_len,
            max_punct_ratio=args.max_punct_ratio,
        )
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_synthetic(args: argparse.Namespace) -> int:
    try:
        dc = Path(args.decontam) if args.decontam else None
        result = synthetic.run(Path(args.records), Path(args.real), dc)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_manifest(args: argparse.Namespace) -> int:
    try:
        data = manifest.load_fixture(Path(args.fixture))
        result = manifest.validate_manifest(data)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_decontaminate(args: argparse.Namespace) -> int:
    try:
        result = decontaminate.run(
            Path(args.docs),
            Path(args.benchmark) if args.benchmark else None,
            Path(args.config) if args.config else None,
        )
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言；不依赖外部数据。"""
    # 1) LSH 碰撞概率单调性
    p_low = plan_model.collision_probability(0.3, 32, 4)
    p_high = plan_model.collision_probability(0.9, 32, 4)
    assert p_high > p_low, "相似度越高，撞桶概率应更高"

    # 2) 分片估算
    plan = plan_model.evaluate_plan(manifest.load_fixture(FIX / "plan_small.json"))
    assert plan["docs_per_shard"] == 62500
    assert plan["status"] == "ok"
    assert plan["est_candidate_pairs"] < plan["total_pairs"]

    # 3) 精确去重与近重复：D0002 与 D0001 完全相同，D0003 与 D0001 近重复（标点不同）
    res = dedup.run(FIX / "docs.jsonl", FIX / "pairs_labels.json", threshold=0.5, k=5, bands=8, rows=2, seed=7)
    assert res["exact_dropped"] == 1, res["exact_dropped"]
    docs = {d["doc_id"]: d["text"] for d in dedup.load_docs(FIX / "docs.jsonl")}
    score = dedup.jaccard(dedup.shingles(docs["D0001"], 5), dedup.shingles(docs["D0003"], 5))
    assert score >= 0.5, score
    assert res["candidate_pairs"] <= res["total_pairs"]
    assert res["labeled_metrics"]["true_positive"] <= res["labeled_metrics"]["predicted_pairs"]

    # 4) 质量分类器：阈值单调
    q_high = quality.run(FIX / "quality_docs.jsonl", FIX / "quality_labels.json", 0.8, 7, 8, 0.3)
    q_low = quality.run(FIX / "quality_docs.jsonl", FIX / "quality_labels.json", 0.2, 7, 8, 0.3)
    assert q_high["kept"] <= q_low["kept"], (q_high["kept"], q_low["kept"])
    assert q_high["classifier"]["seed"] == 7

    # 5) 合成数据：正常 ok，缺陷 fail
    s_ok = synthetic.run(FIX / "synthetic_ok.jsonl", FIX / "docs.jsonl", FIX / "decontam_config.json")
    assert s_ok["status"] == "ok", s_ok["failed"]
    s_bad = synthetic.run(FIX / "synthetic_bad.jsonl", FIX / "docs.jsonl", None)
    assert s_bad["status"] == "fail" and "license_recorded" in s_bad["failed"], s_bad["failed"]
    assert any(item["check"] == "decontam_evidence" for item in s_bad["skipped"])

    # 6) manifest：正常 ok，缺陷 fail（缺 pipeline_version 等）
    m_ok = manifest.validate_manifest(manifest.load_fixture(FIX / "manifest_ok.json"))
    assert m_ok["status"] == "ok", m_ok["failed"]
    m_bad = manifest.validate_manifest(manifest.load_fixture(FIX / "manifest_bad.json"))
    assert m_bad["status"] == "fail" and "required_fields" in m_bad["failed"], m_bad["failed"]
    assert "split_valid" in m_bad["failed"]

    # 7) 去污染：有命中判 fail + pre_post_eval skip；缺 benchmark 判 skip
    d_ok = decontaminate.run(FIX / "decontam_docs.jsonl", FIX / "benchmark_items.json", FIX / "decontam_config.json")
    assert d_ok["exact_hits"], "应命中精确泄漏"
    assert d_ok["canary_hits"], "应命中哨兵样本"
    assert d_ok["minhash_hits"], "minhash 方法应被真正执行"
    assert d_ok["time_split_hits"] or d_ok["source_quarantine_hits"], "时间切分/来源隔离应有命中"
    assert d_ok["pre_post_eval"]["status"] == "skip" and d_ok["pre_post_eval"]["reason"]
    assert d_ok["status"] == "fail", "有命中应判 fail"
    d_skip = decontaminate.run(FIX / "decontam_docs.jsonl", None, None)
    assert d_skip["status"] == "skip" and d_skip["skipped"]
    d_clean = decontaminate.run(
        FIX / "decontam_docs_clean.jsonl", FIX / "benchmark_items.json", FIX / "decontam_config.json"
    )
    assert d_clean["status"] == "ok", d_clean["status"]

    print("check: ok（7 组断言通过）")
    return 0


def cmd_figures(_args: argparse.Namespace) -> int:
    import make_figures

    written = make_figures.main()
    for path in written:
        print(path)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="main.py", description="C8 预训练数据工程（大规模）离线工具链")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("plan", help="分片与成本估算")
    p.add_argument("--fixture", required=True)
    p.set_defaults(func=cmd_plan)

    p = sub.add_parser("dedup", help="全局精确去重 + MinHash/LSH 近重复")
    p.add_argument("--docs", required=True)
    p.add_argument("--pairs", required=True)
    p.add_argument("--threshold", type=float, required=True)
    p.add_argument("--k", type=int, required=True)
    p.add_argument("--b", type=int, required=True)
    p.add_argument("--r", type=int, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.set_defaults(func=cmd_dedup)

    p = sub.add_parser("quality", help="规则过滤 + 最小质量分类器")
    p.add_argument("--docs", required=True)
    p.add_argument("--labels", required=True)
    p.add_argument("--threshold", type=float, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--min-len", type=int, required=True)
    p.add_argument("--max-punct-ratio", type=float, required=True)
    p.set_defaults(func=cmd_quality)

    p = sub.add_parser("synthetic", help="合成数据验证清单")
    p.add_argument("--records", required=True)
    p.add_argument("--real", required=True)
    p.add_argument("--decontam", default=None)
    p.set_defaults(func=cmd_synthetic)

    p = sub.add_parser("manifest", help="数据清单字段口径校验")
    p.add_argument("--fixture", required=True)
    p.set_defaults(func=cmd_manifest)

    p = sub.add_parser("decontaminate", help="大规模去污染级联检测")
    p.add_argument("--docs", required=True)
    p.add_argument("--benchmark", default=None)
    p.add_argument("--config", default=None)
    p.set_defaults(func=cmd_decontaminate)

    p = sub.add_parser("check", help="内置关键断言")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("figures", help="生成浅/深 SVG 书内图")
    p.set_defaults(func=cmd_figures)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
