"""A10 成本与延迟 CLI：离线检查与各演示（构造示例，不调用真实模型/网络/缓存服务）。

用法：
  python main.py check
  python main.py demo-route
  python main.py demo-budget
  python main.py demo-cache
  python main.py demo-semantic
  python main.py demo-batch
  python main.py demo-ledger

说明：
- 运行时只用 Python 3.12 标准库；不联网、不连接真实模型/网关/缓存/向量库；
- 所有夹具与读数为构造示例，不是真实账单、真实用量或模型评测；
- check_cost_latency.py 是文本/结构 + 小段行为检查，不是模型评测。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from batch import BatchConfig, BatchJob, group_batches, run_batch
from cache import ExactCache
from check_cost_latency import BASE_DIR, run_checks
from ledger import (
    build_ledger,
    cost_example,
    latency_comparison,
    ledger_totals,
)
from router import (
    RouteTableError,
    StubProvider,
    choose_route,
    execute_route,
    load_route_table,
    validate_route_table,
)
from semantic_cache import SemanticCache, SemanticEntry, extract_entities, similarity
from token_budget import (
    BudgetError,
    compute_budget,
    count_messages_tokens,
    fit_messages,
    pinned_tokens,
)


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def cmd_check(args: argparse.Namespace) -> int:
    base_dir = Path(args.base_dir)
    results = run_checks(base_dir)
    failed = 0
    for name, ok, detail in results:
        status = "PASS" if ok else "FAIL"
        if not ok:
            failed += 1
        line = f"[{status}] {name}"
        if detail:
            line += f"：{detail}"
        print(line)
    print(f"check 汇总：{len(results) - failed}/{len(results)} 通过")
    print(
        "A10 check_cost_latency：离线文本/结构 + 小段行为检查（路由/预算/缓存/语义校验/批处理/账本）；"
        "不是真实模型评测，不连接真实网关/云缓存/向量库；读数均为构造示例，详见 RUNS.md。"
    )
    return 0 if failed == 0 else 1


def cmd_demo_route(args: argparse.Namespace) -> int:
    fixtures = Path(args.base_dir) / "fixtures"
    table = load_route_table(fixtures / "route_table.json")
    requests = _load_json(fixtures / "requests.json")["requests"]
    print("== 路由选择（规则表自上而下第一条命中） ==")
    for request in requests:
        decision = choose_route(request, table)
        print(
            f"{decision.request_id} task={request.get('task')} risk={request.get('risk')} "
            f"input_tokens_est={request.get('input_tokens_est')} -> rule={decision.rule_id} "
            f"tier={decision.tier} fallback={decision.fallback_tier} "
            f"max_output={decision.max_output_tokens} timeout_ms={decision.timeout_ms}"
        )
    print("== 主路由成功 ==")
    decision = choose_route(requests[0], table)
    ok_provider = StubProvider()
    ok_result = execute_route(ok_provider, decision, "SP001 成色怎么样？")
    print(
        f"{decision.request_id} status={ok_result.status} tier={ok_result.tier} "
        f"fallback_used={ok_result.fallback_used} text={ok_result.response.text} "
        f"usage_tokens={ok_result.response.usage_tokens} latency_ms={ok_result.response.latency_ms}"
    )
    print("== 主路由失败 -> 回退一次 -> 成功 ==")
    fallback_provider = StubProvider(fail_tiers=("standard",))
    fallback_result = execute_route(fallback_provider, decision, "SP001 成色怎么样？")
    print(
        f"calls={[call.tier for call in fallback_provider.calls]} "
        f"status={fallback_result.status} tier={fallback_result.tier} "
        f"fallback_used={fallback_result.fallback_used} "
        f"text={fallback_result.response.text}"
    )
    print("== 主路由与回退都失败 -> degraded（不无限重试） ==")
    both_fail = StubProvider(fail_tiers=("standard", "small"))
    degraded = execute_route(both_fail, decision, "SP001 成色怎么样？")
    print(
        f"calls={[call.tier for call in both_fail.calls]} status={degraded.status} "
        f"tier={degraded.tier} fallback_used={degraded.fallback_used} "
        f"degraded_reason={degraded.degraded_reason}"
    )
    print("== 规则表校验：去掉 fallback_tier 应被拒绝（构造示例） ==")
    bad_table = json.loads(json.dumps(table))
    bad_table["rules"][0].pop("fallback_tier", None)
    try:
        validate_route_table(bad_table)
        print("unexpected: 非法规则表未被拒绝")
    except RouteTableError as exc:
        print(f"RouteTableError（预期）：{exc}")
    return 0


def cmd_demo_budget(args: argparse.Namespace) -> int:
    fixtures = Path(args.base_dir) / "fixtures"
    data = _load_json(fixtures / "requests.json")
    window = int(data["budget_context_window_est"])
    print("== 预算：prompt_budget = context_window_est - output_reserve ==")
    for reserve in (256, 512, 1024):
        budget = compute_budget(window, reserve)
        print(
            f"window={budget.context_window_est} output_reserve={budget.output_reserve} "
            f"prompt_budget={budget.prompt_budget}"
        )
    try:
        compute_budget(window, 0)
        print("unexpected: output_reserve=0 未被拒绝")
    except BudgetError as exc:
        print(f"BudgetError（预期）：{exc}")
    print("== 估算 token 与 usage 口径分开（构造值） ==")
    for request in data["requests"][:3]:
        print(
            f"{request['request_id']} tokens_est={request['tokens_est']} "
            f"usage_input_tokens={request['usage_input_tokens']} "
            f"usage_output_tokens={request['usage_output_tokens']}"
        )
    print("== 多轮裁剪：保留 system 与当前 user，从最旧轮次丢 ==")
    conversation = data["conversations"][0]
    messages = conversation["messages"]
    print(
        f"{conversation['conversation_id']} all_tokens_est={count_messages_tokens(messages)}"
        f" pinned_tokens={pinned_tokens(messages)}"
    )
    for prompt_budget in (30, 20, 15, 10):
        result = fit_messages(messages, prompt_budget)
        print(
            f"prompt_budget={prompt_budget} status={result.status} tokens_est={result.tokens_est} "
            f"kept_roles={[m['role'] for m in result.kept]} dropped={len(result.dropped)} "
            f"truncated={result.truncated}"
        )
    print("提示：tokens_est 只用于预算；估算不是账单，账单口径看 usage。")
    return 0


def cmd_demo_cache(args: argparse.Namespace) -> int:
    fixtures = Path(args.base_dir) / "fixtures"
    cases = _load_json(fixtures / "cache_cases.json")["cases"]
    print("== 精确缓存：键/TTL/作用域/no_store ==")
    for case in cases:
        cache = ExactCache()
        put = dict(case["put"])
        ttl = int(put.pop("ttl_seconds"))
        at = int(put.pop("at_ms"))
        stored = cache.put(put, f"（构造答案）{case['name']}", ttl_seconds=ttl, at_ms=at)
        get_fields = dict(case["get"])
        get_at = int(get_fields.pop("at_ms"))
        if case["get"].get("lookup_scope") is not None:
            get_fields["lookup_scope"] = case["get"]["lookup_scope"]
        result = cache.get(get_fields, at_ms=get_at)
        print(
            f"{case['name']} stored={stored} expect_stored={case['expect_stored']} "
            f"hit={result.hit} reason={result.reason} expect={case['expect_reason']}"
        )
    cache = ExactCache()
    entry = {
        "tier": "small",
        "temperature": 0.0,
        "max_output_tokens": 256,
        "system_prompt_version": "sys-v1",
        "prompt": "SP001 成色怎么样？",
        "kb_version": "kb-v1",
        "scope": "shared",
    }
    cache.put(entry, "（构造答案）", ttl_seconds=300, at_ms=1767200000000)
    cache.put(
        {**entry, "prompt": "今天营业到几点？", "scope": "no_store"},
        "（构造）",
        ttl_seconds=300,
        at_ms=1767200000000,
    )
    print(f"统计：{cache.snapshot()}")
    print("说明：个性化/鉴权/含 PII 的请求用 no_store，put 直接拒绝，不进共享缓存。")
    return 0


def cmd_demo_semantic(args: argparse.Namespace) -> int:
    fixtures = Path(args.base_dir) / "fixtures"
    cfg = _load_json(fixtures / "semantic_cache_cases.json")
    print("== 语义缓存：只作候选，命中后校验 ==")
    for case in cfg["cases"]:
        cache = SemanticCache(
            similarity_threshold=float(cfg["similarity_threshold"]),
            top_k=int(cfg["top_k"]),
        )
        entry = case["entry"]
        cache.add(
            SemanticEntry(
                prompt=entry["prompt"],
                answer=entry["answer"],
                scope=entry["scope"],
                created_at_ms=int(entry["created_at_ms"]),
                ttl_seconds=int(entry["ttl_seconds"]),
            )
        )
        query = case["query"]
        scope = case.get("lookup_scope", entry["scope"])
        hit = cache.lookup(query, scope=scope, now_ms=int(case["lookup_now_ms"]))
        sim = similarity(query, entry["prompt"])
        print(
            f"{case['name']} label={case['label']} sim={sim} hit={hit.hit} "
            f"reason={hit.reason} expect_hit={case['expect_hit']} "
            f"expect_reason={case['expect_reason']} entities={sorted(extract_entities(query))}"
        )
    print("== 三类误命中被拒后的处理：按未命中回源路由，记录拒绝原因 ==")
    print(
        "时间敏感：time_sensitive；实体敏感：entity_mismatch；"
        "否定/条件变化：negation_condition_changed；歧义：uncertain"
    )
    print("说明：每个用例用独立的语义缓存实例，避免构造条目互相干扰。")
    return 0


def cmd_demo_batch(args: argparse.Namespace) -> int:
    fixtures = Path(args.base_dir) / "fixtures"
    data = _load_json(fixtures / "batch_jobs.json")
    config = BatchConfig(
        max_batch_size=int(data["max_batch_size"]),
        max_wait_ms=int(data["max_wait_ms"]),
    )
    jobs = [
        BatchJob(
            job_id=str(item["job_id"]),
            mode=str(item["mode"]),
            task=str(item["task"]),
            prompt=str(item["prompt"]),
            fail=bool(item.get("fail", False)),
        )
        for item in data["jobs"]
    ]
    batches, interactive = group_batches(jobs, config)
    print("== 批处理：可批/不可批、部分失败隔离、用量汇总 ==")
    print(f"interactive_not_batched={[job.job_id for job in interactive]}")
    for index, batch in enumerate(batches, start=1):
        result = run_batch(batch, config, latency_ms=200, cache_hit_ids={"J006"})
        print(
            f"batch#{index} jobs={[job.job_id for job in batch]} status={result.batch_status} "
            f"ok={result.ok_count} "
            f"fail={result.fail_count} usage_tokens={result.usage_tokens} "
            f"processing_ms={result.processing_ms} wait_ms={result.wait_ms} "
            f"total_ms={result.total_ms}"
        )
        for item in result.results:
            print(
                f"  {item.job_id} ok={item.ok} attempts={item.attempts} "
                f"usage={item.usage_tokens} latency_ms={item.latency_ms} error={item.error or '-'}"
            )
    print("注意：批处理有排队等待（max_wait_ms），P95 可能明显高于单发；交互请求不排队等批。")
    return 0


def cmd_demo_ledger(args: argparse.Namespace) -> int:
    fixtures = Path(args.base_dir) / "fixtures"
    usage = _load_json(fixtures / "usage_log.json")["entries"]
    pricing = _load_json(fixtures / "pricing_placeholders.json")
    samples = _load_json(fixtures / "latency_samples.json")["samples"]
    rows = build_ledger(usage, pricing)
    totals = ledger_totals(rows)
    print("== 成本核算表（单价占位为 null，不编造金额） ==")
    for row in rows[:6]:
        print(
            f"stage={row['stage']} req={row['request_id']} usage={row['usage']} "
            f"unit_price={row['unit_price']} amount={row['amount']} "
            f"price_pending={row['price_pending']} basis={row['basis']} "
            f"shared={row['shared']} extra={row['extra']} note={row['note'] or '-'}"
        )
    print(f"totals={json.dumps(totals, ensure_ascii=False)}")
    print("== 填示例单价算一次（仅演示，示例单价不是报价） ==")
    demo_pricing = dict(pricing)
    demo_pricing["input_per_1m_tokens"] = 2.0
    demo_pricing["output_per_1m_tokens"] = 8.0
    demo_totals = ledger_totals(build_ledger(usage, demo_pricing))
    print(
        f"cost_only demo_total_amount={demo_totals['total_amount']} "
        f"pending_price={demo_totals['pending_price']} "
        f"usage_by_stage={demo_totals['usage_by_stage']} "
        f"cache_saved_tokens={demo_totals['cache_saved_tokens']} "
        f"saving_amount={demo_totals['saving_amount']} "
        f"saving_pending_price={demo_totals['saving_pending_price']}"
    )
    print("说明：成本合计只含 input/output 计费行；cache_hit 是节省行，单列，不相加。")
    saving_pricing = dict(demo_pricing)
    saving_pricing["cache_hit_per_1m_tokens"] = 0.5
    saving_totals = ledger_totals(build_ledger(usage, saving_pricing))
    print(
        f"with_saving_price total_amount={saving_totals['total_amount']} "
        f"saving_amount={saving_totals['saving_amount']} "
        f"pending_price={saving_totals['pending_price']}"
    )
    print("== 延迟读数：最近秩分位数 P50/P95（构造样本，不可跨机比较） ==")
    comparison = latency_comparison(samples)
    for name, summary in comparison["summaries"].items():
        print(
            f"{name} p50_ms={summary['p50_ms']} p95_ms={summary['p95_ms']} "
            f"n={int(summary['count'])}"
        )
    print(f"compare={json.dumps(comparison['compare'], ensure_ascii=False)}")
    example = cost_example(usage, pricing)
    print(f"cost_example rows={example['rows']} pending_price={example['totals']['pending_price']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A10 成本与延迟离线演示")
    parser.add_argument("--base-dir", default=str(BASE_DIR), help="a10 目录")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="离线检查")
    sub.add_parser("demo-route", help="模型路由与回退")
    sub.add_parser("demo-budget", help="token 预算与裁剪")
    sub.add_parser("demo-cache", help="精确缓存")
    sub.add_parser("demo-semantic", help="语义缓存与命中后校验")
    sub.add_parser("demo-batch", help="批处理与部分失败")
    sub.add_parser("demo-ledger", help="成本核算表与延迟")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handlers = {
        "check": cmd_check,
        "demo-route": cmd_demo_route,
        "demo-budget": cmd_demo_budget,
        "demo-cache": cmd_demo_cache,
        "demo-semantic": cmd_demo_semantic,
        "demo-batch": cmd_demo_batch,
        "demo-ledger": cmd_demo_ledger,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
