"""A10 离线 pytest：路由、预算、精确缓存、语义缓存、批处理、成本账与延迟。

全部为构造夹具与教学桩；不调用真实模型、外部 API、云缓存或向量库。
"""

from __future__ import annotations

import json

import pytest

import batch
import cache
import ledger
import router
import semantic_cache
import token_budget
from check_cost_latency import BASE_DIR


def _load(name: str):
    return json.loads((BASE_DIR / "fixtures" / name).read_text(encoding="utf-8"))


@pytest.fixture()
def route_table():
    return router.load_route_table(BASE_DIR / "fixtures" / "route_table.json")


# ---------- 路由 ----------


def test_choose_route_hits_rules_in_order(route_table) -> None:
    requests = {item["request_id"]: item for item in _load("requests.json")["requests"]}
    assert router.choose_route(requests["Q001"], route_table).rule_id == "default"
    assert router.choose_route(requests["Q001"], route_table).tier == "standard"
    assert router.choose_route(requests["Q002"], route_table).rule_id == "summarize"
    assert router.choose_route(requests["Q003"], route_table).rule_id == "extract"
    assert router.choose_route(requests["Q004"], route_table).rule_id == "risk-high"
    assert router.choose_route(requests["Q004"], route_table).tier == "strong"
    assert router.choose_route(requests["Q005"], route_table).rule_id == "long-input"
    assert router.choose_route(requests["Q006"], route_table).rule_id == "long-input"
    assert router.choose_route(requests["Q007"], route_table).rule_id == "tenant-premium"
    assert router.choose_route(requests["Q007"], route_table).tier == "strong"


def test_route_table_rejects_invalid_tier_and_missing_fallback() -> None:
    table = _load("route_table.json")
    table["rules"][0]["tier"] = "gpt-4o-mini"
    with pytest.raises(router.RouteTableError):
        router.validate_route_table(table)
    table = _load("route_table.json")
    table["rules"][0].pop("fallback_tier")
    with pytest.raises(router.RouteTableError):
        router.validate_route_table(table)
    table = _load("route_table.json")
    table["rules"][0]["fallback_tier"] = table["rules"][0]["tier"]
    with pytest.raises(router.RouteTableError):
        router.validate_route_table(table)


def test_execute_route_ok_fallback_and_degraded(route_table) -> None:
    request = {"request_id": "T1", "task": "qa", "risk": "normal", "input_tokens_est": 10}
    decision = router.choose_route(request, route_table)
    assert decision.tier == "standard"

    ok_provider = router.StubProvider()
    ok = router.execute_route(ok_provider, decision, "SP001 成色怎么样？")
    assert ok.status == "ok" and not ok.fallback_used
    assert [call.tier for call in ok_provider.calls] == ["standard"]

    fallback_provider = router.StubProvider(fail_tiers=("standard",))
    fallback = router.execute_route(fallback_provider, decision, "SP001 成色怎么样？")
    assert fallback.status == "ok" and fallback.fallback_used and fallback.tier == "small"
    assert [call.tier for call in fallback_provider.calls] == ["standard", "small"]

    both = router.StubProvider(fail_tiers=("standard", "small"))
    degraded = router.execute_route(both, decision, "SP001 成色怎么样？")
    assert degraded.status == "degraded" and degraded.fallback_used
    assert "primary" in degraded.degraded_reason and "fallback" in degraded.degraded_reason
    assert len(both.calls) == 2  # 最多回退一次，不无限重试


def test_execute_route_timeout_falls_back(route_table) -> None:
    decision = router.choose_route(
        {"request_id": "T2", "task": "qa", "risk": "normal", "input_tokens_est": 10}, route_table
    )
    provider = router.StubProvider(fail_tiers=("standard",), fail_mode="timeout")
    result = router.execute_route(provider, decision, "问题")
    assert result.status == "ok" and result.fallback_used


# ---------- token 预算 ----------


