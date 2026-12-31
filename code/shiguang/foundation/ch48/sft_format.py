"""SFT 的文本格式：训练与评测共用，避免两处模板漂移。"""

from __future__ import annotations

from typing import Iterable, Mapping

PROMPT_TEMPLATE = "### 指令\n{instruction}\n### 输入\n{input}\n### 回答\n"
RESPONSE_MARKER = "### 回答"


def format_prompt(record: Mapping[str, str]) -> str:
    """把一条指令样本变成模型输入；回答标记之后由模型续写。"""
    return PROMPT_TEMPLATE.format(
        instruction=record["instruction"].strip(),
        input=record["input"].strip(),
    )


def format_response(record: Mapping[str, str]) -> str:
    return record["response"].strip()


def build_prompt(record: Mapping[str, str], few_shot: Iterable[Mapping[str, str]] = ()) -> str:
    """把 few-shot 示例拼在目标样本之前；示例回答保留在提示里。"""
    parts: list[str] = []
    for example in few_shot:
        parts.append(format_prompt(example))
        parts.append(format_response(example))
        parts.append("\n")
    parts.append(format_prompt(record))
    return "".join(parts)


def parse_response(text: str) -> str:
    """从生成文本里取出回答；兼容模型重复输出提示标记的情况。"""
    if RESPONSE_MARKER in text:
        text = text.rsplit(RESPONSE_MARKER, 1)[-1]
    text = text.strip()
    if "###" in text:
        text = text.split("###", 1)[0].strip()
    return text
