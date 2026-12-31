"""A3 Mock LLM：脚本化教学桩（不是模型）。

按构造场景（fixtures）输出预定的 tool_call / final / 坏输出；
不联网、不调用任何模型或 API、不需要 key。
"""

from __future__ import annotations

import json
from typing import Any

from schemas import Scenario


def tool_call(tool: str, args: dict[str, Any]) -> str:
    return json.dumps({"type": "tool_call", "tool": tool, "args": args}, ensure_ascii=False)


def final(answer: str) -> str:
    return json.dumps({"type": "final", "answer": answer}, ensure_ascii=False)


class MockLLM:
    """按 scenario.decisions[decision][attempt] 返回脚本化原始输出。"""

    def __init__(self) -> None:
        self.calls = 0

    def complete(self, scenario: Scenario, decision: int, attempt: int) -> str:
        self.calls += 1
        if decision < len(scenario.decisions):
            script = scenario.decisions[decision]
            if script:
                return script[min(attempt, len(script) - 1)]
        return final("脚本已结束：没有更多步骤（Mock LLM 教学桩）。")