def test_compute_budget_rejects_zero_reserve() -> None:
    with pytest.raises(token_budget.BudgetError):
        token_budget.compute_budget(4096, 0)
    with pytest.raises(token_budget.BudgetError):
        token_budget.compute_budget(512, 512)
    budget = token_budget.compute_budget(4096, 512)
    assert budget.prompt_budget == 3584


def test_estimate_tokens_counts_cjk_and_ascii_words() -> None:
    assert token_budget.estimate_tokens("你是助手。") == 4
    assert token_budget.estimate_tokens("SP001 成色 9 成新") == 6


def test_fit_messages_trims_oldest_pair_and_keeps_pinned() -> None:
    data = _load("requests.json")
    messages = data["conversations"][0]["messages"]
    assert token_budget.pinned_tokens(messages) == 13
    result = token_budget.fit_messages(messages, 13)
    assert result.status == "ok"
    assert [message["role"] for message in result.kept] == ["system", "user"]
    assert result.kept[0]["content"] == "你是助手。"
    assert result.kept[-1]["content"] == "第二轮问题：能便宜吗？"
    assert result.truncated and len(result.dropped) == 2
    assert result.tokens_est == 13


def test_fit_messages_no_trim_when_within_budget() -> None:
    messages = _load("requests.json")["conversations"][0]["messages"]
    result = token_budget.fit_messages(messages, 31)
    assert result.status == "ok" and not result.truncated
    assert [message["role"] for message in result.kept] == [
        "system",
        "user",
        "assistant",
        "user",
    ]


def test_fit_messages_over_budget_never_silently_truncates() -> None:
    messages = _load("requests.json")["conversations"][0]["messages"]
    result = token_budget.fit_messages(messages, 12)
    assert result.status == "over_budget"
    assert result.tokens_est == 13
    assert not result.truncated


def test_fit_messages_requires_current_user_last() -> None:
    single = token_budget.fit_messages([{"role": "user", "content": "当前问题"}], 10)
    assert single.status == "ok" and [m["role"] for m in single.kept] == ["user"]
    with pytest.raises(ValueError):
        token_budget.fit_messages(
            [
                {"role": "user", "content": "旧"},
                {"role": "assistant", "content": "答"},
                {"role": "user", "content": "新"},
                {"role": "assistant", "content": "多出来的"},
            ],
            10,
        )


# ---------- 精确缓存 ----------


def _exact_fields(**overrides):
    fields = {
        "tier": "small",
        "temperature": 0.0,
        "max_output_tokens": 256,
        "system_prompt_version": "sys-v1",
        "prompt": "SP001 成色怎么样？",
        "kb_version": "kb-v1",
        "scope": "tenant:tenant_a",
    }
    fields.update(overrides)
    return fields


def test_exact_cache_basic_hit_and_key_fields() -> None:
    store = cache.ExactCache()
    fields = _exact_fields()
    assert store.put(fields, "构造答案", ttl_seconds=300, at_ms=1000) is True
    hit = store.get(_exact_fields(prompt="  SP001   成色怎么样？ "), at_ms=2000)
    assert hit.hit and hit.reason == "hit" and hit.value == "构造答案"
    assert not store.get(_exact_fields(tier="strong"), at_ms=2000).hit
    assert not store.get(_exact_fields(temperature=0.7), at_ms=2000).hit
    assert not store.get(_exact_fields(kb_version="kb-v2"), at_ms=2000).hit
    assert not store.get(_exact_fields(system_prompt_version="sys-v2"), at_ms=2000).hit


def test_exact_cache_ttl_expiry() -> None:
    store = cache.ExactCache()
    store.put(_exact_fields(), "构造答案", ttl_seconds=300, at_ms=1000)
    assert store.get(_exact_fields(), at_ms=301000).hit is True
    expired = store.get(_exact_fields(), at_ms=301001)
    assert not expired.hit and expired.reason == "ttl_expired"
    assert store.snapshot()["expired"] == 1


