"""A10 成本核算表与延迟读数：先口径，后单价；P50/P95 最近秩分位数。

口径：
- 单价占位全为 null，不写死任何价格与模型名；金额在单价为 null 时写“待填单价”，只给公式；
- 成本只统计 input/output 计费 token；`cache_hit` 行是**节省行**（被挡掉的 token），
  不进入成本合计与计费用量；`cache_hit_per_1m_tokens` 是节省单价，只估“省了多少钱”，
  与成本单列，绝不相加；
- 成本公式：input_tokens / 1_000_000 × input_per_1m_tokens
  + output_tokens / 1_000_000 × output_per_1m_tokens；
- 节省公式：cache_saved_tokens / 1_000_000 × cache_hit_per_1m_tokens；
- 成本合计只要求计费行单价已填；节省单价留空只让 saving_amount 为 None；
- 延迟用最近秩分位数（`ceil(pct/100 × n) − 1`，与基础册第 51 章 batchlab.percentile 同口径；
  A2 bench.py 用 `round(pct/100 × (n - 1))`，样本量不同结果会不同，不称两者同口径）；
- 延迟对比：缓存命中与未命中、单发与批处理、回退与未命中。
"""

from __future__ import annotations

import math
from typing import Any

LEDGER_COLUMNS = (
    "stage",
    "usage",
    "unit",
    "unit_price",
    "amount",
    "basis",
    "shared",
    "extra",
    "note",
)
PENDING_PRICE = "待填单价"
SAVING_STAGE = "cache_hit"


class LedgerError(ValueError):
    """成本账参数非法（如单价为负或字段不全）。"""


def percentile(values: list[float], pct: float) -> float:
    """最近秩分位数（ceil(pct/100 × n) − 1，与基础册第 51 章同口径）；空列表返回 0.0。"""
    if not values:
        return 0.0
    if not 0.0 <= pct <= 100.0:
        raise LedgerError("pct 必须在 0–100 之间")
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100.0 * len(ordered)))
    return round(float(ordered[min(rank, len(ordered)) - 1]), 2)


def latency_summary(samples: list[float]) -> dict[str, float]:
    return {
        "count": float(len(samples)),
        "p50_ms": percentile(samples, 50),
        "p95_ms": percentile(samples, 95),
    }


def latency_comparison(samples: dict[str, list[float]]) -> dict[str, Any]:
    """逐键 P50/P95，并对比：命中比未命中省多少、批处理/回退比未命中多多少。"""
    summaries = {
        name: latency_summary([float(v) for v in values]) for name, values in samples.items()
    }
    compare: dict[str, float] = {}
    miss = summaries.get("cache_miss_total_ms")
    if miss is not None:
        hit = summaries.get("cache_hit_total_ms")
        if hit is not None:
            compare["cache_hit_saved_p50_ms"] = round(miss["p50_ms"] - hit["p50_ms"], 2)
            compare["cache_hit_saved_p95_ms"] = round(miss["p95_ms"] - hit["p95_ms"], 2)
        for label, key in (("batch", "batch_total_ms"), ("fallback", "fallback_total_ms")):
            other = summaries.get(key)
            if other is None:
                continue
            compare[f"{label}_extra_p50_ms"] = round(other["p50_ms"] - miss["p50_ms"], 2)
            compare[f"{label}_extra_p95_ms"] = round(other["p95_ms"] - miss["p95_ms"], 2)
    return {"summaries": summaries, "compare": compare}


def validate_pricing(pricing: dict[str, Any]) -> None:
    if not isinstance(pricing, dict):
        raise LedgerError("pricing 必须是对象")
    if pricing.get("unit") != "per_1m_tokens":
        raise LedgerError("单价占位口径必须是 per_1m_tokens（与基础册第 51 章一致）")
    for key in ("input_per_1m_tokens", "output_per_1m_tokens", "cache_hit_per_1m_tokens"):
        value = pricing.get(key)
        if value is None:
            continue
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
            raise LedgerError(f"{key} 只能是 null 或非负数字")


def _price(pricing: dict[str, Any], key: str) -> float | None:
    value = pricing.get(key)
    return None if value is None else float(value)


def line_cost(tokens: int, price_per_1m: float | None) -> tuple[str | None, str | None]:
    """返回 (金额或 None, 待填原因)。单价为 null 时不算金额，不编造价格。"""
    if tokens < 0:
        raise LedgerError("tokens 不能为负")
    if price_per_1m is None:
        return None, PENDING_PRICE
    return round(tokens / 1_000_000 * price_per_1m, 6), None


