"""C13 复现记录校验器：只检查构造复现记录的字段完整性与逻辑一致，不跑训练、不调模型、不读论文。

这是复现记录的构造校验器，不是模型评测，也不是真实论文复现；
输出 estimated: true、model_kind: "reproduction_record_checker"、not_real_model: true。
校验内容：复现清单（代码版本、数据版本、模型卡、超参、seed、环境、命令、结果记录）、协议
（是否用测试集调参、污染是否检查）、复现等级与证据是否一致、单 seed 不得宣称统计复现、
超容差不得标“已复现”、必须写明未验证项。
业务校验不通过写入 failed（CLI 退 1）；缺字段/类型错误抛 ValueError（CLI 退 2）。
"""

from __future__ import annotations

import math
from typing import Any

ASSUMPTIONS = [
    "复现记录是构造夹具记录，不是真实论文、真实实验或真实模型读数",
    "复现清单沿用 C2《评测体系》的七项口径（代码把“关键超参与 seed”拆成 hyperparams 与 seed，共 8 个顶层字段：code_version/data_version/model_card/hyperparams/seed/environment/command/result_record）",
    "复现等级分四档：bitwise（逐位）、statistical（统计）、trend（趋势）、paper_only（仅结论对照）",
    "容差比较用复现读数均值与原文报告值之差的绝对值；bitwise 要求所有 seed 与原文值完全相等",
    "趋势等级看 claim.trend 的单值方向（higher/lower/same），不做排序检查；排序另按 C2 口径",
    "校验器只检查记录字段与逻辑一致，不验证论文原文，也不替读者判定论文结论真假",
]
UNVERIFIED = [
    "真实论文的原始读数与复现实验（本章不指定论文、不写原文数值、不声称复现成功）",
    "真实训练/评测环境下的逐位复现条件",
]

LEVELS = ("bitwise", "statistical", "trend", "paper_only")
CHECKLIST_FIELDS = (
    "code_version",
    "data_version",
    "model_card",
    "hyperparams",
    "seed",
    "environment",
    "command",
)
RESULT_FIELDS = ("path", "metric_summary")


