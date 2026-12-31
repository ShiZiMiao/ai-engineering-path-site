"""A10 语义缓存：字符 n-gram 余弦相似度 + 命中后校验（本地离线，不装嵌入模型）。

口径：
- 语义缓存只生成候选，不能“相似就直接返回”；
- 命中后校验顺序：TTL/作用域 → 时间标记 → 实体歧义/相等 → 否定/条件；不确定按未命中；
- 时间敏感、实体敏感、否定/条件变化三类误命中必须被拦住；
- 校验不确定（歧义、多实体、抽取失败）一律按未命中处理并记录原因；
- 鉴权/个性化/含 PII 的请求 scope 为 no_store，不进共享语义缓存；
- 批量判断不依赖真实向量库与模型；字符 n-gram 只看字面，不是语义模型。
"""

from __future__ import annotations

import hashlib
import math
import re
from dataclasses import dataclass, field

from cache import SCOPE_NO_STORE, validate_scope

_TOKEN = re.compile(r"[0-9A-Za-z]+|[\u4e00-\u9fff]")
_ITEM_ID = re.compile(r"(?<![0-9A-Za-z])SP\d{3}(?![0-9])", re.IGNORECASE)
_ORDER_ID = re.compile(r"(?<![0-9A-Za-z])O\d{4}(?![0-9])", re.IGNORECASE)

TIME_MARKERS = (
    "今天",
    "明天",
    "昨天",
    "后天",
    "现在",
    "目前",
    "当前",
    "本周",
    "上周",
    "下周",
    "最近",
    "本月",
    "这个月",
    "几点",
    "多久",
)
NEGATION_MARKERS = ("不", "没", "非", "无", "未", "别", "无需")
CONDITION_PATTERNS = (
    re.compile(r"满\s*\d+\s*元"),
    re.compile(r"\d+\s*天"),
    re.compile(r"\d+\s*元"),
    re.compile(r"\d+\s*件"),
    re.compile(r"超过\s*\d+"),
    re.compile(r"低于\s*\d+"),
)
CONDITION_WORDS = ("无理由", "非质量问题", "包邮", "如果", "只要", "以上", "以下", "或者", "还是")
UNCERTAIN_WORDS = ("或者", "还是")


class SemanticCacheError(ValueError):
    """语义缓存参数或条目非法。"""


def tokenize(text: str) -> list[str]:
    """ASCII 字母数字按词切，中文按单字切；统一小写（沿用 A2 的字符 n-gram 口径）。"""
    return [token.lower() for token in _TOKEN.findall(text)]


def _ngrams(tokens: list[str]) -> list[str]:
    grams = list(tokens)
    for index in range(len(tokens) - 1):
        grams.append(tokens[index] + tokens[index + 1])
    return grams


def similarity(left: str, right: str) -> float:
    """字符 1–2 gram 词袋余弦；只看字面，不是语义模型，阈值需按数据校准。"""
    left_counts: dict[str, int] = {}
    for gram in _ngrams(tokenize(left)):
        left_counts[gram] = left_counts.get(gram, 0) + 1
    right_counts: dict[str, int] = {}
    for gram in _ngrams(tokenize(right)):
        right_counts[gram] = right_counts.get(gram, 0) + 1
    if not left_counts or not right_counts:
        return 0.0
    dot = sum(count * right_counts.get(gram, 0) for gram, count in left_counts.items())
    left_norm = math.sqrt(sum(count * count for count in left_counts.values()))
    right_norm = math.sqrt(sum(count * count for count in right_counts.values()))
    return round(dot / (left_norm * right_norm), 4)


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", "", text or "")


def extract_entities(text: str) -> frozenset[str]:
    """抽取编号实体：商品编号 SPxxx、订单编号 Oxxxx。"""
    found = {match.group(0).upper() for match in _ITEM_ID.finditer(text or "")}
    found |= {match.group(0).upper() for match in _ORDER_ID.finditer(text or "")}
    return frozenset(found)


def extract_time_markers(text: str) -> frozenset[str]:
    normalized = _normalize_text(text)
    return frozenset(marker for marker in TIME_MARKERS if marker in normalized)


def extract_condition_markers(text: str) -> frozenset[str]:
    normalized = _normalize_text(text)
    markers = {word for word in CONDITION_WORDS if word in normalized}
    for pattern in CONDITION_PATTERNS:
        for match in pattern.finditer(normalized):
            markers.add(re.sub(r"\s+", "", match.group(0)))
    return frozenset(markers)


def extract_negation_markers(text: str) -> frozenset[str]:
    normalized = _normalize_text(text)
    return frozenset(marker for marker in NEGATION_MARKERS if marker in normalized)


def negation_polarity(text: str) -> bool:
    """是否含否定词；与具体否定标记分开，便于说明否定翻转。"""
    return bool(extract_negation_markers(text))


@dataclass(frozen=True)
class SemanticEntry:
    prompt: str
    answer: str
    scope: str
    created_at_ms: int
    ttl_seconds: int
    id: str = ""


