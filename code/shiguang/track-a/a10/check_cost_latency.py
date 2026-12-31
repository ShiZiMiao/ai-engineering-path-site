"""A10 成本与延迟离线检查（Python 标准库，文本/结构 + 小段行为检查）。

说明：这是离线检查，不是模型评测，也不连接真实模型/网关/缓存/向量库；
它检查：文件齐全、路由规则与回退（含行为调用）、token 预算与裁剪（含行为调用）、
精确缓存键/TTL/隔离（含行为调用）、语义缓存三类误命中（含行为调用与夹具期望）、
批处理部分失败隔离（含行为调用）、成本核算表单价占位为 null 与分位数、
无真实模型名/价格/网络调用、清单与文档口径。
"""

from __future__ import annotations

import importlib
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

BASE_DIR = Path(__file__).resolve().parent

REQUIRED_FILES = (
    "router.py",
    "token_budget.py",
    "cache.py",
    "semantic_cache.py",
    "batch.py",
    "ledger.py",
    "main.py",
    "check_cost_latency.py",
    "fixtures/route_table.json",
    "fixtures/requests.json",
    "fixtures/cache_cases.json",
    "fixtures/semantic_cache_cases.json",
    "fixtures/batch_jobs.json",
    "fixtures/pricing_placeholders.json",
    "fixtures/usage_log.json",
    "fixtures/latency_samples.json",
    "tests/test_a10.py",
    "tests/test_cost_latency.py",
    "README.md",
    "RUNS.md",
    "CHECKLIST.md",
    "DATA_CARD.md",
    "review-record.md",
    "requirements.txt",
    "pyproject.toml",
    ".gitignore",
)

SOURCE_FILES = (
    "router.py",
    "token_budget.py",
    "batch.py",
    "ledger.py",
    "main.py",
)
# 本文件自身含检查用正则字面量，不列入 SOURCE_FILES；缓存模块单独扫描
SOURCE_FILES_EXTRA = ("cache.py", "semantic_cache.py")

MODULE_NAMES = ("router", "token_budget", "cache", "semantic_cache", "batch", "ledger")

