"""C13 参考实现 CLI：kdistill / prune / merge / repro / check / figures。

只用 Python 3.12 标准库，CPU-only、离线；不联网、不调用 GPU、不调用任何外部模型或教师 API；
不读取、不生成、不修改任何已登记的继续预训练与对齐实验包；夹具全是测试夹具，不是数据集。
所有参数必须显式传入，无默认值；缺参/非法退 2 并在 stderr 打 error:。
退出码：ok → 0；fail → 1；参数/输入/夹具错误 → 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import kd_toy
import merge_toy
import prune_toy
import repro_check

ROOT = Path(__file__).resolve().parent
FIX = ROOT / "fixtures"
DOCS = "测试夹具，不是数据集；不用于业务读数。"
NOT_REAL_NOTE = "构造夹具与 toy 模型/记录校验器，不是真实模型、真实论文复现或真机实验。"


def _emit(payload: dict, code: int | None = None) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    status = payload.get("status", "ok")
    if code is not None:
        return code
    return 0 if status == "ok" else 1


def _load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _run_module(fn, args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = fn(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    result["not_real_model_note"] = NOT_REAL_NOTE
    return _emit(result)


def cmd_kdistill(args: argparse.Namespace) -> int:
    return _run_module(kd_toy.run, args)


def cmd_prune(args: argparse.Namespace) -> int:
    return _run_module(prune_toy.run, args)


def cmd_merge(args: argparse.Namespace) -> int:
    return _run_module(merge_toy.run, args)


def cmd_repro(args: argparse.Namespace) -> int:
    return _run_module(repro_check.run, args)


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言：读取本目录 fixtures/ 下的构造夹具，不联网、不调用任何外部模型或教师 API。"""
    checks = 0

    # 1) kdistill：正常 + 缺陷 + 同 seed 可复现 + 变体可读
    kd_ok = _load_json(str(FIX / "kdistill_ok.json"))
    kr = kd_toy.run(kd_ok)
    assert kr["status"] == "ok", kr["failed"]
    assert kr["estimated"] is True and kr["model_kind"] == "toy_softmax_classifier" and kr["not_real_model"] is True
    assert kr["assumptions"] and kr["unverified"]
    assert kr == kd_toy.run(kd_ok)
    assert 0.0 <= kr["student_hard_accuracy"] <= 1.0 and 0.0 <= kr["student_kd_accuracy"] <= 1.0
    assert abs(kr["kd_minus_hard"] - (kr["student_kd_accuracy"] - kr["student_hard_accuracy"])) < 1e-12
    assert kr["teacher_soft_entropy"] > 0.0
    assert isinstance(kr["variants"], list) and len(kr["variants"]) >= 1
    kd_bad = kd_toy.run(_load_json(str(FIX / "kdistill_bad.json")))
    assert kd_bad["status"] == "fail" and kd_bad["failed"]
    checks += 1

    # 2) prune：稀疏度单调、结构化剩余比例、缺陷夹具
    p_ok = _load_json(str(FIX / "prune_ok.json"))
    p1 = prune_toy.run(p_ok)
    assert p1["status"] == "ok", p1["failed"]
    assert p1["estimated"] is True and p1["model_kind"] == "toy_weights" and p1["not_real_model"] is True
    assert p1["sparsity_not_equal_speedup"] is True
    assert p1["remaining_params"] == p1["total_w1_params"] - p1["pruned_count"]
    assert abs(p1["remaining_ratio"] - p1["remaining_params"] / p1["total_w1_params"]) < 1e-12
    assert p1["finetune_keeps_pruned_zero"] is True
    # 非结构化 稀疏 0.25 < 0.5 的剩余参数单调
    p25 = prune_toy.run({**p_ok, "scheme": "unstructured", "sparsity": 0.25, "variants": []})
    p50 = prune_toy.run({**p_ok, "scheme": "unstructured", "sparsity": 0.5, "variants": []})
    assert p25["status"] == "ok" and p50["status"] == "ok"
    assert p50["remaining_params"] < p25["remaining_params"]
    # 结构化剩余比例 = 1 − sparsity（按行整除时）
    ps = prune_toy.run({**p_ok, "scheme": "structured", "sparsity": 0.5, "variants": []})
    assert ps["status"] == "ok" and abs(ps["remaining_ratio"] - 0.5) < 1e-12
    p_bad = prune_toy.run(_load_json(str(FIX / "prune_bad.json")))
    assert p_bad["status"] == "fail" and p_bad["failed"]
    checks += 1

    # 3) merge：同源合并、TIES trim 比例、同源拦截、缺陷夹具
    m_ok = _load_json(str(FIX / "merge_ok.json"))
    mr = merge_toy.run(m_ok)
    assert mr["status"] == "ok", mr["failed"]
    assert mr["estimated"] is True and mr["model_kind"] == "toy_weight_merge" and mr["not_real_model"] is True
    assert mr["lineage_ok"] is True
    assert mr["methods"] and all(k in mr["methods"] for k in ("soup_uniform", "soup_greedy", "slerp", "ties"))
    assert 0.0 <= mr["sign_conflict_rate"] <= 1.0
    assert 0.0 <= mr["ties_trim_ratio"] <= 1.0
    assert mr == merge_toy.run(m_ok)
    # TIES：top_k_pct 越小 trim 比例越大（用总元素数验证明确关系）
    m_small = merge_toy.run({**m_ok, "top_k_pct": 0.25})
    m_big = merge_toy.run({**m_ok, "top_k_pct": 0.75})
    assert m_small["status"] == "ok" and m_big["status"] == "ok"
    assert m_small["ties_trim_ratio"] >= m_big["ties_trim_ratio"] - 1e-12
    m_bad = merge_toy.run(_load_json(str(FIX / "merge_bad.json")))
    assert m_bad["status"] == "fail" and m_bad["failed"]
    checks += 1

    # 4) repro：正常/统计/未达/缺陷 四类记录
    r_ok = _load_json(str(FIX / "repro_ok.json"))
    rr = repro_check.run(r_ok)
    assert rr["status"] == "ok", rr["failed"]
    assert rr["estimated"] is True and rr["model_kind"] == "reproduction_record_checker"
    assert rr["not_real_model"] is True
    assert rr["reproduction_status"] == "reproduced"
    assert rr["checks"]["checklist_complete"] is True
    assert rr["verified_claims"] and not rr["unverified_claims"]
    r_stat = repro_check.run(_load_json(str(FIX / "repro_statistical.json")))
    assert r_stat["status"] == "ok", r_stat["failed"]
    assert r_stat["reproduction_status"] == "statistical_only"
    r_not = repro_check.run(_load_json(str(FIX / "repro_not_reproduced.json")))
    assert r_not["status"] == "ok", r_not["failed"]
    assert r_not["reproduction_status"] == "not_reproduced"
    r_trend = repro_check.run(_load_json(str(FIX / "repro_trend.json")))
    assert r_trend["status"] == "ok", r_trend["failed"]
    assert r_trend["reproduction_status"] == "trend_only"
    r_bad = repro_check.run(_load_json(str(FIX / "repro_bad.json")))
    assert r_bad["status"] == "fail" and r_bad["failed"]
    checks += 1

    print(f"check: ok（{checks} 组断言通过）")
    return 0


