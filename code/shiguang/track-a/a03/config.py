"""A3 配置：读取 config.json 并给出预算/重试/审批默认值。"""

from __future__ import annotations

import json
from pathlib import Path

CONFIG_PATH = Path(__file__).with_name("config.json")
BASE_DIR = Path(__file__).resolve().parent

DEFAULTS: dict[str, object] = {
    "max_attempts": 3,
    "max_steps": 8,
    "max_tool_calls": 4,
    "max_tokens_estimate": 4000,
    "repeated_call_limit": 2,
    "approval_required_tools": ["escalate_human"],
    "checkpoint_db": "data/checkpoints.sqlite3",
    "kb_top_k": 3,
}


def load_config(overrides: dict[str, object] | None = None) -> dict[str, object]:
    config: dict[str, object] = dict(DEFAULTS)
    if CONFIG_PATH.exists():
        config.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
    if overrides:
        config.update(overrides)
    return config


def checkpoint_db_path(config: dict[str, object]) -> Path:
    """检查点 sqlite3 文件路径（相对 a03 目录；运行期生成）。"""
    return BASE_DIR / str(config["checkpoint_db"])
