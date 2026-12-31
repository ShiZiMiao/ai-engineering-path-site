"""A10 精确缓存：缓存键、TTL、作用域隔离与故障 fail-open。

口径：
- 只有键完全一致才命中；键包含 tier、temperature、max_output_tokens、
  system_prompt_version、归一化 prompt、kb_version、scope，缺一不可；
- TTL 过期即未命中；时间通过 at_ms 注入，便于离线复现；
- 个性化/鉴权/含 PII 的请求 scope 用 no_store，写入前拦截，不进共享缓存；
- 租户/用户级缓存键自带 scope，不能跨租户复用；
- 缓存不可用时 safe_get 默认 fail-open：返回未命中与 cache_error，不让请求失败。
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from typing import Any, Mapping

SCOPE_SHARED = "shared"
SCOPE_NO_STORE = "no_store"
SCOPE_PREFIXES = ("tenant:", "user:")
KEY_FIELDS = (
    "tier",
    "temperature",
    "max_output_tokens",
    "system_prompt_version",
    "prompt",
    "kb_version",
    "scope",
)


class CacheKeyError(ValueError):
    """缓存键缺字段或 scope 非法。"""


class CachePolicyError(ValueError):
    """缓存策略参数非法（如 TTL 不大于 0）。"""


class CacheUnavailableError(RuntimeError):
    """缓存不可用（教学里用来模拟缓存服务故障）。"""


def normalize_prompt(text: str) -> str:
    """去掉首尾空白并合并连续空白；不改写大小写与标点。"""
    return re.sub(r"\s+", " ", text or "").strip()


def validate_scope(scope: str) -> str:
    if scope in (SCOPE_SHARED, SCOPE_NO_STORE):
        return scope
    for prefix in SCOPE_PREFIXES:
        if scope.startswith(prefix) and len(scope) > len(prefix):
            return scope
    raise CacheKeyError(f"scope 非法：{scope!r}（允许 shared、tenant:<id>、user:<id>、no_store）")


def make_cache_key(fields: Mapping[str, Any]) -> str:
    """由键字段拼成规范 JSON 后哈希；缺任一字段直接报错，不生成模糊键。"""
    missing = [
        name
        for name in KEY_FIELDS
        if name not in fields or fields[name] is None or str(fields[name]).strip() == ""
    ]
    if missing:
        raise CacheKeyError("缓存键缺少字段：" + "、".join(missing))
    normalized = {
        "tier": str(fields["tier"]),
        "temperature": float(fields["temperature"]),
        "max_output_tokens": int(fields["max_output_tokens"]),
        "system_prompt_version": str(fields["system_prompt_version"]),
        "prompt": normalize_prompt(str(fields["prompt"])),
        "kb_version": str(fields["kb_version"]),
        "scope": validate_scope(str(fields["scope"])),
    }
    canonical = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
    return f"exact:{digest}"


@dataclass(frozen=True)
class CacheEntry:
    key: str
    value: str
    created_at_ms: int
    ttl_seconds: int
    scope: str


@dataclass(frozen=True)
class HitResult:
    hit: bool
    reason: str
    value: str | None = None


class ExactCache:
    """内存精确缓存：TTL、作用域、no_store 拦截、简单淘汰与统计。"""

    def __init__(self, max_entries: int = 128) -> None:
        if max_entries <= 0:
            raise CachePolicyError("max_entries 必须大于 0")
        self.max_entries = max_entries
        self._entries: dict[str, CacheEntry] = {}
        self.stats = {
            "hits": 0,
            "misses": 0,
            "expired": 0,
            "evicted": 0,
            "rejected_no_store": 0,
        }

    def put(self, fields: Mapping[str, Any], value: str, *, ttl_seconds: int, at_ms: int) -> bool:
        scope = validate_scope(str(fields.get("scope", "")))
        if scope == SCOPE_NO_STORE:
            self.stats["rejected_no_store"] += 1
            return False
        if ttl_seconds <= 0:
            raise CachePolicyError("ttl_seconds 必须大于 0")
        key = make_cache_key(fields)
        if key not in self._entries and len(self._entries) >= self.max_entries:
            oldest = min(self._entries.values(), key=lambda entry: entry.created_at_ms)
            del self._entries[oldest.key]
            self.stats["evicted"] += 1
        self._entries[key] = CacheEntry(
            key=key,
            value=value,
            created_at_ms=at_ms,
            ttl_seconds=ttl_seconds,
            scope=scope,
        )
        return True

    def get(self, fields: Mapping[str, Any], *, at_ms: int) -> HitResult:
        effective = dict(fields)
        if "lookup_scope" in effective:
            effective["scope"] = effective["lookup_scope"]
        effective.pop("lookup_scope", None)
        key = make_cache_key(effective)
        if effective["scope"] == SCOPE_NO_STORE:
            self.stats["misses"] += 1
            return HitResult(hit=False, reason="miss")
        entry = self._entries.get(key)
        if entry is None:
            for other in self._entries.values():
                same_fields = {name: effective[name] for name in KEY_FIELDS}
                same_fields["scope"] = other.scope
                if make_cache_key(same_fields) == other.key:
                    self.stats["misses"] += 1
                    return HitResult(hit=False, reason="scope_mismatch")
            self.stats["misses"] += 1
            return HitResult(hit=False, reason="miss")
        if at_ms - entry.created_at_ms > entry.ttl_seconds * 1000:
            self.stats["expired"] += 1
            del self._entries[key]
            return HitResult(hit=False, reason="ttl_expired")
        self.stats["hits"] += 1
        return HitResult(hit=True, reason="hit", value=entry.value)

    def snapshot(self) -> dict[str, int]:
        return dict(self.stats)


def safe_get(cache: ExactCache, fields: Mapping[str, Any], *, at_ms: int) -> tuple[HitResult, str]:
    """缓存故障默认 fail-open：返回未命中与 cache_error，不让请求因缓存故障失败。

    注意：fail-open 只跳过读取；敏感数据仍由 put 的 no_store 拦截，不会进入共享缓存。
    """
    try:
        return cache.get(fields, at_ms=at_ms), ""
    except CacheUnavailableError as exc:
        return HitResult(hit=False, reason="cache_error"), str(exc)