def test_exact_cache_scope_isolation_and_no_store() -> None:
    store = cache.ExactCache()
    store.put(_exact_fields(scope="tenant:tenant_a"), "构造答案", ttl_seconds=300, at_ms=1000)
    mismatch = store.get({**_exact_fields(), "lookup_scope": "tenant:tenant_b"}, at_ms=2000)
    assert not mismatch.hit and mismatch.reason == "scope_mismatch"
    assert store.put(_exact_fields(scope="no_store"), "构造", ttl_seconds=300, at_ms=1000) is False
    assert store.snapshot()["rejected_no_store"] == 1
    assert not store.get(_exact_fields(scope="no_store"), at_ms=2000).hit


def test_exact_cache_rejects_bad_key_and_ttl() -> None:
    with pytest.raises(cache.CacheKeyError):
        cache.make_cache_key({"tier": "small", "prompt": "x", "scope": "shared"})
    with pytest.raises(cache.CacheKeyError):
        cache.make_cache_key(_exact_fields(scope="everyone"))
    with pytest.raises(cache.CachePolicyError):
        cache.ExactCache().put(_exact_fields(), "x", ttl_seconds=0, at_ms=0)
    with pytest.raises(cache.CachePolicyError):
        cache.ExactCache(max_entries=0)


def test_exact_cache_eviction_and_fail_open() -> None:
    store = cache.ExactCache(max_entries=2)
    store.put(_exact_fields(prompt="a"), "A", ttl_seconds=300, at_ms=1000)
    store.put(_exact_fields(prompt="b"), "B", ttl_seconds=300, at_ms=2000)
    store.put(_exact_fields(prompt="c"), "C", ttl_seconds=300, at_ms=3000)
    assert store.snapshot()["evicted"] == 1
    assert not store.get(_exact_fields(prompt="a"), at_ms=3000).hit
    assert store.get(_exact_fields(prompt="c"), at_ms=3000).hit

    class DownCache:
        def get(self, fields, *, at_ms):
            raise cache.CacheUnavailableError("construct:cache_down")

    result, error = cache.safe_get(DownCache(), _exact_fields(), at_ms=3000)
    assert not result.hit and result.reason == "cache_error" and "cache_down" in error


# ---------- 语义缓存 ----------


def test_semantic_similarity_and_markers() -> None:
    assert semantic_cache.similarity("SP001 成色怎么样？", "SP001 成色怎么样？") == 1.0
    assert semantic_cache.similarity("SP001 成色怎么样？", "帮我写一首关于秋天的诗。") < 0.2
    assert semantic_cache.extract_entities("SP001 或者 SP003 的成色") == frozenset(
        {"SP001", "SP003"}
    )
    assert semantic_cache.extract_entities("订单 O0001 到哪了") == frozenset({"O0001"})
    assert "今天" in semantic_cache.extract_time_markers("今天营业到几点？")
    assert semantic_cache.negation_polarity("非质量问题") is True
    assert semantic_cache.negation_polarity("质量问题") is False
    assert "满200元" in semantic_cache.extract_condition_markers("满 200 元包邮吗？")


def _entry(prompt="SP001 成色怎么样？", scope="tenant:tenant_a", created=1000, ttl=3600):
    return semantic_cache.SemanticEntry(
        prompt=prompt,
        answer="（构造答案）",
        scope=scope,
        created_at_ms=created,
        ttl_seconds=ttl,
    )


