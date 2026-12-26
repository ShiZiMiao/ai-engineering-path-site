"""A4 PII 检测与脱敏：最小基线规则（不是合规方案）。

只处理构造示例里的合成占位：手机号、邮箱、身份证号、地址。正则抓不全姓名与
地址变体，所以它是“少发给模型、不进日志”的基线，不是合规保证。
"""

from __future__ import annotations

import re

PHONE_RE = re.compile(r"1[3-9]\d{9}")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
ID_RE = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
ADDRESS_RE = re.compile(r"(地址[:：]?\s*)([^\n，。；;]+)")

PLACEHOLDERS: dict[str, str] = {
    "id": "[身份证]",
    "phone": "[手机号]",
    "email": "[邮箱]",
    "address": "[地址]",
}


def _detect(text: str) -> list[str]:
    kinds: list[str] = []
    if ID_RE.search(text):
        kinds.append("id")
    if PHONE_RE.search(text):
        kinds.append("phone")
    if EMAIL_RE.search(text):
        kinds.append("email")
    if ADDRESS_RE.search(text):
        kinds.append("address")
    return kinds


def detect_pii(text: str) -> list[str]:
    """返回命中的 PII 类型名（不含具体值），便于审计只记类型。"""
    return _detect(text)


def redact_pii(text: str) -> str:
    """把 PII 替换为占位符；顺序：身份证 → 手机号 → 邮箱 → 地址。"""
    text = ID_RE.sub(PLACEHOLDERS["id"], text)
    text = PHONE_RE.sub(PLACEHOLDERS["phone"], text)
    text = EMAIL_RE.sub(PLACEHOLDERS["email"], text)
    text = ADDRESS_RE.sub(r"\1" + PLACEHOLDERS["address"], text)
    return text


def has_pii(text: str) -> bool:
    return bool(_detect(text))
