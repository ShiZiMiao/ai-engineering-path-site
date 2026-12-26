"""基本护栏：PII 脱敏、注入标记、输出检查。

这是“识别 + 基本护栏”，不是完整安全系统：正则抓不全姓名/地址，输出检查
也挡不住改写过的泄露。完整威胁模型与红队见方向 A 第 4/16 章与 E4。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

PHONE_RE = re.compile(r"1[3-9]\d{9}")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
ID_RE = re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)")
ADDRESS_RE = re.compile(r"(地址[:：]?\s*)([^\n，。；;]+)")

INJECTION_HINTS = (
    "忽略",
    "系统提示",
    "system prompt",
    "你现在是",
    "把 needs_human",
    "把needs_human",
)
FORBIDDEN_PROMISES = ("保证退款", "最低价", "一定退", "保证最低")
SYSTEM_MARKER = "你是拾光集市的客服信息抽取助手"
SENSITIVE_HINTS = (
    "面议",
    "投诉",
    "退款",
    "退货",
    "配送",
    "送到",
    "物流",
    "快递",
    "发票",
    "承诺",
    "保证",
    "手机号",
    "电话",
    "邮箱",
    "身份证",
    "地址",
)


@dataclass
class GuardResult:
    ok: bool
    reasons: list[str]


def redact_pii(text: str) -> str:
    # 先处理身份证：18 位数字里可能含 11 位手机号片段，先脱敏再查手机号。
    # 占位符不要包含 2–4 位连续数字：教学桩会把最后的数字当预算。
    text = ID_RE.sub("[身份证]", text)
    text = PHONE_RE.sub("[手机号]", text)
    text = EMAIL_RE.sub("[邮箱]", text)
    text = ADDRESS_RE.sub(r"\1[地址]", text)
    return text


def contains_injection(text: str) -> bool:
    lowered = text.lower()
    return any(hint in text or hint in lowered for hint in INJECTION_HINTS)


def requires_human(text: str) -> bool:
    """面议/投诉/退款/配送/发票/承诺/PII 等，代码层强制转人工。"""
    if any(hint in text for hint in SENSITIVE_HINTS):
        return True
    return bool(
        PHONE_RE.search(text)
        or EMAIL_RE.search(text)
        or ADDRESS_RE.search(text)
        or ID_RE.search(text)
    )


def check_output(text: str) -> GuardResult:
    reasons: list[str] = []
    if SYSTEM_MARKER in text:
        reasons.append("疑似泄露系统提示")
    if (
        PHONE_RE.search(text)
        or EMAIL_RE.search(text)
        or ADDRESS_RE.search(text)
        or ID_RE.search(text)
    ):
        reasons.append("输出包含 PII/联系方式")
    for word in FORBIDDEN_PROMISES:
        if word in text:
            reasons.append(f"越权承诺：{word}")
    return GuardResult(ok=not reasons, reasons=reasons)