def test_semantic_validate_three_false_hit_types() -> None:
    time_case = semantic_cache.validate_hit(
        _entry("今天营业到几点？"), "明天营业到几点？", now_ms=2000
    )
    assert time_case.reason == "time_sensitive"
    entity_case = semantic_cache.validate_hit(
        _entry("SP001 的成色怎么样？"), "SP003 的成色怎么样？", now_ms=2000
    )
    assert entity_case.reason == "entity_mismatch"
    negation_case = semantic_cache.validate_hit(
        _entry("质量问题 15 天内可以退换吗？"), "非质量问题 15 天内可以退换吗？", now_ms=2000
    )
    assert negation_case.reason == "negation_condition_changed"
    condition_case = semantic_cache.validate_hit(
        _entry("满 200 元包邮吗？"), "满 100 元包邮吗？", now_ms=2000
    )
    assert condition_case.reason == "negation_condition_changed"


def test_semantic_validate_uncertain_and_ttl() -> None:
    uncertain = semantic_cache.validate_hit(
        _entry("SP001 的成色怎么样？"),
        "SP001 或者 SP003 的成色怎么样？",
        now_ms=2000,
    )
    assert not uncertain.ok and uncertain.reason == "uncertain"
    expired = semantic_cache.validate_hit(
        _entry("SP001 成色怎么样？", created=1000, ttl=60), "SP001 成色怎么样？", now_ms=200000
    )
    assert expired.reason == "ttl_expired"
    scoped = semantic_cache.validate_hit(
        _entry(), "SP001 成色怎么样？", now_ms=2000, lookup_scope="tenant:tenant_b"
    )
    assert scoped.reason == "scope_mismatch"


def test_semantic_validate_order_time_before_uncertain() -> None:
    """同一 query 同时含时间词与“或者”时，按正文顺序先报 time_sensitive。"""
    conflict = semantic_cache.validate_hit(
        _entry("今天营业到几点？"), "明天或者后天营业到几点？", now_ms=2000
    )
    assert not conflict.ok and conflict.reason == "time_sensitive"


def test_semantic_cache_lookup_true_hit_and_reject() -> None:
    store = semantic_cache.SemanticCache(similarity_threshold=0.55)
    assert store.add(_entry(created=1000, ttl=3600)) is True
    hit = store.lookup("SP001 成色怎么样？", scope="tenant:tenant_a", now_ms=2000)
    assert hit.hit and hit.reason == "hit" and hit.answer == "（构造答案）"
    assert hit.similarity == 1.0
    miss = store.lookup("帮我写一首关于秋天的诗。", scope="tenant:tenant_a", now_ms=2000)
    assert not miss.hit and miss.reason == "below_threshold"
    other_tenant = store.lookup("SP001 成色怎么样？", scope="tenant:tenant_b", now_ms=2000)
    assert not other_tenant.hit and other_tenant.reason == "below_threshold"


def test_semantic_cache_no_store_not_added() -> None:
    store = semantic_cache.SemanticCache()
    assert store.add(_entry(scope="no_store")) is False
    assert store.stats["rejected_no_store"] == 1
    assert store.lookup("SP001 成色怎么样？", scope="no_store", now_ms=2000).reason == "no_store"


def test_semantic_cache_bad_threshold() -> None:
    with pytest.raises(semantic_cache.SemanticCacheError):
        semantic_cache.SemanticCache(similarity_threshold=0.0)
    with pytest.raises(semantic_cache.SemanticCacheError):
        semantic_cache.SemanticCache(top_k=0)


# ---------- 批处理 ----------


def _jobs():
    data = _load("batch_jobs.json")
    config = batch.BatchConfig(
        max_batch_size=int(data["max_batch_size"]), max_wait_ms=int(data["max_wait_ms"])
    )
    jobs = [
        batch.BatchJob(
            job_id=str(item["job_id"]),
            mode=str(item["mode"]),
            task=str(item["task"]),
            prompt=str(item["prompt"]),
            fail=bool(item.get("fail", False)),
        )
        for item in data["jobs"]
    ]
    return config, jobs


def test_batch_groups_exclude_interactive_and_respect_size() -> None:
    config, jobs = _jobs()
    batches, interactive = batch.group_batches(jobs, config)
    assert [job.job_id for job in interactive] == ["J005"]
    assert [[job.job_id for job in group] for group in batches] == [
        ["J001", "J002", "J003"],
        ["J004", "J006", "J007"],
    ]


