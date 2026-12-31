"""A2 本机延迟、吞吐与成本公式算例（CPU-only、离线；读数依赖本机，不跨机器比较）。

成本单价放在 config.json 的 `cost_placeholders`（null 占位），不写死厂商价格；
本机无 LLM/API，LLM 调用成本不能实测，只给公式与估算口径。
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from pipeline import BuiltIndex, Config, ask


@dataclass
class BenchReport:
    repeats: int
    latency_ms: dict[str, float]
    throughput_qps: float
    cost_formula: str
    cost_example: dict[str, object]


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(pct / 100.0 * (len(ordered) - 1)))))
    return ordered[index]


def run_bench(
    built: BuiltIndex,
    queries: list[str],
    *,
    repeats: int = 3,
    warmup: int = 1,
) -> BenchReport:
    """对一组查询重复计时，给出检索/重排/回答的 P50、P95 与单进程吞吐。"""
    for _ in range(warmup):
        for query in queries:
            ask(built, query)
    samples: dict[str, list[float]] = {"total": [], "retrieve": [], "rerank": [], "answer": []}
    start_all = time.perf_counter()
    for _ in range(repeats):
        for query in queries:
            t0 = time.perf_counter()
            result = ask(built, query)
            total = (time.perf_counter() - t0) * 1000
            samples["total"].append(total)
            samples["retrieve"].append(result.timings_ms.get("retrieve", 0.0))
            samples["rerank"].append(result.timings_ms.get("rerank", 0.0))
            samples["answer"].append(
                max(
                    0.0,
                    total
                    - result.timings_ms.get("retrieve", 0.0)
                    - result.timings_ms.get("rerank", 0.0),
                )
            )
    elapsed = time.perf_counter() - start_all
    count = repeats * max(1, len(queries))
    latency: dict[str, float] = {}
    for key, values in samples.items():
        latency[f"{key}_p50_ms"] = round(_percentile(values, 50), 2)
        latency[f"{key}_p95_ms"] = round(_percentile(values, 95), 2)
    return BenchReport(
        repeats=repeats,
        latency_ms=latency,
        throughput_qps=round(count / elapsed if elapsed > 0 else 0.0, 2),
        cost_formula="一次查询成本 = 检索/重排（本机耗时，计价占位） + LLM 输入 tokens/1000 × query_llm_input_per_1k_tokens + LLM 输出 tokens/1000 × query_llm_output_per_1k_tokens + 存储月费摊销；总成本 = Σ(每 1k tokens 单价 × tokens/1000)",
        cost_example=cost_example(built.config),
    )


def cost_example(config: Config) -> dict[str, object]:
    """费用占位算例：单价为 null 时只展示公式，不编造价格。"""
    placeholders = config.cost_placeholders
    filled = {key: value for key, value in placeholders.items() if value is not None}
    return {
        "currency": placeholders.get("currency", "CNY"),
        "placeholders_filled": filled,
        "note": "单价占位为空（null），本机无 LLM/API，不实测调用成本；填入单价后按公式估算。",
        "formula": "index_cost = 索引 tokens/1000 × index_embed_per_1k_tokens; query_cost = input_tokens/1000 × query_llm_input_per_1k_tokens + output_tokens/1000 × query_llm_output_per_1k_tokens",
    }
