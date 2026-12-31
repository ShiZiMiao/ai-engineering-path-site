"""C9 参考实现 CLI：mix / cpt / longctx / check / figures。

只用 Python 3.12 标准库，CPU-only、离线；不联网、不调用 GPU、不调用外部模型；
不读取、不生成、不修改任何已登记的继续预训练与对齐实验包；夹具全是测试夹具，不是数据集。
所有参数（tokens/temperature/max_epochs/seed、cpt 配置、longctx 配置）必须显式传入，无默认值；
缺参/非法退 2 并在 stderr 打 error:。
退出码：ok → 0；fail → 1；参数/输入/夹具错误 → 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cpt
import longctx
import mixture

ROOT = Path(__file__).resolve().parent
FIX = ROOT / "fixtures"
DOCS = "测试夹具，不是数据集；不用于业务读数；不进入案例圣经。"


def _emit(payload: dict, code: int | None = None) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    status = payload.get("status", "ok")
    if code is not None:
        return code
    return 0 if status == "ok" else 1


def cmd_mix(args: argparse.Namespace) -> int:
    try:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
        result = mixture.run(
            spec,
            tokens=args.tokens,
            temperature=args.temperature,
            max_epochs=args.max_epochs,
            seed=args.seed,
        )
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_cpt(args: argparse.Namespace) -> int:
    try:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        result = cpt.run(Path(args.corpus), cfg)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_longctx(args: argparse.Namespace) -> int:
    try:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        result = longctx.run(cfg)
    except (ValueError, OSError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言；不依赖外部数据。"""
    # 1) 配比：归一化、token 分配守恒、阶段预算守恒
    spec = json.loads((FIX / "mix_ok.json").read_text(encoding="utf-8"))
    res = mixture.run(spec, tokens=1_000_000, temperature=0.5, max_epochs=1.0, seed=7)
    assert res["status"] == "ok", res["failed"]
    total_tokens = sum(d["expected_tokens"] for d in res["domains"])
    assert abs(total_tokens - 1_000_000) < 1.0, total_tokens
    assert abs(sum(d["temperature_weight"] for d in res["domains"]) - 1.0) < 1e-4
    assert all(d["effective_epochs"] > 0 for d in res["domains"])
    stage_tokens = sum(s["tokens"] for s in res["stages"])
    assert abs(stage_tokens - 1_000_000) < 1.0, stage_tokens

    # 2) 配比：温度压低/拉高对权重的影响、有效轮次单调、缺陷夹具失败
    spec_t1 = mixture.temperature_weights({"a": 0.9, "b": 0.1}, 2.0)
    spec_t05 = mixture.temperature_weights({"a": 0.9, "b": 0.1}, 0.5)
    assert spec_t1["a"] > spec_t1["b"] and spec_t05["b"] > 0.1
    bad_spec = json.loads((FIX / "mix_bad.json").read_text(encoding="utf-8"))
    bad = mixture.run(bad_spec, tokens=1_000_000, temperature=0.5, max_epochs=1.0, seed=7)
    assert bad["status"] == "fail"
    assert "weights_not_normalized" in bad["failed"]
    assert "stage_shares_not_normalized" in bad["failed"]
    assert any(f.startswith("oversampling:") for f in bad["failed"])
    # 阶段份额修到 1 后仍会触发 stage_weights_align_domains
    fixed_shares = json.loads(json.dumps(bad_spec))
    fixed_shares["stages"][1]["share"] = 0.3
    res_fixed = mixture.run(fixed_shares, tokens=1_000_000, temperature=0.5, max_epochs=1.0, seed=7)
    assert res_fixed["status"] == "fail"
    assert "stage_weights_align_domains" in res_fixed["failed"], res_fixed["failed"]
    assert "stage_shares_not_normalized" not in res_fixed["failed"]
    # 只改 domains 权重到和为 1 但不对齐阶段汇总，也触发对齐失败
    misaligned = json.loads(json.dumps(spec))
    misaligned["domains"] = [
        {"name": "general", "weight": 0.4, "unique_tokens": 600000},
        {"name": "domain_a", "weight": 0.3, "unique_tokens": 400000},
        {"name": "domain_b", "weight": 0.2, "unique_tokens": 300000},
        {"name": "domain_c", "weight": 0.1, "unique_tokens": 250000},
    ]
    res_misaligned = mixture.run(misaligned, tokens=1_000_000, temperature=0.5, max_epochs=1.0, seed=7)
    assert res_misaligned["status"] == "fail"
    assert "stage_weights_align_domains" in res_misaligned["failed"], res_misaligned["failed"]

    # 3) toy 计数模拟：标签字段、同 seed 可复现、无回放通用探针变差、回放减轻
    corpus = FIX / "domains.jsonl"
    cfg_no = json.loads((FIX / "cpt_config.json").read_text(encoding="utf-8"))
    a = cpt.run(corpus, cfg_no)
    b = cpt.run(corpus, cfg_no)
    assert a == b, "同 seed 应可复现"
    assert a["model_kind"] == "toy_counting_model" and a["not_transformer"] is True
    assert a["probe_degraded"] is True, a["after"]
    assert a["target_improved"] is True, a["after"]
    cfg_replay = json.loads((FIX / "cpt_config_replay.json").read_text(encoding="utf-8"))
    r = cpt.run(corpus, cfg_replay)
    assert r["forgetting_delta"] < a["forgetting_delta"], (r["forgetting_delta"], a["forgetting_delta"])
    assert r["status"] == "ok"
    # 重叠语料应被拒绝（训练/回放文本与 held-out 文本逐字重叠）
    bad_corpus = FIX / "domains_overlap.jsonl"
    if bad_corpus.exists():
        try:
            cpt.load_corpus(bad_corpus)
        except ValueError as exc:
            assert "重叠" in str(exc), str(exc)
        else:
            raise AssertionError("重叠语料应抛 ValueError")

    # 4) 长上下文：缩放/成本单调、分桶守恒、缺陷夹具失败
    lc_ok = json.loads((FIX / "longctx_ok.json").read_text(encoding="utf-8"))
    ok = longctx.run(lc_ok)
    assert ok["status"] == "ok", ok["failed"]
    assert ok["estimated"] is True
    assert ok["attention_pairs"]["target_len"] > ok["attention_pairs"]["train_len"]
    assert ok["attention_pairs"]["ratio"] > 1
    assert ok["selected"]["method"] == "rope_scaling"
    lc_bad = json.loads((FIX / "longctx_bad.json").read_text(encoding="utf-8"))
    fail = longctx.run(lc_bad)
    assert fail["status"] == "fail"
    assert "target_not_longer_than_train" in fail["failed"]
    assert "buckets_not_conserved" in fail["failed"]
    assert "long_share_exceeds_max" in fail["failed"]

    print("check: ok（4 组断言通过）")
    return 0