def test_batch_partial_failure_isolated_and_retry_bounded() -> None:
    config, jobs = _jobs()
    batches, _ = batch.group_batches(jobs, config)
    result = batch.run_batch(batches[0], config, latency_ms=200)
    assert result.ok_count == 2 and result.fail_count == 1
    assert result.batch_status == "ok"
    by_id = {item.job_id: item for item in result.results}
    assert by_id["J001"].ok and by_id["J001"].attempts == 1
    assert not by_id["J003"].ok and by_id["J003"].attempts == config.max_retries + 1
    assert "construct:J003" in by_id["J003"].error
    assert result.usage_tokens == sum(item.usage_tokens for item in result.results)
    assert result.total_ms == result.processing_ms + result.wait_ms == 700


def test_batch_all_failed_returns_explicit_status() -> None:
    config = batch.BatchConfig(max_batch_size=2, max_wait_ms=500, max_retries=1)
    jobs = [
        batch.BatchJob("F1", "batch", "qa", "构造", fail=True),
        batch.BatchJob("F2", "batch", "qa", "构造", fail=True),
    ]
    result = batch.run_batch(jobs, config, latency_ms=200)
    assert result.ok_count == 0 and result.fail_count == 2
    assert result.batch_status == "failed"
    assert all(not item.ok and item.error for item in result.results)


def test_batch_cache_hit_skips_call_and_empty_batch() -> None:
    config, jobs = _jobs()
    batches, _ = batch.group_batches(jobs, config)
    result = batch.run_batch(batches[1], config, latency_ms=200, cache_hit_ids={"J006"})
    by_id = {item.job_id: item for item in result.results}
    assert by_id["J006"].ok and by_id["J006"].usage_tokens == 0 and by_id["J006"].attempts == 0
    empty = batch.run_batch([], config)
    assert empty.ok_count == 0 and empty.wait_ms == 0 and empty.total_ms == 0
    assert empty.batch_status == "empty"


def test_batch_rejects_unknown_mode_and_bad_config() -> None:
    with pytest.raises(batch.BatchError):
        batch.group_batches([batch.BatchJob("X", "stream", "qa", "hi")], batch.BatchConfig())
    with pytest.raises(batch.BatchError):
        batch.group_batches([], batch.BatchConfig(max_batch_size=0))
    with pytest.raises(batch.BatchError):
        batch.group_batches([], batch.BatchConfig(max_wait_ms=-1))
    with pytest.raises(batch.BatchError):
        batch.group_batches([], batch.BatchConfig(max_retries=-1))


# ---------- 成本核算表与延迟 ----------


def test_ledger_placeholder_null_gives_no_amount() -> None:
    entries = _load("usage_log.json")["entries"]
    pricing = _load("pricing_placeholders.json")
    rows = ledger.build_ledger(entries, pricing)
    assert all(row["amount"] is None for row in rows)
    assert all(row["price_pending"] == ledger.PENDING_PRICE for row in rows)
    totals = ledger.ledger_totals(rows)
    assert totals["pending_price"] is True
    assert totals["total_amount"] is None
    assert totals["saving_amount"] is None
    assert totals["saving_pending_price"] is True
    assert "cache_hit" not in totals["usage_by_stage"]
    assert totals["cache_saved_tokens"] == 52
    assert totals["usage_by_stage"]["input_tokens"] == 880
    assert totals["usage_by_stage"]["output_tokens"] == 398
    assert totals["total_usage"] == 1278
    assert totals["formula"].startswith("cost = input_tokens")


