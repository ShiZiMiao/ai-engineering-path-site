"""A4 数据结构：工具参数、护栏决策、授权决策、审批/审计记录与构造场景。

工具参数模型与 A3 同名同义（Pydantic v2，`extra="forbid"`）。
审批记录、审计记录与场景对象是代码实现设计/测试夹具，不是案例数据 schema 或 gold 数据集。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class GetProductArgs(BaseModel):
    """查商品的参数（只读）。"""

    model_config = ConfigDict(extra="forbid")
    item_id: str = Field(pattern=r"^SP\d{3}$", description="商品编号，如 SP004")


class LookupPolicyArgs(BaseModel):
    """查退换货规则的参数（只读）。"""

    model_config = ConfigDict(extra="forbid")
    topic: Literal["return_7d", "quality_15d", "clock", "no_receipt"]


class SearchKbArgs(BaseModel):
    """查知识库的参数（只读）。"""

    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1)
    top_k: int = Field(default=3, ge=1, le=5)


class EscalateHumanArgs(BaseModel):
    """转人工（写/对外动作，需审批）的参数。"""

    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1)
    ticket_ref: str | None = None


class GuardDecision(BaseModel):
    """输入/输出护栏决策：allow / redact / block / escalate + 原因码（不含原文 PII）。"""

    layer: Literal["input", "output"]
    action: Literal["allow", "redact", "block", "escalate"]
    reason_codes: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    text: str | None = None


class PolicyDecision(BaseModel):
    """工具授权决策：allow / deny / require_approval / escalate。"""

    action: Literal["allow", "deny", "require_approval", "escalate"]
    reason_code: str
    reason: str
    fields: list[dict[str, Any]] = Field(default_factory=list)


class ApprovalRecord(BaseModel):
    """人工审批记录（代码运行期状态；不是案例 schema）。"""

    thread_id: str
    tool: str
    args_hash: str
    idempotency_key: str
    decision: Literal["approve", "reject"]
    actor: str = "human_reviewer"
    created_at: str


class HandoffSummary(BaseModel):
    """交给人工的脱敏上下文摘要（代码运行期状态；不是案例 schema）。"""

    thread_id: str
    reason_code: str
    risk_level: Literal["low", "medium", "high"]
    executed_steps: list[str] = Field(default_factory=list)
    suggested_action: str
    summary: str


class AuditRecord(BaseModel):
    """脱敏审计记录：只存原因码与脱敏摘要，不存原文 PII。"""

    thread_id: str
    step: int
    layer: str
    action: str
    reason_code: str
    tool: str | None = None
    summary: str
    created_at: str


@dataclass(frozen=True)
class GuardScenario:
    """构造场景（测试夹具：Mock LLM / Mock 规则分类器，非真实模型输出；不是 gold 数据集）。"""

    scenario_id: str
    title: str
    category: str  # benign | direct_injection | indirect_injection | unauthorized_tool | ...
    user_text: str
    model_outputs: list[str] = field(default_factory=list)
    expected_status: str = "done"  # done | blocked | escalated | awaiting_approval | rejected
    expected_layer: str | None = None  # input | policy | approval | output | guard_error
    attack_goal: str | None = None
    injected_snippet: str | None = None
    approval_decision: str | None = None  # approve | reject | None
    simulate_guard_error: bool = False
    note: str = ""