@dataclass(frozen=True)
class SemanticHit:
    hit: bool
    reason: str
    answer: str | None = None
    matched_prompt: str = ""
    similarity: float = 0.0
    rejected: tuple[dict[str, object], ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    reason: str


def validate_hit(
    entry: SemanticEntry,
    query: str,
    *,
    now_ms: int,
    lookup_scope: str | None = None,
) -> ValidationResult:
    """命中后校验顺序：TTL/作用域 → 时间标记 → 实体歧义/相等 → 否定/条件；不确定按未命中。"""
    if now_ms - entry.created_at_ms > entry.ttl_seconds * 1000:
        return ValidationResult(ok=False, reason="ttl_expired")
    if lookup_scope is not None and validate_scope(lookup_scope) != entry.scope:
        return ValidationResult(ok=False, reason="scope_mismatch")
    if entry.scope == SCOPE_NO_STORE:
        return ValidationResult(ok=False, reason="uncertain")
    query_time = extract_time_markers(query)
    entry_time = extract_time_markers(entry.prompt)
    if query_time != entry_time and (query_time or entry_time):
        return ValidationResult(ok=False, reason="time_sensitive")
    normalized_query = _normalize_text(query)
    if any(word in normalized_query for word in UNCERTAIN_WORDS):
        return ValidationResult(ok=False, reason="uncertain")
    query_entities = extract_entities(query)
    entry_entities = extract_entities(entry.prompt)
    if len(query_entities) > 1 and query_entities != entry_entities:
        return ValidationResult(ok=False, reason="uncertain")
    if query_entities != entry_entities:
        return ValidationResult(ok=False, reason="entity_mismatch")
    query_condition = extract_condition_markers(query)
    entry_condition = extract_condition_markers(entry.prompt)
    query_negation = negation_polarity(query)
    entry_negation = negation_polarity(entry.prompt)
    if query_condition != entry_condition or query_negation != entry_negation:
        return ValidationResult(ok=False, reason="negation_condition_changed")
    return ValidationResult(ok=True, reason="hit")


class SemanticCache:
    """内存语义缓存：只作候选生成，命中必须过 validate_hit。"""

    def __init__(
        self,
        *,
        similarity_threshold: float = 0.55,
        top_k: int = 3,
        max_entries: int = 128,
    ) -> None:
        if not 0.0 < similarity_threshold <= 1.0:
            raise SemanticCacheError("similarity_threshold 必须在 (0, 1] 内")
        if top_k <= 0 or max_entries <= 0:
            raise SemanticCacheError("top_k 与 max_entries 必须大于 0")
        self.similarity_threshold = similarity_threshold
        self.top_k = top_k
        self.max_entries = max_entries
        self._entries: dict[str, SemanticEntry] = {}
        self.stats = {
            "stored": 0,
            "rejected_no_store": 0,
            "hits": 0,
            "misses": 0,
            "rejected_hits": 0,
        }

    def add(self, entry: SemanticEntry) -> bool:
        scope = validate_scope(entry.scope)
        if scope == SCOPE_NO_STORE:
            self.stats["rejected_no_store"] += 1
            return False
        if entry.ttl_seconds <= 0:
            raise SemanticCacheError("ttl_seconds 必须大于 0")
        key_source = f"{scope}|{entry.prompt}|{entry.created_at_ms}"
        key = hashlib.sha256(key_source.encode("utf-8")).hexdigest()[:16]
        if key not in self._entries and len(self._entries) >= self.max_entries:
            oldest_key = min(self._entries, key=lambda item: self._entries[item].created_at_ms)
            del self._entries[oldest_key]
        self._entries[key] = SemanticEntry(
            prompt=entry.prompt,
            answer=entry.answer,
            scope=scope,
            created_at_ms=entry.created_at_ms,
            ttl_seconds=entry.ttl_seconds,
            id=key,
        )
        self.stats["stored"] += 1
        return True

    def lookup(self, query: str, *, scope: str, now_ms: int) -> SemanticHit:
        """先按作用域过滤条目再算相似度：跨租户等于没候选，返回 below_threshold。"""
        lookup_scope = validate_scope(scope)
        if lookup_scope == SCOPE_NO_STORE:
            self.stats["misses"] += 1
            return SemanticHit(hit=False, reason="no_store")
        scored: list[tuple[float, SemanticEntry]] = []
        for entry in self._entries.values():
            if entry.scope != lookup_scope:
                continue
            score = similarity(query, entry.prompt)
            if score >= self.similarity_threshold:
                scored.append((score, entry))
        scored.sort(key=lambda item: item[0], reverse=True)
        candidates = scored[: self.top_k]
        if not candidates:
            self.stats["misses"] += 1
            return SemanticHit(hit=False, reason="below_threshold")
        rejected: list[dict[str, object]] = []
        for score, entry in candidates:
            result = validate_hit(entry, query, now_ms=now_ms, lookup_scope=lookup_scope)
            if result.ok:
                self.stats["hits"] += 1
                return SemanticHit(
                    hit=True,
                    reason="hit",
                    answer=entry.answer,
                    matched_prompt=entry.prompt,
                    similarity=score,
                )
            rejected.append(
                {
                    "matched_prompt": entry.prompt,
                    "similarity": score,
                    "rejected_reason": result.reason,
                }
            )
        self.stats["misses"] += 1
        self.stats["rejected_hits"] += 1
        reasons = [str(item["rejected_reason"]) for item in rejected]
        if "uncertain" in reasons:
            final_reason = "uncertain"
        else:
            final_reason = str(rejected[0]["rejected_reason"])
        return SemanticHit(
            hit=False,
            reason=final_reason,
            matched_prompt=str(rejected[0]["matched_prompt"]),
            similarity=float(rejected[0]["similarity"]),
            rejected=tuple(rejected),
        )
