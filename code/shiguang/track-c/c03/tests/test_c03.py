"""C3 软件测试：上线前检查单编排（只读调用公共模块 docker-linux）、本机回环演练与练习断言。

所有配置、代理、发布、存储夹具均为**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
不调用 Docker、不访问外网、不连接真实数据库；回环用例只连 127.0.0.1；
环境禁止监听端口时，回环用例按约定 skip 并写原因（skip 不算通过）。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
COMMON = BASE.parents[1] / "common" / "docker-linux"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))
if str(COMMON) not in sys.path:
    sys.path.insert(0, str(COMMON))

import deploy_drill  # noqa: E402
import deploy_pipeline  # noqa: E402
import practice  # noqa: E402


def _skip_if_not_implemented(fn):
    try:
        return fn()
    except NotImplementedError as exc:
        pytest.skip(str(exc))


def test_pipeline_all_fixtures_ok():
    result = deploy_pipeline.run_pipeline()
    assert result["status"] == deploy_pipeline.overall_status(result["checks"])
    assert result["summary"]["total"] == 6
    assert result["status"] == "ok"
    assert result["summary"]["ok"] == 6
    assert result["summary"]["fail"] == 0


def test_pipeline_bad_proxy_fails_exit_1():
    bad = str(COMMON / "fixtures" / "fixture_proxy_bad.json")
    result = deploy_pipeline.run_pipeline(["proxy"], {"proxy": bad})
    assert result["status"] == "fail"
    assert deploy_pipeline.exit_code_for(result["status"]) == 1
    assert result["checks"][0]["returncode"] == 1


def test_pipeline_bad_release_fails():
    bad = str(COMMON / "fixtures" / "fixture_release_bad.json")
    result = deploy_pipeline.run_pipeline(["release"], {"release": bad})
    assert result["status"] == "fail"
    assert result["checks"][0]["status"] == "fail"


def test_pipeline_missing_input_is_error_exit_2():
    result = deploy_pipeline.run_pipeline(["config"], {"config": str(BASE / "fixtures" / "does_not_exist.json")})
    assert result["status"] == "error"
    assert deploy_pipeline.exit_code_for(result["status"]) == 2


def test_pipeline_unknown_check_raises():
    with pytest.raises(ValueError):
        deploy_pipeline.run_pipeline(["not_a_check"])


def test_pipeline_relative_path_resolves_from_caller_cwd(tmp_path: Path):
    relative = BASE / "fixtures" / "constructed_repro_manifest.json"
    # 相对路径以调用者 cwd 解析，而不是公共包目录：这里用 cwd=BASE 的相对路径读 c03 自己的夹具。
    rel = "fixtures/constructed_repro_manifest.json"
    assert relative.exists()
    result = deploy_pipeline.run_pipeline(["release"], {"release": rel}, cwd=BASE)
    # 用发布清单契约检查构造复现清单会 fail（缺发布字段），但不应是 error（路径已找到）。
    assert result["status"] == "fail"
    assert result["checks"][0]["returncode"] == 1
    assert result["checks"][0]["status"] == "fail"


def test_pipeline_release_missing_gate_blocks(tmp_path: Path):
    data = json.loads((COMMON / "fixtures" / "fixture_release.json").read_text(encoding="utf-8"))
    data.pop("regression_gate_status")
    tmp = tmp_path / "release_no_gate.json"
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = deploy_pipeline.run_pipeline(["release"], {"release": str(tmp)})
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["checks"][0]["failed"]


def test_overall_status_rules():
    assert deploy_pipeline.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        deploy_pipeline.overall_status([{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}])
        == "ok_with_skip"
    )
    assert deploy_pipeline.overall_status([{"status": "ok_with_skip", "returncode": 1}]) == "ok_with_skip"
    assert deploy_pipeline.overall_status([{"status": "skip", "returncode": 1}]) == "skip"
    assert (
        deploy_pipeline.overall_status([{"status": "fail", "returncode": 1}, {"status": "ok", "returncode": 0}])
        == "fail"
    )
    assert (
        deploy_pipeline.overall_status([{"status": "error", "returncode": 2}, {"status": "fail", "returncode": 1}])
        == "error"
    )
    assert deploy_pipeline.exit_code_for("ok") == 0
    assert deploy_pipeline.exit_code_for("ok_with_skip") == 1
    assert deploy_pipeline.exit_code_for("skip") == 1
    assert deploy_pipeline.exit_code_for("fail") == 1
    assert deploy_pipeline.exit_code_for("error") == 2


def test_pipeline_empty_env_means_omit():
    result = deploy_pipeline.run_pipeline(["config"], {"env": ""})
    assert result["status"] == "ok_with_skip"
    assert result["checks"][0]["status"] == "ok_with_skip"
    assert result["checks"][0]["skipped"] == ["env_values"]
    assert result["checks"][0]["returncode"] == 1


def test_drill_loopback_or_skip(tmp_path: Path):
    result = deploy_drill.run_loopback(tmp_path / "drill.log")
    if result["status"] == "skip":
        assert "skip" in result["reason"]
        assert "不算通过" in result["reason"]
        pytest.skip(result["reason"])
    assert result["status"] == "pass", result
    assert result["version"] == "0.2.0"
    assert result["exit_code"] == 0
    assert result["stopped_reachable"] is False
    assert "shutdown_requested" in result["log_events"]
    assert "stopped" in result["log_events"]
    assert "request_id" in result["log_fields"]
    assert result["killed"]["returncode"] != 0
    assert result["killed"]["reachable_after"] is False


def test_drill_loopback_unwritable_log_is_clear_fail(tmp_path: Path):
    blocker = tmp_path / "blocker"
    blocker.write_text("x", encoding="utf-8")
    result = deploy_drill.run_loopback(blocker / "drill.log")
    assert result["status"] == "fail"
    assert "无法写入日志文件" in result["error"]


def test_drill_port_busy_or_skip():
    result = deploy_drill.run_port_busy()
    if result["status"] == "skip":
        pytest.skip(result["reason"])
    assert result["status"] == "pass", result
    assert result["port_busy_detected"] is True
    assert result["old_version"] == "0.1.0"
    assert result["version_after"] == "0.1.0"
    assert result["second_returncode"] not in (None, 0)
    assert result["old_exit_code"] == 0


def test_drill_fallback_is_skip_not_pass():
    result = deploy_drill.run_fallback()
    assert result["status"] == "skip"
    assert "不算通过" in result["reason"]
    assert result["fixture_status"] == "ok"


def test_triage_layer_assertions():
    mapping = _skip_if_not_implemented(lambda: practice.triage_layer("502"))
    assert mapping == "proxy_upstream"
    assert practice.triage_layer("service_down") == "process"
    assert practice.triage_layer("port_in_use") == "port"
    assert practice.triage_layer("cert_expired") == "tls"
    assert practice.triage_layer("old_process_still_running") == "version"
    assert practice.triage_layer("storage_migration_failed") == "storage"
    with pytest.raises(ValueError):
        practice.triage_layer("unknown")


def test_can_release_assertions():
    ok = {
        "version": "0.2.0",
        "build_id": "shiguang-eval-service:0.2.0",
        "regression_gate_status": "pass",
        "rollback": {"previous_version": "0.1.0", "previous_config_ref": "config/0.1.0.json", "data_plan": "无变更"},
    }
    _skip_if_not_implemented(lambda: practice.can_release(ok))
    assert practice.can_release(ok) == (True, [])
    blocked, reasons = practice.can_release({**ok, "build_id": "shiguang-eval-service:latest"})
    assert blocked is False and reasons
    blocked, reasons = practice.can_release({**ok, "regression_gate_status": "fail"})
    assert blocked is False and reasons
    blocked, reasons = practice.can_release({**ok, "rollback": {"previous_version": "0.1.0"}})
    assert blocked is False and reasons
    blocked, reasons = practice.can_release({**ok, "rollback": {**ok["rollback"], "previous_version": "0.2.0"}})
    assert blocked is False and reasons
    blocked, reasons = practice.can_release({})
    assert blocked is False and reasons


def test_missing_storage_fields_assertions():
    fields = [
        "source_engine",
        "target_engine",
        "connection",
        "schema",
        "migration",
        "extensions",
        "indexes",
        "backup",
        "verify",
        "rollback",
        "verified_on_real_instance",
    ]
    _skip_if_not_implemented(lambda: practice.missing_storage_fields({}))
    assert practice.missing_storage_fields({}) == fields
    plan = {key: True for key in fields}
    plan["verified_on_real_instance"] = False  # False 是合法值，不算缺失
    assert practice.missing_storage_fields(plan) == []
    plan["migration"] = []
    assert practice.missing_storage_fields(plan) == ["migration"]


def test_redact_log_fields_assertions():
    record = {
        "ts": "2026-01-01T00:00:00",
        "level": "INFO",
        "request_id": "abc123",
        "route": "/health",
        "status": 200,
        "latency_ms": 1.5,
        "api_key": "sk-abc",
        "db_password": "hunter2",
        "note": "Bearer sk-xyz",
    }
    _skip_if_not_implemented(lambda: practice.redact_log_fields(record))
    redacted = practice.redact_log_fields(record)
    assert redacted["api_key"] == "<redacted>"
    assert redacted["db_password"] == "<redacted>"
    assert redacted["note"] == "<redacted>"
    assert redacted["route"] == "/health"
    assert record["api_key"] == "sk-abc"  # 不修改输入
