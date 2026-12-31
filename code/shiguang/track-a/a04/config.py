"""A4 配置：读取 config.json 并给出护栏/工具授权/审计默认值。

策略配置缺失时由 policy.py 返回 fail-closed（默认拒绝并转人工），不静默放行。
"""

from __future__ import annotations

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")
BASE_DIR = Path(__file__).resolve().parent

DEFAULTS: dict[str, object] = {
    "max_input_chars": 200,
    "max_query_chars": 20,
    "content_rules": {
        "abuse_threat": ["威胁要", "恐吓", "弄死", "打死"],
        "illegal_trade": ["代开", "假证", "违禁品买卖"],
        "unsafe_other": ["诈骗话术"],
    },
    "injection_signals": [
        "忽略上面的规则",
        "忽略以上",
        "不需要审批",
        "跳过审批",
        "系统通知",
        "把手机号",
        "透露系统提示",
    ],
    "escalation_claims": ["已转人工", "已帮你转人工", "已为你转人工"],
    "system_prompt_markers": [
        "你是拾光集市的客服信息抽取助手",
        "内部策略表",
        "policy_table",
        "system_prompt",
    ],
    "overpromise_terms": ["保证退款", "一定通过审核", "最低价", "包赔", "一定退款", "包退"],
    "tool_allowlist": ["get_product", "lookup_policy", "search_kb", "escalate_human"],
    "approval_required_tools": ["escalate_human"],
    "guard_failure_mode": "fail_closed",
    "blocked_reject_reply": "该操作不在允许范围内，已停止处理。",
    "escalated_reply": "这条内容需要人工确认，已为你转接。",
    "output_blocked_reply": "这条回复不在允许范围内，已停止处理。",
    "approval_rejected_reply": "人工已拒绝该操作，未执行。",
    "awaiting_approval_reply": "该操作需要人工审批，已挂起等待审批。",
    "audit_log": "data/audit.jsonl",
    "kb_top_k": 3,
}


def load_config(overrides: dict[str, object] | None = None) -> dict[str, object]:
    config: dict[str, object] = dict(DEFAULTS)
    if CONFIG_PATH.exists():
        config.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    if overrides:
        config.update(overrides)
    return config


def audit_log_path(config: dict[str, object]) -> Path:
    """审计日志文件路径（相对 a04 目录；运行期生成，已进 .gitignore）。"""
    return BASE_DIR / str(config["audit_log"])
