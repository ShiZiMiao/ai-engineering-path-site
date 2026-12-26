"""A3 数据结构：工具参数模型（Pydantic v2）与 AgentState。

工具参数校验失败时，错误回传用 Pydantic 的 `loc` / `msg` / `type` 三元组，
与第 60 章结构化输出的校验口径一致。AgentState 与检查点表是代码实现设计，
不是案例数据 schema。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


@dataclass(frozen=True)
class Scenario:
    """构造场景（测试夹具：Mock LLM，非真实模型输出；不是 gold 数据集）。"""

    scenario_id: str
    title: str
    user_text: str
    decisions: list[list[str]]
    expected_tools: list[str]
    expected_status: str  # done | degraded
    expected_answer_contains: str | None = None
    expected_degrade_reason: str | None = None
    faults: list[dict[str, Any]] = field(default_factory=list)
    approval_decision: str | None = None  # approve | reject | None
    note: str = ""


class GetProductArgs(BaseModel):
    """查商品的参数。"""

    model_config = ConfigDict(extra="forbid")
    item_id: str = Field(pattern=r"^SP\d{3}$", description="商品编号，如 SP004")


class LookupPolicyArgs(BaseModel):
    """查退换货规则的参数。"""

    model_config = ConfigDict(extra="forbid")
    topic: Literal["return_7d", "quality_15d", "clock", "no_receipt"]


class SearchKbArgs(BaseModel):
    """查知识库的参数。"""

    model_config = ConfigDict(extra="forbid")
    query: str = Field(min_length=1)
    top_k: int = Field(default=3, ge=1, le=5)


class EscalateHumanArgs(BaseModel):
    """转人工（写/对外动作，需审批）的参数。"""

    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1)
    ticket_ref: str | None = None


class AgentState(BaseModel):
    """状态化工作流的唯一事实来源；可序列化进 SQLite 检查点。"""

    thread_id: str
    scenario: str
    status: str = "running"
    step: int = 0
    decisions: int = 0
    model_attempt: int = 0
    messages: list[dict[str, Any]] = Field(default_factory=list)
    tool_results: list[dict[str, Any]] = Field(default_factory=list)
    trace: list[dict[str, Any]] = Field(default_factory=list)
    executed_calls: list[dict[str, Any]] = Field(default_factory=list)
    call_counts: dict[str, int] = Field(default_factory=dict)
    tool_calls: int = 0
    call_serial: int = 0
    tokens_estimate: int = 0
    retries_total: int = 0
    pending_decision: dict[str, Any] | None = None
    approval_granted: bool = False
    pending_approval: dict[str, Any] | None = None
    approvals: list[dict[str, Any]] = Field(default_factory=list)
    degraded_reason: str | None = None
    loop_detected: bool = False
    budget_exceeded: bool = False
    resume_count: int = 0
    resume_ok: bool = False
    final_answer: str | None = None