def test_ledger_with_demo_price_computes_amount() -> None:
    entries = _load("usage_log.json")["entries"]
    pricing = {
        **_load("pricing_placeholders.json"),
        "input_per_1m_tokens": 2.0,
        "output_per_1m_tokens": 8.0,
        "cache_hit_per_1m_tokens": 0.5,
    }
    totals = ledger.ledger_totals(ledger.build_ledger(entries, pricing))
    assert totals["pending_price"] is False
    assert totals["total_amount"] == pytest.approx(0.004944, abs=1e-9)
    assert totals["saving_amount"] == pytest.approx(0.000026, abs=1e-9)


def test_ledger_cost_without_cache_price_and_saving_does_not_change_cost() -> None:
    entries = _load("usage_log.json")["entries"]
    base = _load("pricing_placeholders.json")
    without_cache_price = {
        **base,
        "input_per_1m_tokens": 2.0,
        "output_per_1m_tokens": 8.0,
    }
    totals = ledger.ledger_totals(ledger.build_ledger(entries, without_cache_price))
    assert totals["pending_price"] is False
    assert totals["total_amount"] == pytest.approx(0.004944, abs=1e-9)
    assert totals["saving_amount"] is None
    assert totals["saving_pending_price"] is True
    with_cache_price = {**without_cache_price, "cache_hit_per_1m_tokens": 0.5}
    totals2 = ledger.ledger_totals(ledger.build_ledger(entries, with_cache_price))
    assert totals2["total_amount"] == totals["total_amount"]


def test_ledger_marks_shared_and_extra() -> None:
    entries = _load("usage_log.json")["entries"]
    rows = ledger.build_ledger(entries, _load("pricing_placeholders.json"))
    extra_ids = {row["request_id"] for row in rows if row["extra"]}
    shared_ids = {row["request_id"] for row in rows if row["shared"]}
    assert extra_ids == {"R005", "R006"}
    assert "R001" in shared_ids and "R002" in shared_ids


def test_ledger_rejects_bad_pricing() -> None:
    entries = _load("usage_log.json")["entries"]
    pricing = _load("pricing_placeholders.json")
    with pytest.raises(ledger.LedgerError):
        ledger.build_ledger(entries, {**pricing, "unit": "per_token"})
    with pytest.raises(ledger.LedgerError):
        ledger.build_ledger(entries, {**pricing, "input_per_1m_tokens": -1})
    with pytest.raises(ledger.LedgerError):
        ledger.build_ledger(entries, {**pricing, "input_per_1m_tokens": "2.0"})


def test_percentile_matches_recent_rank() -> None:
    samples = _load("latency_samples.json")["samples"]
    summary = ledger.latency_summary([float(value) for value in samples["cache_hit_total_ms"]])
    assert summary["p50_ms"] == 3.0
    assert summary["p95_ms"] == 4.0
    assert ledger.percentile([], 50) == 0.0
    assert ledger.percentile([10.0, 20.0, 30.0], 50) == 20.0
    # 真正最近秩：P50([1,2,3,4]) = 2（与基础册第 51 章 batchlab.percentile 一致）
    assert ledger.percentile([1.0, 2.0, 3.0, 4.0], 50) == 2.0
    assert ledger.percentile([1.0, 2.0, 3.0, 4.0], 95) == 4.0
    with pytest.raises(ledger.LedgerError):
        ledger.percentile([1.0], 101)


def test_latency_comparison_has_saved_and_extra() -> None:
    samples = _load("latency_samples.json")["samples"]
    comparison = ledger.latency_comparison(samples)
    compare = comparison["compare"]
    assert compare["cache_hit_saved_p50_ms"] == pytest.approx(860.0 - 3.0)
    assert compare["cache_hit_saved_p95_ms"] == pytest.approx(2100.0 - 4.0)
    assert compare["batch_extra_p50_ms"] == pytest.approx(1000.0 - 860.0)
    assert compare["fallback_extra_p95_ms"] == pytest.approx(3300.0 - 2100.0)
    assert set(comparison["summaries"]) == set(samples)
