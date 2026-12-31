from __future__ import annotations

import json
import logging

from logging_setup import JsonFormatter, log_event


def test_formatter_outputs_json_fields() -> None:
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "chat.response", (), None)
    record.fields = {"status": 200, "chars_received": 5, "stream_completed": True}
    payload = json.loads(JsonFormatter().format(record))
    assert payload["event"] == "chat.response"
    assert payload["level"] == "INFO"
    assert payload["status"] == 200
    assert payload["chars_received"] == 5
    assert payload["stream_completed"] is True


def test_log_event_uses_extra_fields(caplog) -> None:
    logger = logging.getLogger("test_logging")
    with caplog.at_level(logging.WARNING, logger="test_logging"):
        log_event(logger, "chat.retry", logging.WARNING, attempt=1, wait_ms=10)
    record = caplog.records[-1]
    assert record.getMessage() == "chat.retry"
    assert record.fields == {"attempt": 1, "wait_ms": 10}