def _cmd_figures(args: argparse.Namespace) -> int:
    import make_figures

    paths = make_figures.main(args.out)
    for path in paths:
        print(path)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="C13 蒸馏、小模型与论文复现：CPU-only 离线 toy 实验与复现记录校验")
    sub = p.add_subparsers(dest="command", required=True)
    for name, fn, help_text in (
        ("kdistill", cmd_kdistill, "toy softmax 分类器蒸馏：硬标签 vs KD、温度/权重变体"),
        ("prune", cmd_prune, "toy 权重剪枝：非结构化/结构化、剪后微调"),
        ("merge", cmd_merge, "toy 同源模型合并：均匀 soup/贪心 soup/SLERP/TIES"),
        ("repro", cmd_repro, "复现记录校验：清单完整性、等级与证据一致、泄漏检查"),
    ):
        sp = sub.add_parser(name, help=help_text)
        sp.add_argument("--config", required=True, help="JSON 配置文件路径（显式传入，无默认）")
        sp.set_defaults(func=fn)
    cp = sub.add_parser("check", help="内置关键断言")
    cp.set_defaults(func=cmd_check)
    fp = sub.add_parser("figures", help="生成 2 对浅/深 SVG")
    fp.add_argument("--out", default=None, help="可选：输出目录（默认 book/track-c/assets/images/c13）")
    fp.set_defaults(func=_cmd_figures)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