def _is_nonempty(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    if isinstance(value, (list, dict)):
        return len(value) > 0
    return True


def _validate_structure(cfg: dict[str, Any]) -> None:
    for key in (
        "record_id",
        "reproduction_level",
        "checklist",
        "seeds",
        "protocol",
        "claims",
        "record_declares_reproduced",
        "unverified",
    ):
        if key not in cfg:
            raise ValueError(f"missing key: {key}")
    if not isinstance(cfg["record_id"], str) or not cfg["record_id"]:
        raise ValueError("record_id must be a non-empty string")
    if cfg["reproduction_level"] not in LEVELS:
        raise ValueError(f"reproduction_level must be one of {LEVELS}")
    if not isinstance(cfg["checklist"], dict):
        raise ValueError("checklist must be an object")
    if not isinstance(cfg["seeds"], list):
        raise ValueError("seeds must be a list")
    for s in cfg["seeds"]:
        if isinstance(s, bool) or not isinstance(s, int):
            raise ValueError("every seed must be an int")
    if not isinstance(cfg["protocol"], dict):
        raise ValueError("protocol must be an object")
    if not isinstance(cfg["claims"], list) or len(cfg["claims"]) == 0:
        raise ValueError("claims must be a non-empty list")
    for claim in cfg["claims"]:
        if not isinstance(claim, dict):
            raise ValueError("claim must be an object")
        for key in ("claim_id", "description", "original_value", "reproduced_values", "tolerance"):
            if key not in claim:
                raise ValueError(f"claim missing key: {key}")
        if not isinstance(claim["claim_id"], str) or not claim["claim_id"]:
            raise ValueError("claim_id must be a non-empty string")
        if isinstance(claim["original_value"], bool) or not isinstance(claim["original_value"], (int, float)):
            raise ValueError("original_value must be a number")
        if not isinstance(claim["reproduced_values"], list) or not claim["reproduced_values"]:
            raise ValueError("reproduced_values must be a non-empty list")
        for v in claim["reproduced_values"]:
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError("reproduced_values must contain numbers")
            if not math.isfinite(float(v)):
                raise ValueError("reproduced_values must be finite")
        if isinstance(claim["tolerance"], bool) or not isinstance(claim["tolerance"], (int, float)):
            raise ValueError("tolerance must be a number")
        trend = claim.get("trend")
        if trend is not None and trend not in ("higher", "lower", "same"):
            raise ValueError("claim trend must be one of higher/lower/same")
    if not isinstance(cfg["record_declares_reproduced"], bool):
        raise ValueError("record_declares_reproduced must be a bool")
    if not isinstance(cfg["unverified"], list):
        raise ValueError("unverified must be a list")


def _checklist_errors(checklist: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for field in CHECKLIST_FIELDS:
        if field not in checklist or not _is_nonempty(checklist[field]):
            errors.append(f"missing_checklist:{field}")
    result = checklist.get("result_record")
    if not isinstance(result, dict):
        errors.append("missing_checklist:result_record")
    else:
        for field in RESULT_FIELDS:
            if field not in result or not _is_nonempty(result[field]):
                errors.append(f"missing_checklist:result_record.{field}")
    return errors


def _claim_metrics(claim: dict[str, Any]) -> dict[str, Any]:
    original = float(claim["original_value"])
    values = [float(v) for v in claim["reproduced_values"]]
    mean_val = sum(values) / len(values)
    tolerance = float(claim["tolerance"])
    diff = abs(mean_val - original)
    within = diff <= tolerance + 1e-12
    exact = all(abs(v - original) < 1e-12 for v in values)
    all_same = all(abs(v - values[0]) < 1e-12 for v in values)
    trend_ok = None
    trend = claim.get("trend")
    if trend in ("higher", "lower", "same"):
        if trend == "higher":
            trend_ok = mean_val > original
        elif trend == "lower":
            trend_ok = mean_val < original
        else:
            trend_ok = abs(mean_val - original) <= tolerance + 1e-12
    return {
        "claim_id": claim["claim_id"],
        "description": claim["description"],
        "original_value": original,
        "reproduced_mean": mean_val,
        "reproduced_values": values,
        "seed_count": len(values),
        "tolerance": tolerance,
        "abs_diff": diff,
        "within_tolerance": within,
        "all_seeds_equal_original": exact,
        "all_seeds_identical": all_same,
        "trend_ok": trend_ok,
    }


def run(cfg: dict[str, Any]) -> dict[str, Any]:
    _validate_structure(cfg)
    level = cfg["reproduction_level"]
    failed: list[str] = []
    warnings: list[str] = []
    seeds = cfg["seeds"]
    protocol = cfg["protocol"]

    # 清单完整性（paper_only 无需运行清单）
    if level != "paper_only":
        failed.extend(_checklist_errors(cfg["checklist"]))
        if not seeds:
            failed.append("missing_seeds")
    if len(seeds) == 1 and level == "statistical":
        failed.append("single_seed_claiming_statistical")
    if protocol.get("eval_set_used_for_tuning") is True:
        failed.append("eval_set_used_for_tuning")
    if level != "paper_only" and protocol.get("contamination_checked") is not True:
        failed.append("contamination_not_checked")
    if not _is_nonempty(cfg["unverified"]):
        failed.append("missing_unverified_note")

    claim_rows = []
    for claim in cfg["claims"]:
        row = _claim_metrics(claim)
        if level != "paper_only" and len(claim["reproduced_values"]) != len(seeds):
            failed.append(f"reproduced_values_seed_count_mismatch:{claim['claim_id']}")
        if row["tolerance"] < 0:
            failed.append(f"negative_tolerance:{claim['claim_id']}")
        claim_rows.append(row)

    any_within = any(r["within_tolerance"] for r in claim_rows)
    all_within = all(r["within_tolerance"] for r in claim_rows)
    all_exact = all(r["all_seeds_equal_original"] for r in claim_rows)
    all_trend = (
        all(r["trend_ok"] is True for r in claim_rows) if all(r["trend_ok"] is not None for r in claim_rows) else None
    )

    if cfg["record_declares_reproduced"] and not (all_within or all_exact) and level != "paper_only":
        failed.append("declared_reproduced_but_out_of_tolerance")

    if failed:
        status = "fail"
        repro_status = "incomplete"
    else:
        status = "ok"
        if level == "paper_only":
            repro_status = "paper_only_unverified"
        elif level == "bitwise":
            if all_exact and all(r["all_seeds_identical"] for r in claim_rows):
                repro_status = "reproduced"
            elif all_within and len(seeds) >= 2:
                repro_status = "statistical_only"
                warnings.append("bitwise_not_achieved_falls_back_to_statistical")
            else:
                repro_status = "not_reproduced"
        elif level == "statistical":
            if all_within:
                repro_status = "statistical_only"
            elif all_trend is True:
                repro_status = "trend_only"
            else:
                repro_status = "not_reproduced"
        else:  # trend
            if all_within:
                repro_status = "statistical_only"
            elif all_trend is True:
                repro_status = "trend_only"
            else:
                repro_status = "not_reproduced"

    verified_claims = [r["claim_id"] for r in claim_rows if r["within_tolerance"]]
    unverified_claims = [r["claim_id"] for r in claim_rows if not r["within_tolerance"]]
    return {
        "status": status,
        "failed": failed,
        "warnings": warnings,
        "estimated": True,
        "model_kind": "reproduction_record_checker",
        "not_real_model": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "record_id": cfg["record_id"],
        "reproduction_level": level,
        "reproduction_status": repro_status,
        "record_declares_reproduced": cfg["record_declares_reproduced"],
        "seed_count": len(seeds),
        "checks": {
            "checklist_complete": not any(f.startswith("missing_checklist") for f in failed),
            "has_seeds": bool(seeds),
            "contamination_checked": protocol.get("contamination_checked") is True,
            "eval_set_used_for_tuning": protocol.get("eval_set_used_for_tuning") is True,
            "has_unverified_note": _is_nonempty(cfg["unverified"]),
            "all_claims_within_tolerance": all_within,
            "any_claim_within_tolerance": any_within,
            "all_claims_exact": all_exact,
        },
        "claim_comparison": claim_rows,
        "verified_claims": verified_claims,
        "unverified_claims": unverified_claims,
    }
