"""A10 模型路由与最小供应商接口（离线教学桩，不调用真实模型/网络）。

口径：
- 路由目标是逻辑档位 small/standard/strong，不写死模型名与价格；
- 规则表与代码分离（fixtures/route_table.json）；自上而下第一条命中即选，未命中走 default；
- Provider 只示意统一返回形状；StubProvider 是确定性教学桩；
- 主路由失败时回退 fallback_tier 最多一次，仍失败返回 degraded 与原因，不无限重试。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

LOGICAL_TIERS = ("small", "standard", "strong")
STUB_LATENCY_MS = {"small": 320, "standard": 820, "strong": 1500}
STUB_USAGE_TOKENS = {"small": 18, "standard": 36, "strong": 72}


class RouteTableError(ValueError):
    """路由规则表缺字段、档位非法或没有合法回退档位。"""


@dataclass(frozen=True)
class ProviderRequest:
    request_id: str
    tier: str
    prompt: str
    max_output_tokens: int
    timeout_ms: int


@dataclass(frozen=True)
class ProviderResponse:
    status: str  # "ok" | "error" | "timeout"
    text: str
    usage_tokens: int
    latency_ms: int
    error: str = ""


class Provider(Protocol):
    """最小供应商接口示意：路由层只依赖这个统一返回形状。"""

    def complete(self, request: ProviderRequest) -> ProviderResponse: ...


class StubProvider:
    """确定性教学桩：不调用任何真实模型或网络；fail_tiers 用于演示失败回退。"""

    def __init__(self, *, fail_tiers: tuple[str, ...] = (), fail_mode: str = "error") -> None:
        self.fail_tiers = tuple(fail_tiers)
        self.fail_mode = fail_mode
        self.calls: list[ProviderRequest] = []

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        self.calls.append(request)
        if request.tier in self.fail_tiers:
            return ProviderResponse(
                status=self.fail_mode,
                text="",
                usage_tokens=0,
                latency_ms=0,
                error=f"construct:{request.tier}:{self.fail_mode}",
            )
        latency_ms = STUB_LATENCY_MS.get(request.tier, 800)
        usage_tokens = min(request.max_output_tokens, STUB_USAGE_TOKENS.get(request.tier, 36))
        text = f"（构造回复）[{request.tier}] {request.prompt[:24]}"
        return ProviderResponse(
            status="ok",
            text=text,
            usage_tokens=usage_tokens,
            latency_ms=latency_ms,
        )


@dataclass(frozen=True)
class RouteDecision:
    request_id: str
    rule_id: str
    tier: str
    fallback_tier: str
    max_output_tokens: int
    timeout_ms: int
    context_window_est: int
    fallback_max_output_tokens: int
    fallback_timeout_ms: int


@dataclass(frozen=True)
class RouteResult:
    status: str  # "ok" | "degraded"
    tier: str
    fallback_used: bool
    response: ProviderResponse
    degraded_reason: str = ""


def load_route_table(path: Path) -> dict:
    table = json.loads(path.read_text(encoding="utf-8"))
    validate_route_table(table)
    return table


def validate_route_table(table: dict) -> None:
    """校验规则表：逻辑档位、正数参数、每条规则都有合法回退且不与主档位相同。"""
    if not isinstance(table, dict):
        raise RouteTableError("路由规则表必须是 JSON 对象")
    tiers = table.get("tiers")
    if not isinstance(tiers, dict) or not tiers:
        raise RouteTableError("tiers 必须是非空对象")
    for name in LOGICAL_TIERS:
        if name not in tiers:
            raise RouteTableError(f"tiers 缺少逻辑档位 {name}")
    for name, cfg in tiers.items():
        if name not in LOGICAL_TIERS:
            raise RouteTableError(f"档位只允许逻辑名 {LOGICAL_TIERS}，收到 {name!r}")
        if not isinstance(cfg, dict):
            raise RouteTableError(f"档位 {name} 配置必须是对象")
        for key in ("context_window_est", "max_output_tokens", "timeout_ms"):
            value = cfg.get(key)
            if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                raise RouteTableError(f"档位 {name} 的 {key} 必须是正整数")
        if cfg["max_output_tokens"] >= cfg["context_window_est"]:
            raise RouteTableError(f"档位 {name} 的输出预留必须小于上下文窗口")
    rules = table.get("rules")
    if not isinstance(rules, list) or not rules:
        raise RouteTableError("rules 必须是非空列表")
    seen: set[str] = set()
    for rule in rules:
        if not isinstance(rule, dict):
            raise RouteTableError("规则必须是对象")
        rule_id = rule.get("id")
        if not isinstance(rule_id, str) or not rule_id or rule_id in seen:
            raise RouteTableError("每条规则都需要唯一非空 id")
        seen.add(rule_id)
        match = rule.get("match")
        if not isinstance(match, dict) or not match:
            raise RouteTableError(f"规则 {rule_id} 缺少 match 条件")
        tier = rule.get("tier")
        fallback = rule.get("fallback_tier")
        if tier not in tiers:
            raise RouteTableError(f"规则 {rule_id} 的 tier 非法：{tier!r}")
        if fallback not in tiers:
            raise RouteTableError(f"规则 {rule_id} 缺少合法 fallback_tier：{fallback!r}")
        if fallback == tier:
            raise RouteTableError(f"规则 {rule_id} 的 fallback_tier 不能与 tier 相同")
    default = table.get("default")
    if not isinstance(default, dict):
        raise RouteTableError("缺少 default 路由")
    if default.get("tier") not in tiers or default.get("fallback_tier") not in tiers:
        raise RouteTableError("default 的 tier/fallback_tier 非法")
    if default.get("tier") == default.get("fallback_tier"):
        raise RouteTableError("default 的 fallback_tier 不能与 tier 相同")


def _matches(match: dict, request: dict) -> bool:
    for key, expected in match.items():
        if key.endswith("_min"):
            field = key[: -len("_min")]
            actual = request.get(field)
            if not isinstance(actual, (int, float)) or isinstance(actual, bool):
                return False
            if actual < expected:
                return False
        elif request.get(key) != expected:
            return False
    return True


def _decision(request_id: str, rule: dict, tiers: dict) -> RouteDecision:
    tier = str(rule["tier"])
    fallback = str(rule["fallback_tier"])
    cfg = tiers[tier]
    fallback_cfg = tiers[fallback]
    return RouteDecision(
        request_id=request_id,
        rule_id=str(rule.get("id", "default")),
        tier=tier,
        fallback_tier=fallback,
        max_output_tokens=int(cfg["max_output_tokens"]),
        timeout_ms=int(cfg["timeout_ms"]),
        context_window_est=int(cfg["context_window_est"]),
        fallback_max_output_tokens=int(fallback_cfg["max_output_tokens"]),
        fallback_timeout_ms=int(fallback_cfg["timeout_ms"]),
    )


def choose_route(request: dict, table: dict) -> RouteDecision:
    """按规则表从上到下选第一条命中的规则；未命中走 default。"""
    validate_route_table(table)
    request_id = str(request.get("request_id", "?"))
    for rule in table["rules"]:
        if _matches(rule["match"], request):
            return _decision(request_id, rule, table["tiers"])
    default = dict(table["default"])
    default.setdefault("id", "default")
    return _decision(request_id, default, table["tiers"])


def execute_route(provider: Provider, decision: RouteDecision, prompt: str) -> RouteResult:
    """执行主路由；失败时回退 fallback_tier 最多一次，仍失败返回 degraded。"""
    primary = provider.complete(
        ProviderRequest(
            request_id=decision.request_id,
            tier=decision.tier,
            prompt=prompt,
            max_output_tokens=decision.max_output_tokens,
            timeout_ms=decision.timeout_ms,
        )
    )
    if primary.status == "ok":
        return RouteResult(
            status="ok",
            tier=decision.tier,
            fallback_used=False,
            response=primary,
        )
    degraded_reason = f"primary {decision.tier} {primary.status}: {primary.error}"
    if decision.fallback_tier and decision.fallback_tier != decision.tier:
        second = provider.complete(
            ProviderRequest(
                request_id=decision.request_id,
                tier=decision.fallback_tier,
                prompt=prompt,
                max_output_tokens=decision.fallback_max_output_tokens,
                timeout_ms=decision.fallback_timeout_ms,
            )
        )
        if second.status == "ok":
            return RouteResult(
                status="ok",
                tier=decision.fallback_tier,
                fallback_used=True,
                response=second,
            )
        degraded_reason += f"; fallback {decision.fallback_tier} {second.status}: {second.error}"
        return RouteResult(
            status="degraded",
            tier=decision.fallback_tier,
            fallback_used=True,
            response=second,
            degraded_reason=degraded_reason,
        )
    return RouteResult(
        status="degraded",
        tier=decision.tier,
        fallback_used=False,
        response=primary,
        degraded_reason=degraded_reason,
    )
