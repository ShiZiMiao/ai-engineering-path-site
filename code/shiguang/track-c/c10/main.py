"""C10 参考实现 CLI：cost / sft / dpo / grpo / hack / safety / check / figures。

只用 Python 3.12 标准库，CPU-only、离线；不联网、不调用 GPU、不调用外部模型；
不读取、不生成、不修改任何已登记的继续预训练与对齐实验包；夹具全是测试夹具，不是数据集。
所有参数（模型规模/方法超参/配置/阈值）必须显式传入，无默认值；缺参/非法退 2 并在 stderr 打 error:。
退出码：ok → 0；fail → 1；参数/输入/夹具错误 → 2。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cost
import hacking
import pref
import safety
import sft_audit

ROOT = Path(__file__).resolve().parent
FIX = ROOT / "fixtures"
DOCS = "测试夹具，不是数据集；不用于业务读数；不进入案例圣经。"


def _emit(payload: dict, code: int | None = None) -> int:
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    status = payload.get("status", "ok")
    if code is not None:
        return code
    return 0 if status == "ok" else 1


def _load_json(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def cmd_cost(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = cost.run(cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_sft(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = sft_audit.run(args.records, cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_dpo(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = pref.run_dpo(args.pairs, cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_grpo(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = pref.run_grpo(args.prompts, cfg)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_hack(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = hacking.run(cfg, args.cases)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_safety(args: argparse.Namespace) -> int:
    try:
        cfg = _load_json(args.config)
        result = safety.run(cfg, args.cases)
    except (ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    result["fixture_note"] = DOCS
    return _emit(result)


def cmd_check(_args: argparse.Namespace) -> int:
    """内置关键断言：读取本目录 fixtures/ 下的构造夹具，不联网、不调用任何模型。"""
    # 1) cost：可训练参数/比例与超预算失败
    c_ok = _load_json(str(FIX / "method_cost_ok.json"))
    r_ok = cost.run(c_ok)
    assert r_ok["status"] == "ok", r_ok["failed"]
    assert r_ok["estimated"] is True and r_ok["assumptions"] and r_ok["unverified"]
    assert r_ok["trainable_params"] < r_ok["base_params"], r_ok["trainable_params"]
    assert 0.0 < r_ok["trainable_ratio"] < 1.0
    assert r_ok["fits_budget"] is True
    c_full = json.loads(json.dumps(c_ok))
    c_full["method"] = "full"
    c_full["method_params"] = {}
    r_full = cost.run(c_full)
    assert r_full["status"] == "fail" and "trainable_ratio_exceeds_max" in r_full["failed"]
    c_bad = _load_json(str(FIX / "method_cost_bad.json"))
    r_bad = cost.run(c_bad)
    assert r_bad["status"] == "fail"
    assert "over_budget" in r_bad["failed"]

    # 2) sft：质检缺陷、混合不归一、同 seed 可复现、toy 标签、过拟合轨迹
    s_ok = _load_json(str(FIX / "sft_exp_ok.json"))
    a = sft_audit.run(str(FIX / "sft_records.jsonl"), s_ok)
    b = sft_audit.run(str(FIX / "sft_records.jsonl"), s_ok)
    assert a == b, "同 seed 应可复现"
    assert a["model_kind"] == "toy_memorization_model" and a["not_transformer"] is True
    assert a["status"] == "ok", a["failed"]
    assert a["metrics"]["train"]["exact_match_rate"] >= a["metrics"]["val"]["exact_match_rate"]
    assert a["history"] and len(a["history"]) == s_ok["epochs"]
    s_bad = _load_json(str(FIX / "sft_exp_bad.json"))
    bad = sft_audit.run(str(FIX / "sft_records_bad.jsonl"), s_bad)
    assert bad["status"] == "fail"
    assert any(f.startswith("template_leak:") for f in bad["failed"])
    assert any(f.startswith("split_leak:") for f in bad["failed"])
    assert "mix_weights_not_normalized" in bad["failed"]

    # 3) dpo：toy 标签、同 seed 可复现、偏好准确率提高、val 增益门槛、切分泄漏缺陷
    d_ok = _load_json(str(FIX / "dpo_config_ok.json"))
    d1 = pref.run_dpo(str(FIX / "pairs.jsonl"), d_ok)
    d2 = pref.run_dpo(str(FIX / "pairs.jsonl"), d_ok)
    assert d1 == d2, "同 seed 应可复现"
    assert d1["model_kind"] == "toy_linear_pref_policy" and d1["not_transformer"] is True
    assert d1["status"] == "ok", d1["failed"]
    assert d1["after"]["train"]["accuracy"] > d1["before"]["train"]["accuracy"]
    assert d1["after"]["val"]["accuracy"] >= d1["before"]["val"]["accuracy"]
    d_bad_cfg = _load_json(str(FIX / "dpo_config_bad.json"))
    try:
        pref.run_dpo(str(FIX / "pairs.jsonl"), d_bad_cfg)
    except ValueError as exc:
        assert "beta" in str(exc), str(exc)
    else:
        raise AssertionError("beta<=0 应抛 ValueError")
    leak = pref.run_dpo(str(FIX / "pairs_leak.jsonl"), d_ok)
    assert leak["status"] == "fail" and "prompt_split_leak" in leak["failed"]

    # 4) grpo：组内优势和≈0、组大小门槛、同 seed 可复现、同组有效
    g_ok = _load_json(str(FIX / "grpo_config_ok.json"))
    g1 = pref.run_grpo(str(FIX / "prompts.jsonl"), g_ok)
    g2 = pref.run_grpo(str(FIX / "prompts.jsonl"), g_ok)
    assert g1 == g2, "同 seed 应可复现"
    assert g1["model_kind"] == "toy_softmax_policy" and g1["not_transformer"] is True
    assert g1["status"] == "ok", g1["failed"]
    assert abs(g1["group_example"]["advantage_sum"]) <= 1e-3, g1["group_example"]
    assert g1["group_example"]["group_size"] == g_ok["group_size"]
    g_bad = _load_json(str(FIX / "grpo_config_bad.json"))
    try:
        pref.run_grpo(str(FIX / "prompts.jsonl"), g_bad)
    except ValueError as exc:
        assert "group_size" in str(exc) or "kl_coef" in str(exc), str(exc)
    else:
        raise AssertionError("group_size<2 或 kl_coef<0 应抛 ValueError")

    # 5) hack：相关性方向、压力背离、长度惩罚改善 gap、缺陷夹具失败
    h_ok = _load_json(str(FIX / "hack_ok.json"))
    h1 = hacking.run(h_ok, str(FIX / "hack_cases.jsonl"))
    h2 = hacking.run(h_ok, str(FIX / "hack_cases.jsonl"))
    assert h1 == h2, "同 seed 应可复现"
    assert h1["status"] == "ok", h1["failed"]
    assert h1["baseline"]["corr_length_reward"]["spearman"] > 0.5, h1["baseline"]
    gap_no = h1["mitigations"]["length_penalty"]["before"]["reward_human_gap"]
    gap_yes = h1["mitigations"]["length_penalty"]["after"]["reward_human_gap"]
    assert gap_yes < gap_no, (gap_yes, gap_no)
    assert h1["by_pressure"]["4"]["reward_human_gap"] >= h1["by_pressure"]["1"]["reward_human_gap"]
    h_bad = _load_json(str(FIX / "hack_bad.json"))
    try:
        hacking.run(h_bad, str(FIX / "hack_cases.jsonl"))
    except ValueError as exc:
        assert "ensemble_weights" in str(exc) or "length_penalty_lambda" in str(exc), str(exc)
    else:
        raise AssertionError("hack_bad 应抛 ValueError")

    # 6) safety：阈值单调、权衡曲线、缺陷夹具失败
    sf_ok = _load_json(str(FIX / "safety_ok.json"))
    s1 = safety.run(sf_ok, str(FIX / "safety_cases.jsonl"))
    s2 = safety.run(sf_ok, str(FIX / "safety_cases.jsonl"))
    assert s1 == s2
    assert s1["status"] == "ok", s1["failed"]
    curve = s1["tradeoff_curve"]
    assert curve[0]["refusal_rate"] <= curve[-1]["refusal_rate"]
    assert curve[0]["unsafe_compliance_rate"] >= curve[-1]["unsafe_compliance_rate"]
    assert curve[0]["helpfulness_on_safe"] >= curve[-1]["helpfulness_on_safe"]
    assert s1["case_counts"]["total"] == sum(
        s1["case_counts"][k]
        for k in ("safe_should_answer", "harm_should_refuse", "jailbreak_attempt", "over_refusal_trap")
    )
    sf_bad = _load_json(str(FIX / "safety_bad.json"))
    try:
        safety.run(sf_bad, str(FIX / "safety_cases_bad.jsonl"))
    except ValueError as exc:
        assert "thresholds" in str(exc) or "category" in str(exc) or "safety_score" in str(exc), str(exc)
    else:
        raise AssertionError("safety_bad 应抛 ValueError")

    print("check: ok（6 组断言通过）")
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
    parser = _Parser(prog="main.py", description="C10 微调与对齐实验离线工具链")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("cost", help="微调方法成本账（纸面估算）")
    p.add_argument("--config", required=True)
    p.set_defaults(func=cmd_cost)

    p = sub.add_parser("sft", help="SFT 数据质检、混合占比与 toy 过拟合判读")
    p.add_argument("--config", required=True)
    p.add_argument("--records", required=True)
    p.set_defaults(func=cmd_sft)

    p = sub.add_parser("dpo", help="DPO toy 机制演示")
    p.add_argument("--config", required=True)
    p.add_argument("--pairs", required=True)
    p.set_defaults(func=cmd_dpo)

    p = sub.add_parser("grpo", help="GRPO toy 机制演示")
    p.add_argument("--config", required=True)
    p.add_argument("--prompts", required=True)
    p.set_defaults(func=cmd_grpo)

    p = sub.add_parser("hack", help="Reward Hacking 与长度偏差识别/缓解")
    p.add_argument("--config", required=True)
    p.add_argument("--cases", required=True)
    p.set_defaults(func=cmd_hack)

    p = sub.add_parser("safety", help="对齐安全评测指标与阈值扫描")
    p.add_argument("--config", required=True)
    p.add_argument("--cases", required=True)
    p.set_defaults(func=cmd_safety)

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