def build_ledger(entries: list[dict[str, Any]], pricing: dict[str, Any]) -> list[dict[str, Any]]:
    """按用量日志生成成本核算表：计费行（input/output）与节省行（cache_hit）分开。"""
    validate_pricing(pricing)
    input_price = _price(pricing, "input_per_1m_tokens")
    output_price = _price(pricing, "output_per_1m_tokens")
    cache_price = _price(pricing, "cache_hit_per_1m_tokens")
    rows: list[dict[str, Any]] = []
    for entry in entries:
        request_id = str(entry.get("request_id", "?"))
        input_tokens = int(entry.get("input_tokens", 0))
        output_tokens = int(entry.get("output_tokens", 0))
        cache_hit = bool(entry.get("cache_hit", False))
        fallback_used = bool(entry.get("fallback_used", False))
        batch = bool(entry.get("batch", False))
        if cache_hit:
            avoided_in = int(entry.get("avoided_input_tokens", 0))
            avoided_out = int(entry.get("avoided_output_tokens", 0))
            saved = avoided_in + avoided_out
            saving = line_cost(saved, cache_price)
            rows.append(
                {
                    "stage": SAVING_STAGE,
                    "request_id": request_id,
                    "usage": saved,
                    "unit": "tokens",
                    "unit_price": pricing.get("cache_hit_per_1m_tokens"),
                    "amount": saving[0],
                    "price_pending": saving[1],
                    "basis": "measured_construct",
                    "shared": True,
                    "extra": False,
                    "note": (
                        f"节省行（不计入成本）：命中缓存省下 {avoided_in} 输入 + "
                        f"{avoided_out} 输出 token"
                    ),
                }
            )
            continue
        input_amount = line_cost(input_tokens, input_price)
        output_amount = line_cost(output_tokens, output_price)
        rows.append(
            {
                "stage": "input_tokens",
                "request_id": request_id,
                "usage": input_tokens,
                "unit": "tokens",
                "unit_price": pricing.get("input_per_1m_tokens"),
                "amount": input_amount[0],
                "price_pending": input_amount[1],
                "basis": "measured_construct",
                "shared": not fallback_used and not batch,
                "extra": fallback_used or batch,
                "note": "回退路径" if fallback_used else ("批处理" if batch else ""),
            }
        )
        rows.append(
            {
                "stage": "output_tokens",
                "request_id": request_id,
                "usage": output_tokens,
                "unit": "tokens",
                "unit_price": pricing.get("output_per_1m_tokens"),
                "amount": output_amount[0],
                "price_pending": output_amount[1],
                "basis": "measured_construct",
                "shared": not fallback_used and not batch,
                "extra": fallback_used or batch,
                "note": "回退路径" if fallback_used else ("批处理" if batch else ""),
            }
        )
    return rows


def ledger_totals(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """汇总：成本合计只看计费行；节省行单列（saved tokens 与 saving_amount）。"""
    cost_rows = [row for row in rows if row["stage"] != SAVING_STAGE]
    saving_rows = [row for row in rows if row["stage"] == SAVING_STAGE]
    usage_by_stage: dict[str, int] = {}
    for row in cost_rows:
        stage = str(row["stage"])
        usage_by_stage[stage] = usage_by_stage.get(stage, 0) + int(row["usage"])
    cache_saved_tokens = sum(int(row["usage"]) for row in saving_rows)
    cost_pending = any(row.get("price_pending") == PENDING_PRICE for row in cost_rows)
    saving_pending = any(row.get("price_pending") == PENDING_PRICE for row in saving_rows)
    if cost_pending:
        total_amount: float | None = None
    else:
        amounts = [float(row["amount"]) for row in cost_rows if row["amount"] is not None]
        total_amount = round(sum(amounts), 6)
    if saving_pending or not saving_rows:
        saving_amount: float | None = None
    else:
        saving_amount = round(sum(float(row["amount"]) for row in saving_rows), 6)
    return {
        "currency": "CNY",
        "usage_by_stage": usage_by_stage,
        "total_usage": sum(usage_by_stage.values()),
        "cache_saved_tokens": cache_saved_tokens,
        "total_amount": total_amount,
        "pending_price": cost_pending,
        "saving_amount": saving_amount,
        "saving_pending_price": saving_pending,
        "formula": (
            "cost = input_tokens / 1_000_000 × input_per_1m_tokens "
            "+ output_tokens / 1_000_000 × output_per_1m_tokens; "
            "saving = cache_saved_tokens / 1_000_000 × cache_hit_per_1m_tokens (单列，不计入 cost)"
        ),
    }


def cost_example(entries: list[dict[str, Any]], pricing: dict[str, Any]) -> dict[str, Any]:
    """占位单价为空时只给公式与用量；不写死价格。"""
    rows = build_ledger(entries, pricing)
    return {"rows": len(rows), "totals": ledger_totals(rows)}
