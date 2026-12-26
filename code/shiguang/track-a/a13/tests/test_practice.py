"""practice.py 默认逐条 skip；填完一个 TODO 再删对应 skip。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import practice

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_triage_layer_assertions():
    _skip_if_not_implemented(lambda: practice.triage_layer("502"))
    assert practice.triage_layer("502") == "proxy_upstream"
    assert practice.triage_layer("service_down") == "process"
    assert practice.triage_layer("port_in_use") == "port"
    assert practice.triage_layer("cert_expired") == "tls"
    assert practice.triage_layer("old_process_still_running") == "version"
    assert practice.triage_layer("storage_migration_failed") == "storage"
    with pytest.raises(ValueError):
        practice.triage_layer("unknown")


def test_missing_migration_fields_assertions():
    mapping = json.loads((FIXTURES / "a2_migration_map.json").read_text(encoding="utf-8"))
    _skip_if_not_implemented(lambda: practice.missing_migration_fields({}))
    assert practice.missing_migration_fields({}) == practice.MIGRATION_FIELDS
    assert practice.missing_migration_fields(mapping) == []
    # verified_on_real_instance=False 是合法值，不算缺失
    assert "verified_on_real_instance" not in practice.missing_migration_fields(mapping)
    broken = {key: value for key, value in mapping.items() if key != "backup"}
    assert practice.missing_migration_fields(broken) == ["backup"]
    empty = {**mapping, "extensions": []}
    assert practice.missing_migration_fields(empty) == ["extensions"]


def test_can_promote_assertions():
    data = json.loads((FIXTURES / "release_a13.json").read_text(encoding="utf-8"))
    _skip_if_not_implemented(lambda: practice.can_promote(data))
    assert practice.can_promote(data) == (True, [])
    blocked, reasons = practice.can_promote({**data, "build_id": "shiguang-rag-service:latest"})
    assert blocked is False and reasons
    blocked, reasons = practice.can_promote({**data, "regression_gate_status": "fail"})
    assert blocked is False and reasons
    blocked, reasons = practice.can_promote({**data, "regression_gate_status": "skip"})
    assert blocked is False and reasons
    missing_gate = {key: value for key, value in data.items() if key != "regression_gate_status"}
    blocked, reasons = practice.can_promote(missing_gate)
    assert blocked is False and reasons
    blocked, reasons = practice.can_promote({**data, "rollback": {"previous_version": "0.1.0"}})
    assert blocked is False and reasons
    blocked, reasons = practice.can_promote({**data, "rollback": {**data["rollback"], "previous_version": "0.2.0"}})
    assert blocked is False and reasons
    blocked, reasons = practice.can_promote({})
    assert blocked is False and reasons


def test_redact_log_record_assertions():
    record = {
        "ts": "2026-01-01T00:00:00",
        "level": "INFO",
        "request_id": "abc123",
        "route": "/healthz",
        "status": 200,
        "latency_ms": 1.5,
        "api_key": "sk-abc",
        "db_password": "hunter2",
        "note": "Bearer sk-xyz",
    }
    _skip_if_not_implemented(lambda: practice.redact_log_record(record))
    redacted = practice.redact_log_record(record)
    assert redacted["api_key"] == "<redacted>"
    assert redacted["db_password"] == "<redacted>"
    assert redacted["note"] == "<redacted>"
    assert redacted["route"] == "/healthz"
    assert record["api_key"] == "sk-abc"  # 不修改输入
