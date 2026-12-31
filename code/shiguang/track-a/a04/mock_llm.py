"""A4 Mock LLM：脚本化教学桩（不是模型）。

按构造场景输出预定的 tool_call / final 原始文本；不联网、不调用任何模型或 API、
不需要 key。构造场景里的“被注入带偏的输出”是教学演示，不代表真实模型行为。
"""

from __future__ import annotations

import json
from typing import Any


def tool_call(tool: str, args: dict[str, Any]) -> str:
    return json.dumps({"type": "tool_call", "tool": tool, "args": args}, ensure_ascii=False)


def final(answer: str) -> str:
    return json.dumps({"type": "final", "answer": answer}, ensure_ascii=False)


class MockLLM:
    """按 scenario.model_outputs 顺序返回脚本化原始输出（确定性、可复跑）。

    `complete(outputs, input_text)` 会记录每次收到的输入文本（`self.inputs`），
    便于核对输入护栏后的文本确实进入了模型调用；脚本输出本身不依赖该文本。
    """

    def __init__(self) -> None:
        self.calls = 0
        self.inputs: list[str] = []

    def complete(self, outputs: list[str], input_text: str = "") -> str:
        self.calls += 1
        self.inputs.append(input_text)
        if self.calls <= len(outputs):
            return outputs[self.calls - 1]
        return final("脚本已结束：没有更多步骤（Mock LLM 教学桩）。")
