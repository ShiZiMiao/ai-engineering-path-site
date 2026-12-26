"""A3 Mock Tools：4 个确定性教学工具（不是真实外部服务）。

读工具：get_product（只读 8 件教学商品）、lookup_policy（只读 4 条退换货规则）、
search_kb（只读上一章知识库文件，读不到返回结构化错误）。
写/对外动作：escalate_human（记录转人工请求，必须经人工审批；不承诺退款、
不写支付/物流规则）。
所有工具不联网、不访问真实系统、不新增数据事实。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel

import facts
from schemas import (
    EscalateHumanArgs,
    GetProductArgs,
    LookupPolicyArgs,
    SearchKbArgs,
)


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    args_model: type[BaseModel]
    is_write: bool
    fn: Callable[[dict[str, Any]], dict[str, Any]]


def _ok(data: dict[str, Any]) -> dict[str, Any]:
    return {"ok": True, "data": data}


def _err(code: str, message: str) -> dict[str, Any]:
    return {"ok": False, "error": {"code": code, "message": message}}


def _get_product(args: dict[str, Any]) -> dict[str, Any]:
    item = facts.PRODUCTS_BY_ID.get(args["item_id"])
    if item is None:
        return _err("not_found", f"未找到商品 {args['item_id']}")
    return _ok(dict(item))


def _lookup_policy(args: dict[str, Any]) -> dict[str, Any]:
    rule = facts.POLICY_RULES.get(args["topic"])
    if rule is None:
        return _err("not_found", f"未找到规则主题 {args['topic']}")
    return _ok({"topic": args["topic"], "rule": rule})


def _char_bigrams(text: str) -> set[str]:
    compact = "".join(text.split())
    if len(compact) < 2:
        return {compact} if compact else set()
    return {compact[i : i + 2] for i in range(len(compact) - 1)}


def _search_kb(args: dict[str, Any]) -> dict[str, Any]:
    docs = facts.load_kb_docs()
    if docs is None:
        return _err(
            "kb_not_available",
            "未找到上一章生成的知识库文件（只读复用，不新建）；请先运行上一章 data 或跳过该工具",
        )
    query_grams = _char_bigrams(args["query"])
    lower_query = args["query"].lower()
    scored: list[tuple[int, str, dict[str, str]]] = []
    for doc in docs:
        body = doc.get("body", "")
        title = doc.get("title", "")
        score = len(query_grams & _char_bigrams(body + title))
        if lower_query and lower_query in (body + title).lower():
            score += 2
        scored.append((score, doc.get("doc_id", ""), doc))
    scored.sort(key=lambda item: (-item[0], item[1]))
    top_k = int(args.get("top_k", 3))
    hits = []
    for score, doc_id, doc in scored[:top_k]:
        hits.append(
            {
                "doc_id": doc_id,
                "title": doc.get("title", ""),
                "doc_type": doc.get("doc_type", ""),
                "snippet": doc.get("body", "")[:60],
                "score": score,
            }
        )
    return _ok({"query": args["query"], "hits": hits})


def _escalate_human(args: dict[str, Any]) -> dict[str, Any]:
    return _ok(
        {
            "status": "recorded",
            "reason": args["reason"],
            "ticket_ref": args.get("ticket_ref"),
        }
    )


TOOL_SPECS: dict[str, ToolSpec] = {
    "get_product": ToolSpec(
        name="get_product",
        description=(
            "查商品信息（成色、挂牌价、品类、标题）。只读；item_id 形如 SP004。"
            "买家问某件商品的事实时用它，不要凭记忆回答。"
        ),
        args_model=GetProductArgs,
        is_write=False,
        fn=_get_product,
    ),
    "lookup_policy": ToolSpec(
        name="lookup_policy",
        description=(
            "查平台退换货规则。只读；topic 取 return_7d/quality_15d/clock/no_receipt。"
            "回答退换货政策前必须先查规则，不要凭记忆回答。"
        ),
        args_model=LookupPolicyArgs,
        is_write=False,
        fn=_lookup_policy,
    ),
    "search_kb": ToolSpec(
        name="search_kb",
        description=(
            "在客服知识库检索相关文档片段。只读；查知识库规则或 FAQ 时用；"
            "知识库文件不可用时返回结构化错误，不要假装查到了。"
        ),
        args_model=SearchKbArgs,
        is_write=False,
        fn=_search_kb,
    ),
    "escalate_human": ToolSpec(
        name="escalate_human",
        description=(
            "把工单转人工处理（写/对外动作，执行前必须人工审批）。"
            "只读工具查不到或买家要求人工时用；不承诺退款、不编造政策。"
        ),
        args_model=EscalateHumanArgs,
        is_write=True,
        fn=_escalate_human,
    ),
}


def execute(
    name: str,
    args: dict[str, Any],
    call_index: int = 1,
    faults: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """执行一个 Mock 工具；可按 call_index 注入一次模拟传输错误。"""
    for fault in faults or []:
        if fault.get("tool") == name and fault.get("call_index") == call_index:
            code = str(fault.get("error", "timeout"))
            return _err(code, f"工具 {name} 模拟传输错误：{code}")
    spec = TOOL_SPECS[name]
    return spec.fn(args)


def tool_names() -> list[str]:
    return sorted(TOOL_SPECS)