FORBIDDEN_MODEL_PATTERN = re.compile(
    r"(?i)\b(gpt-?[0-9][a-z0-9.\-]*|chatgpt|claude|gemini|qwen|llama|mistral|deepseek|anthropic|openai)\b"
)
FORBIDDEN_NETWORK_PATTERN = re.compile(
    r"import\s+(requests|httpx|openai|anthropic|aiohttp)\b"
    r"|from\s+(requests|httpx|openai|anthropic|aiohttp)\b"
    r"|urllib\.request|socket\.(create_connection|socket)|redis\.|from\s+redis\b|import\s+redis\b"
)
FORBIDDEN_PRICE_PATTERN = re.compile(
    r"(?i)(per_1m_tokens|per_1k_tokens|price)\s*[\"']?\s*[:=]\s*[0-9]"
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _exists(base_dir: Path, relative: str) -> bool:
    return (base_dir / relative).is_file()


def _load_json(path: Path) -> Any:
    return json.loads(_read(path))


def _import_modules(base_dir: Path) -> dict[str, ModuleType]:
    """从 base_dir 导入本章模块（临时放到 sys.path 首位，让模块间 import 正常解析）。"""
    for name in MODULE_NAMES:
        sys.modules.pop(name, None)
    sys.path.insert(0, str(base_dir))
    try:
        modules = {name: importlib.import_module(name) for name in MODULE_NAMES}
    finally:
        sys.path.remove(str(base_dir))
    return modules


def check_files(base_dir: Path) -> tuple[bool, str]:
    missing = [name for name in REQUIRED_FILES if not _exists(base_dir, name)]
    if missing:
        return False, "缺少：" + "、".join(missing[:6])
    return True, ""


def check_no_forbidden(base_dir: Path) -> tuple[bool, str]:
    for name in SOURCE_FILES + SOURCE_FILES_EXTRA:
        path = base_dir / name
        if not path.is_file():
            return False, f"缺少 {name}"
        text = _read(path)
        match = FORBIDDEN_MODEL_PATTERN.search(text)
        if match:
            return False, f"{name} 出现疑似真实模型名：{match.group(0)}"
        match = FORBIDDEN_NETWORK_PATTERN.search(text)
        if match:
            return False, f"{name} 出现网络/外部服务调用：{match.group(0)}"
    for rel in (
        "fixtures/route_table.json",
        "fixtures/pricing_placeholders.json",
        "fixtures/usage_log.json",
    ):
        path = base_dir / rel
        if not path.is_file():
            return False, f"缺少 {rel}"
        match = FORBIDDEN_MODEL_PATTERN.search(_read(path))
        if match:
            return False, f"{rel} 出现疑似真实模型名：{match.group(0)}"
    return True, ""


def check_route(base_dir: Path) -> tuple[bool, str]:
    path = base_dir / "fixtures" / "route_table.json"
    if not path.is_file():
        return False, "缺少 fixtures/route_table.json"
    table = _load_json(path)
    modules = _import_modules(base_dir)
    router = modules["router"]
    try:
        router.validate_route_table(table)
    except Exception as exc:  # noqa: BLE001
        return False, f"route_table.json 校验失败：{exc}"
    for rule in table.get("rules", []):
        if not rule.get("fallback_tier"):
            return False, f"规则 {rule.get('id')} 缺少 fallback_tier"
        if rule.get("tier") not in router.LOGICAL_TIERS:
            return False, f"规则 {rule.get('id')} 的 tier 不是逻辑档位"
    requests = _load_json(base_dir / "fixtures" / "requests.json").get("requests", [])
    decisions = [router.choose_route(request, table) for request in requests]
    if not any(decision.tier == "strong" for decision in decisions):
        return False, "路由选择样本中没有任何请求命中 strong"
    if not any(decision.rule_id == "tenant-premium" for decision in decisions):
        return False, "路由选择样本中没有任何请求命中 tenant-premium（租户条件规则）"
    if not any(decision.rule_id == "default" for decision in decisions):
        return False, "路由选择样本中没有任何请求走 default"
    first = decisions[0]
    provider = router.StubProvider(fail_tiers=(first.tier,))
    result = router.execute_route(provider, first, "构造问题")
    if result.status != "ok" or not result.fallback_used or result.tier != first.fallback_tier:
        return False, "主路由失败时未回退到 fallback_tier 一次"
    if [call.tier for call in provider.calls] != [first.tier, first.fallback_tier]:
        return False, "回退调用次数或顺序不对（应为主路由一次 + 回退一次）"
    both_fail = router.StubProvider(fail_tiers=(first.tier, first.fallback_tier))
    degraded = router.execute_route(both_fail, first, "构造问题")
    if degraded.status != "degraded" or not degraded.degraded_reason:
        return False, "主路由与回退都失败时未返回 degraded 与原因"
    if len(both_fail.calls) != 2:
        return False, "失败路径出现超过一次回退（不应无限重试）"
    return True, ""


def check_budget(base_dir: Path) -> tuple[bool, str]:
    modules = _import_modules(base_dir)
    budget = modules["token_budget"]
    data = _load_json(base_dir / "fixtures" / "requests.json")
    window = int(data["budget_context_window_est"])
    try:
        budget.compute_budget(window, 0)
        return False, "output_reserve=0 未被拒绝"
    except budget.BudgetError:
        pass
    computed = budget.compute_budget(window, 512)
    if computed.prompt_budget != window - 512:
        return False, "prompt_budget 不等于窗口减输出预留"
    conversation = data["conversations"][0]
    messages = conversation["messages"]
    pinned = budget.pinned_tokens(messages)
    if pinned != int(conversation["expect_pinned_tokens"]):
        return False, f"pinned_tokens 期望 {conversation['expect_pinned_tokens']}，实际 {pinned}"
    cut = budget.fit_messages(messages, pinned)
    roles = [message["role"] for message in cut.kept]
    if cut.status != "ok" or roles != ["system", "user"]:
        return False, "裁剪未保留 system 与当前 user"
    if cut.kept[-1]["content"] != messages[-1]["content"]:
        return False, "裁剪丢掉了当前 user"
    if not cut.truncated or not cut.dropped:
        return False, "超预算时未标记 truncated 或未记录 dropped"
    tight = budget.fit_messages(messages, pinned - 1)
    if tight.status != "over_budget":
        return False, "连 system + 当前 user 都超预算时未返回 over_budget"
    for request in data.get("requests", []):
        if "tokens_est" not in request or "usage_input_tokens" not in request:
            return False, "requests.json 需把估算 tokens_est 与 usage 分字段"
    return True, ""


def check_exact_cache(base_dir: Path) -> tuple[bool, str]:
    modules = _import_modules(base_dir)
    cache_module = modules["cache"]
    cases = _load_json(base_dir / "fixtures" / "cache_cases.json").get("cases", [])
    if not cases:
        return False, "cache_cases.json 没有用例"
    names = {case["name"] for case in cases}
    for required in ("exact_hit", "ttl_expired", "scope_mismatch", "no_store_personalized"):
        if required not in names:
            return False, f"cache_cases.json 缺少用例 {required}"
    for case in cases:
        cache = cache_module.ExactCache()
        put_fields = dict(case["put"])
        ttl = int(put_fields.pop("ttl_seconds"))
        at_ms = int(put_fields.pop("at_ms"))
        try:
            stored = cache.put(put_fields, "构造答案", ttl_seconds=ttl, at_ms=at_ms)
        except Exception as exc:  # noqa: BLE001
            return False, f"{case['name']} put 失败：{exc}"
        if stored != bool(case["expect_stored"]):
            return False, f"{case['name']} stored 期望 {case['expect_stored']}，实际 {stored}"
        get_fields = dict(case["get"])
        lookup_at = int(get_fields.pop("at_ms"))
        result = cache.get(get_fields, at_ms=lookup_at)
        if result.hit != bool(case["expect_hit"]):
            return False, f"{case['name']} hit 期望 {case['expect_hit']}，实际 {result.hit}"
        if result.reason != case["expect_reason"]:
            return (
                False,
                f"{case['name']} reason 期望 {case['expect_reason']}，实际 {result.reason}",
            )
    required_key_fields = {
        "tier",
        "temperature",
        "max_output_tokens",
        "system_prompt_version",
        "prompt",
        "kb_version",
        "scope",
    }
    if set(cache_module.KEY_FIELDS) != required_key_fields:
        return False, f"缓存键字段不完整：{sorted(cache_module.KEY_FIELDS)}"
    try:
        cache_module.make_cache_key({"tier": "small", "prompt": "x", "scope": "shared"})
        return False, "缓存键缺字段时未报错"
    except cache_module.CacheKeyError:
        pass
    try:
        cache_module.ExactCache().put(
            {
                "tier": "small",
                "temperature": 0.0,
                "max_output_tokens": 256,
                "system_prompt_version": "sys-v1",
                "prompt": "x",
                "kb_version": "kb-v1",
                "scope": "shared",
            },
            "构造答案",
            ttl_seconds=0,
            at_ms=0,
        )
        return False, "ttl_seconds=0 未被拒绝"
    except cache_module.CachePolicyError:
        pass
    cache = cache_module.ExactCache()
    fields = {
        "tier": "small",
        "temperature": 0.0,
        "max_output_tokens": 256,
        "system_prompt_version": "sys-v1",
        "prompt": "SP001 成色怎么样？",
        "kb_version": "kb-v1",
        "scope": "tenant:tenant_a",
    }
    cache.put(fields, "构造答案", ttl_seconds=300, at_ms=1000)
    other_scope = {**fields, "lookup_scope": "tenant:tenant_b"}
    mismatch = cache.get(other_scope, at_ms=2000)
    if mismatch.hit or mismatch.reason != "scope_mismatch":
        return False, "跨租户读取未按 scope_mismatch 拒绝"
    safe_cache = cache_module.ExactCache()

    def _down(_fields: Any, *, at_ms: int) -> Any:
        raise cache_module.CacheUnavailableError("construct:cache_down")

    safe_cache.get = _down  # type: ignore[method-assign]
    result, error = cache_module.safe_get(safe_cache, fields, at_ms=2000)
    if result.hit or result.reason != "cache_error" or not error:
        return False, "缓存不可用时未按 fail-open 返回 cache_error"
    return True, ""


def check_semantic_cache(base_dir: Path) -> tuple[bool, str]:
    modules = _import_modules(base_dir)
    semantic = modules["semantic_cache"]
    cfg = _load_json(base_dir / "fixtures" / "semantic_cache_cases.json")
    cases = cfg.get("cases", [])
    if not cases:
        return False, "semantic_cache_cases.json 没有用例"
    labels = {case.get("label") for case in cases}
    for required in (
        "true_hit",
        "time_sensitive",
        "entity_sensitive",
        "negation_condition_change",
        "uncertain",
    ):
        if required not in labels:
            return False, f"semantic_cache_cases.json 缺少标签 {required}"
    for case in cases:
        cache = semantic.SemanticCache(
            similarity_threshold=float(cfg["similarity_threshold"]),
            top_k=int(cfg["top_k"]),
        )
        entry = case["entry"]
        added = cache.add(
            semantic.SemanticEntry(
                prompt=entry["prompt"],
                answer=entry["answer"],
                scope=entry["scope"],
                created_at_ms=int(entry["created_at_ms"]),
                ttl_seconds=int(entry["ttl_seconds"]),
            )
        )
        if not added:
            return False, f"{case['name']} 条目未写入语义缓存"
        lookup_scope = case.get("lookup_scope", entry["scope"])
        hit = cache.lookup(case["query"], scope=lookup_scope, now_ms=int(case["lookup_now_ms"]))
        if hit.hit != bool(case["expect_hit"]):
            return (
                False,
                f"{case['name']} hit 期望 {case['expect_hit']}，实际 {hit.hit}（{hit.reason}）",
            )
        if hit.reason != case["expect_reason"]:
            return False, f"{case['name']} reason 期望 {case['expect_reason']}，实际 {hit.reason}"
    no_store_cache = semantic.SemanticCache()
    stored = no_store_cache.add(
        semantic.SemanticEntry(
            prompt="我的登录令牌还能用多久？",
            answer="构造答案",
            scope="no_store",
            created_at_ms=1000,
            ttl_seconds=300,
        )
    )
    if stored:
        return False, "no_store 条目不应写入语义缓存"
    result = semantic.validate_hit(
        semantic.SemanticEntry(
            prompt="SP001 的成色怎么样？",
            answer="构造答案",
            scope="tenant:tenant_a",
            created_at_ms=1000,
            ttl_seconds=300,
        ),
        "SP001 或者 SP003 的成色怎么样？",
        now_ms=2000,
        lookup_scope="tenant:tenant_a",
    )
    if result.ok or result.reason != "uncertain":
        return False, "校验不确定时未按 uncertain 拒绝"
    order = semantic.validate_hit(
        semantic.SemanticEntry(
            prompt="今天营业到几点？",
            answer="构造答案",
            scope="tenant:tenant_a",
            created_at_ms=1000,
            ttl_seconds=300,
        ),
        "明天或者后天营业到几点？",
        now_ms=2000,
        lookup_scope="tenant:tenant_a",
    )
    if order.ok or order.reason != "time_sensitive":
        return False, f"校验顺序应为时间先于不确定，实际 {order.reason}"
    return True, ""


def check_batch(base_dir: Path) -> tuple[bool, str]:
    modules = _import_modules(base_dir)
    batch = modules["batch"]
    data = _load_json(base_dir / "fixtures" / "batch_jobs.json")
    config = batch.BatchConfig(
        max_batch_size=int(data["max_batch_size"]),
        max_wait_ms=int(data["max_wait_ms"]),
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
    batches, interactive = batch.group_batches(jobs, config)
    if not interactive:
        return False, "batch_jobs.json 需包含交互请求样本以验证不进批"
    if any(job.mode == "interactive" for group in batches for job in group):
        return False, "交互请求不应进入批队列"
    if any(len(group) > config.max_batch_size for group in batches):
        return False, "批大小超过 max_batch_size"
    first = batches[0]
    result = batch.run_batch(first, config, latency_ms=200)
    if result.ok_count + result.fail_count != len(first):
        return False, "批结果计数与任务数不一致"
    failed = [item for item in result.results if not item.ok]
    if not failed:
        return False, "首批需包含失败项以验证部分失败隔离"
    for item in failed:
        if item.attempts != config.max_retries + 1:
            return False, "失败项重试次数应被 max_retries 限制"
        if not item.error:
            return False, "失败项缺少错误说明"
    if result.usage_tokens <= 0:
        return False, "批处理未汇总用量"
    if result.total_ms != result.processing_ms + result.wait_ms:
        return False, "批总延迟应为等待 + 处理"
    if result.batch_status != "ok":
        return False, f"含成功项的批应标 batch_status=ok，实际 {result.batch_status}"
    all_failed = batch.run_batch(
        [
            batch.BatchJob("F1", "batch", "qa", "构造", fail=True),
            batch.BatchJob("F2", "batch", "qa", "构造", fail=True),
        ],
        config,
        latency_ms=200,
    )
    if all_failed.ok_count != 0 or all_failed.batch_status != "failed":
        return False, "整批全失败时应标 batch_status=failed 且 ok_count=0"
    if not all(item.error for item in all_failed.results):
        return False, "整批全失败时每项应保留 error 明细"
    empty = batch.run_batch([], config)
    if empty.batch_status != "empty":
        return False, "空批应标 batch_status=empty"
    try:
        batch.run_batch(first, batch.BatchConfig(max_batch_size=0))
        return False, "max_batch_size=0 未被拒绝"
    except batch.BatchError:
        pass
    return True, ""


def check_ledger(base_dir: Path) -> tuple[bool, str]:
    modules = _import_modules(base_dir)
    ledger = modules["ledger"]
    pricing = _load_json(base_dir / "fixtures" / "pricing_placeholders.json")
    if pricing.get("unit") != "per_1m_tokens":
        return False, "单价占位口径应为 per_1m_tokens"
    for key in ("input_per_1m_tokens", "output_per_1m_tokens", "cache_hit_per_1m_tokens"):
        if pricing.get(key) is not None:
            return False, f"{key} 必须是 null 占位（不写死单价）"
    if FORBIDDEN_PRICE_PATTERN.search(_read(base_dir / "fixtures" / "pricing_placeholders.json")):
        return False, "pricing_placeholders.json 出现写死的价格数字"
    entries = _load_json(base_dir / "fixtures" / "usage_log.json").get("entries", [])
    rows = ledger.build_ledger(entries, pricing)
    if not rows:
        return False, "成本核算表为空"
    for column in ledger.LEDGER_COLUMNS:
        if column not in rows[0]:
            return False, f"成本核算表缺少列 {column}"
    if any(row["amount"] is not None for row in rows):
        return False, "单价为 null 时不应算出金额"
    totals = ledger.ledger_totals(rows)
    if not totals["pending_price"] or totals["total_amount"] is not None:
        return False, "单价为 null 时合计应标待填单价且不给金额"
    if not any(row["stage"] == "cache_hit" and row["usage"] > 0 for row in rows):
        return False, "成本核算表缺少缓存节省用量行"
    if not any(row["extra"] for row in rows):
        return False, "成本核算表缺少额外成本（回退/批处理）标记"
    if "cache_hit" in totals["usage_by_stage"]:
        return False, "成本 usage_by_stage 不应混入 cache_hit 节省行"
    if totals.get("cache_saved_tokens") != 52:
        return False, f"cache_saved_tokens 期望 52，实际 {totals.get('cache_saved_tokens')}"
    demo_pricing = {
        **pricing,
        "input_per_1m_tokens": 2.0,
        "output_per_1m_tokens": 8.0,
        "cache_hit_per_1m_tokens": 0.5,
    }
    demo_totals = ledger.ledger_totals(ledger.build_ledger(entries, demo_pricing))
    demo_amount = demo_totals["total_amount"]
    if demo_totals["pending_price"] or not demo_amount or demo_amount <= 0:
        return False, "填示例单价后应能算出总金额"
    if abs(demo_amount - 0.004944) > 1e-9:
        return False, f"示例单价成本期望 0.004944，实际 {demo_amount}"
    saving_amount = demo_totals.get("saving_amount")
    if saving_amount is None or abs(saving_amount - 0.000026) > 1e-9:
        return False, f"示例节省额期望 0.000026，实际 {saving_amount}"
    partial_pricing = {**pricing, "input_per_1m_tokens": 2.0, "output_per_1m_tokens": 8.0}
    partial_totals = ledger.ledger_totals(ledger.build_ledger(entries, partial_pricing))
    if partial_totals["pending_price"] or partial_totals["total_amount"] is None:
        return False, "只填计费单价时成本合计应能算出"
    if partial_totals["saving_amount"] is not None or not partial_totals["saving_pending_price"]:
        return False, "节省单价为 null 时 saving_amount 应为 None 且 saving_pending_price=True"
    if partial_totals["total_amount"] != demo_amount:
        return False, "节省单价不应改变成本合计"
    samples = _load_json(base_dir / "fixtures" / "latency_samples.json").get("samples", {})
    if "fallback_total_ms" not in samples:
        return False, "latency_samples.json 缺少 fallback_total_ms"
    summary = ledger.latency_summary([float(value) for value in samples["cache_hit_total_ms"]])
    if summary["p50_ms"] <= 0 or summary["p95_ms"] < summary["p50_ms"]:
        return False, "P50/P95 计算结果异常"
    comparison = ledger.latency_comparison(samples)
    if "cache_hit_saved_p95_ms" not in comparison["compare"]:
        return False, "latency_comparison 缺少 cache_hit_saved 对比"
    if ledger.percentile([1.0, 2.0, 3.0, 4.0], 50) != 2.0:
        return False, "percentile 应为最近秩：P50([1,2,3,4]) 期望 2.0"
    try:
        ledger.build_ledger(entries, {**pricing, "unit": "per_token"})
        return False, "非法单价口径未被拒绝"
    except ledger.LedgerError:
        pass
    return True, ""


def check_docs(base_dir: Path) -> tuple[bool, str]:
    for name in ("README.md", "RUNS.md", "CHECKLIST.md", "DATA_CARD.md", "review-record.md"):
        path = base_dir / name
        if not path.is_file():
            return False, f"缺少 {name}"
    readme = _read(base_dir / "README.md")
    for marker in ("构造示例", "未验证", "不调用真实模型"):
        if marker not in readme:
            return False, f"README 缺少口径说明：{marker}"
    data_card = _read(base_dir / "DATA_CARD.md")
    for marker in ("构造示例", "不新增"):
        if marker not in data_card:
            return False, f"DATA_CARD 缺少口径说明：{marker}"
    runs = _read(base_dir / "RUNS.md")
    if "构造示例" not in runs and "构造" not in runs:
        return False, "RUNS 缺少构造示例口径"
    review = _read(base_dir / "review-record.md")
    if "未运行" not in review and "未验证" not in review:
        return False, "review-record 未如实写未运行/未验证"
    return True, ""


CHECKS = (
    ("文件齐全", check_files),
    ("无真实模型名/价格/网络调用", check_no_forbidden),
    ("路由规则与回退", check_route),
    ("token 预算与裁剪", check_budget),
    ("精确缓存与 TTL/隔离", check_exact_cache),
    ("语义缓存与三类误命中", check_semantic_cache),
    ("批处理与部分失败", check_batch),
    ("成本核算表与延迟", check_ledger),
    ("清单与文档口径", check_docs),
)


def run_checks(base_dir: Path = BASE_DIR) -> list[tuple[str, bool, str]]:
    results: list[tuple[str, bool, str]] = []
    for name, func in CHECKS:
        try:
            ok, detail = func(base_dir)
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, f"异常：{type(exc).__name__}: {exc}"
        results.append((name, ok, detail))
    return results
