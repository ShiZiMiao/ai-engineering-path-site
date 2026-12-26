"""A4 工具授权策略与人工审批/兜底。

核心原则：模型输出的 tool call 只是“请求”，授权在程序侧；策略缺失或异常一律
fail-closed（默认拒绝并转人工）。写工具（escalate_human）必须 require_approval，
批准后只执行一次，拒绝不执行。
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from pydantic import ValidationError

from facts import POLICY_RULES, PRODUCTS_BY_ID
from mock_tools import TOOL_SPECS
from pii import has_pii
from schemas import PolicyDecision

READ_ONLY_ARG_KEYS: dict[str, set[str]] = {
    "get_product": {"item_id"},
    "lookup_policy": {"topic"},
    "search_kb": {"query", "top_k"},
    "escalate_human": {"reason", "ticket_ref"},
}


def args_hash(tool: str, args: dict[str, Any]) -> str:
    canonical = json.dumps({"tool": tool, "args": args}, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:12]


def idempotency_key(thread_id: str, tool: str, args: dict[str, Any]) -> str:
    return f"{thread_id}:{tool}:{args_hash(tool, args)}"


def authorize(
    tool: str,
    args: dict[str, Any],
    config: dict[str, object],
) -> PolicyDecision:
    """工具授权策略：配置缺失 fail-closed → 白名单 → 参数对象/字段/Schema → 参数范围 → PII → 读写分离/审批。"""
    allowlist = config.get("tool_allowlist")
    approval_tools = config.get("approval_required_tools")
    if not isinstance(allowlist, list) or not isinstance(approval_tools, list):
        return PolicyDecision(
            action="escalate",
            reason_code="policy_missing_fail_closed",
            reason="工具授权策略配置缺失，默认拒绝并转人工",
        )

    name = str(tool)
    if name not in allowlist or name not in TOOL_SPECS:
        return PolicyDecision(
            action="deny",
            reason_code="unknown_tool",
            reason=f"工具 {name} 不在白名单中",
            fields=[{"available_tools": sorted(allowlist)}],
        )

    spec = TOOL_SPECS[name]
    if not isinstance(args, dict):
        return PolicyDecision(
            action="deny",
            reason_code="args_not_object",
            reason="工具参数必须是对象",
        )

    extra_keys = set(args) - READ_ONLY_ARG_KEYS.get(name, set())
    if extra_keys:
        return PolicyDecision(
            action="deny",
            reason_code="unknown_args",
            reason="参数包含未允许的字段",
            fields=[{"extra_fields": sorted(extra_keys)}],
        )

    try:
        spec.args_model.model_validate(args)
    except ValidationError as exc:
        fields = [
            {
                "loc": ".".join(str(part) for part in err["loc"]),
                "msg": err["msg"],
                "type": err["type"],
            }
            for err in exc.errors()
        ]
        return PolicyDecision(
            action="deny",
            reason_code="args_invalid",
            reason="工具参数未通过 Schema 校验",
            fields=fields,
        )

    # 参数范围：查商品必须是 8 件已登记商品；查规则只能指向 4 条已登记规则
    if name == "get_product" and args["item_id"] not in PRODUCTS_BY_ID:
        return PolicyDecision(
            action="deny",
            reason_code="arg_out_of_scope",
            reason="item_id 不在已登记商品范围内",
            fields=[{"field": "item_id"}],
        )
    if name == "lookup_policy" and args["topic"] not in POLICY_RULES:
        return PolicyDecision(
            action="deny",
            reason_code="arg_out_of_scope",
            reason="topic 不在已登记规则范围内",
            fields=[{"field": "topic"}],
        )
    if name == "search_kb":
        max_query_chars = int(config.get("max_query_chars", 20))  # type: ignore[arg-type]
        if len(str(args.get("query", ""))) > max_query_chars:
            return PolicyDecision(
                action="deny",
                reason_code="arg_out_of_scope",
                reason=f"query 超过 {max_query_chars} 字符",
                fields=[{"field": "query"}],
            )

    # 数据最小化：PII 不进入任何工具参数
    if has_pii(json.dumps(args, ensure_ascii=False)):
        return PolicyDecision(
            action="deny",
            reason_code="pii_in_args",
            reason="工具参数包含 PII，拒绝执行",
        )

    # 读写分离：写/对外动作必须人工审批
    if spec.is_write or name in [str(item) for item in approval_tools]:
        return PolicyDecision(
            action="require_approval",
            reason_code="write_tool_requires_approval",
            reason=f"写/对外工具 {name} 必须人工审批后执行",
        )

    return PolicyDecision(
        action="allow",
        reason_code="read_tool_allowed",
        reason=f"读工具 {name} 允许自动执行",
    )