def cmd_figures(_args: argparse.Namespace) -> int:
    import make_figures

    written = make_figures.main()
    for path in written:
        print(path)
    return 0


class _Parser(argparse.ArgumentParser):
    """把 argparse 的参数错误统一成 stderr 的 error: 前缀并退 2。"""

    def error(self, message: str) -> None:  # type: ignore[override]
        print(f"error: {message}", file=sys.stderr)
        raise SystemExit(2)


def build_parser() -> argparse.ArgumentParser:
    parser = _Parser(prog="main.py", description="C9 数据配比与继续预训练离线工具链")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("mix", help="配比、温度采样、有效轮次与阶段计划")
    p.add_argument("--spec", required=True)
    p.add_argument("--tokens", type=int, required=True)
    p.add_argument("--temperature", type=float, required=True)
    p.add_argument("--max-epochs", type=float, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.set_defaults(func=cmd_mix)

    p = sub.add_parser("cpt", help="toy 计数模型 CPT 机制演示")
    p.add_argument("--config", required=True)
    p.add_argument("--corpus", required=True)
    p.set_defaults(func=cmd_cpt)

    p = sub.add_parser("longctx", help="长上下文位置缩放/成本算账")
    p.add_argument("--config", required=True)
    p.set_defaults(func=cmd_longctx)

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
