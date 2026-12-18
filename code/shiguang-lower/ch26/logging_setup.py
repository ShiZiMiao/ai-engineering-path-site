"""第 26 章：结构化日志。

一行一个 JSON 事件，字段固定；日志只记分类、状态、耗时与计数，
不记用户原文、不记密钥、不记响应正文。排错时按 event/status/code 过滤。
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from typing import Any


class JsonFormatter(logging.Formatter):
    """把 LogRecord 格式化成一行 JSON；业务字段放在 `extra={"fields": {...}}`。"""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "event": record.getMessage(),
        }
        fields = getattr(record, "fields", None)
        if isinstance(fields, dict):
            payload.update(fields)
        if record.exc_info and record.exc_info[0] is not None:
            # 只记异常类型；异常消息可能带端点/请求细节，默认不进日志。
            payload["exc_type"] = record.exc_info[0].__name__
        return json.dumps(payload, ensure_ascii=False)


def setup_logging(level: str = "INFO") -> None:
    """配置根 logger：输出到 stderr，一行一个 JSON 事件。"""
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
    # urllib3 的连接重试日志很吵，降到 WARNING；本章的重试由业务层记录。
    logging.getLogger("urllib3").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def log_event(logger: logging.Logger, event: str, level: int = logging.INFO, **fields: Any) -> None:
    """记录一条结构化事件；字段值必须是 JSON 可序列化的简单类型。"""
    logger.log(level, event, extra={"fields": fields})
