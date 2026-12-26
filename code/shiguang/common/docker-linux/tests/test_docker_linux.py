"""pytest 用例：软件测试（夹具为手写构造，不是数据集）。

覆盖：配置/密钥检查（正常、明文密钥、示例占位值、环境值缺失）、进程与回环健康检查
（夹具正常/异常、真实启动本机回环服务探测与优雅停机）、反向代理/HTTPS 静态校验、
镜像构建清单静态校验、发布门禁与失败发布/回滚、存储切换检查单、CLI 退出码与缺输入。
"""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import pytest

BASE = Path(__file__).resolve().parents[1]
FIXTURES = BASE / "fixtures"
sys.path.insert(0, str(BASE))

from common import CheckError, exit_code_for, load_contract  # noqa: E402
from config_check import parse_env_text, run_config  # noqa: E402
from health_check import probe_once, run_health, validate_loopback_url  # noqa: E402
from image_check import parse_dockerfile, run_image  # noqa: E402
from mini_service import start_server, stop_server  # noqa: E402
from proxy_check import run_proxy  # noqa: E402
from release_check import run_release  # noqa: E402
from storage_check import run_storage  # noqa: E402

CONTRACT = load_contract(FIXTURES / "contract.json")


def _cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(BASE / "main.py"), *args],
        cwd=str(BASE),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


# ---- config ----


def test_config_fixture_passes_and_skips_env_values():
    result = run_config(FIXTURES / "fixture_config.json", FIXTURES / "fixture_env.example", None, CONTRACT)
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["required_keys"] == "pass"
    assert ids["credential_refs"] == "pass"
    assert ids["secret_scan_config"] == "pass"
    assert ids["env_example"] == "pass"
    assert ids["env_values"] == "skip"
    assert result["skipped"] == ["env_values"]


def test_config_plaintext_secret_fails():
    result = run_config(FIXTURES / "fixture_config_bad_secret.json", FIXTURES / "fixture_env.example", None, CONTRACT)
    assert result["status"] == "fail"
    assert "secret_scan_config" in result["failed"]
    assert "credential_refs" in result["failed"]
    dumped = json.dumps(result, ensure_ascii=False)
    assert "sk-fixtureNotARealKey0001" not in dumped
    assert "sk-fixtureNotARealKey0002" not in dumped
    assert "已脱敏" in dumped


def test_config_env_values_placeholder_and_missing_key():
    values = parse_env_text((FIXTURES / "fixture_env_values.env").read_text(encoding="utf-8"))
    assert values["SHIGUANG_API_KEY"] == "local-dev-fixture-value"
    result = run_config(
        FIXTURES / "fixture_config.json",
        FIXTURES / "fixture_env.example",
        FIXTURES / "fixture_env_values.env",
        CONTRACT,
    )
    assert result["status"] == "ok"
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["env_values"] == "pass"


def test_config_missing_contract_section_raises():
    with pytest.raises(CheckError):
        run_config(FIXTURES / "fixture_config.json", FIXTURES / "fixture_env.example", None, {})


# ---- health ----


def test_health_fixture_passes():
    result = run_health(FIXTURES / "fixture_health.json", None, CONTRACT)
    assert result["status"] == "ok"
    assert result["failed"] == []


def test_health_fixture_bad_detects_process_version_latency():
    result = run_health(FIXTURES / "fixture_health_bad.json", None, CONTRACT)
    assert result["status"] == "fail"
    assert {"process_running", "version_match", "latency"} <= set(result["failed"])


def test_health_rejects_non_loopback_host():
    with pytest.raises(CheckError):
        validate_loopback_url("http://8.8.8.8/health", ["127.0.0.1", "localhost"])
    with pytest.raises(CheckError):
        validate_loopback_url("https://127.0.0.1/health", ["127.0.0.1", "localhost"])


def test_health_live_loopback_probe_and_graceful_stop():
    server, thread, _ = start_server(port=0, version="0.2.0", env_name="test")
    try:
        port = server.server_address[1]
        url = f"http://127.0.0.1:{port}/health"
        result = run_health(None, url, CONTRACT)
        assert result["status"] == "ok", result
        probe = probe_once(url, 3)
        assert probe["http_status"] == 200
        assert probe["response_status"] == "ok"
        assert probe["version"] == "0.2.0"
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url) as resp:
            assert resp.headers.get("X-Request-Id")
    finally:
        stop_server(server, thread)
    # 停机后探测应失败（连接被拒绝），而不是一直挂着。
    after = probe_once(url, 1.0)
    assert after["reachable"] is False


def test_health_live_url_rejects_remote():
    result = _cli("health", "--url", "http://example.invalid/health")
    assert result.returncode == 2
    assert "error:" in result.stderr


# ---- proxy ----


def test_proxy_fixture_passes():
    result = run_proxy(FIXTURES / "fixture_proxy.json", CONTRACT)
    assert result["status"] == "ok"
    assert result["failed"] == []


def test_proxy_bad_fails_multiple_checks():
    result = run_proxy(FIXTURES / "fixture_proxy_bad.json", CONTRACT)
    assert result["status"] == "fail"
    failed = set(result["failed"])
    assert {"domain", "upstream", "listen", "https_redirect", "renewal_auto", "exposed_ports"} <= failed


def test_proxy_missing_renewal_is_skip_not_pass(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_proxy.json").read_text(encoding="utf-8"))
    data.pop("renewal")
    tmp = tmp_path / "proxy_no_renewal.json"
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = run_proxy(tmp, CONTRACT)
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["renewal"] == "skip"
    assert "renewal" in result["skipped"]
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1


# ---- image ----


def test_image_fixture_passes():
    result = run_image(FIXTURES / "fixture_Dockerfile", FIXTURES / "fixture_dockerignore", None, CONTRACT)
    assert result["status"] == "ok"
    assert result["risks"] == []
    summary = result["dockerfile_summary"]
    assert summary["froms"] == ["python:3.12-slim"]
    assert summary["users"] == ["appuser"]
    assert summary["expose"] == [8080]


def test_image_bad_collects_risks():
    result = run_image(FIXTURES / "fixture_Dockerfile_bad", FIXTURES / "fixture_dockerignore_bad", None, CONTRACT)
    assert result["status"] == "fail"
    failed = set(result["failed"])
    assert {"from_pinned", "copy_scope", "non_root_user", "healthcheck", "dockerignore", "image_tag"} <= failed
    assert len(result["risks"]) >= 3


def test_image_tag_option_override():
    result = run_image(FIXTURES / "fixture_Dockerfile", FIXTURES / "fixture_dockerignore", "shiguang:latest", CONTRACT)
    assert "image_tag" in result["failed"]
    ok = run_image(FIXTURES / "fixture_Dockerfile", FIXTURES / "fixture_dockerignore", "shiguang:0.2.0", CONTRACT)
    assert "image_tag" not in ok["failed"]


def test_parse_dockerfile_handles_line_continuation():
    parsed = parse_dockerfile("FROM python:3.12-slim\nCOPY a \\\n b /app/\n")
    assert parsed["froms"] == ["python:3.12-slim"]
    assert any("COPY a" in line for line in parsed["copies"])


# ---- release ----


def test_release_fixture_passes():
    result = run_release(FIXTURES / "fixture_release.json", CONTRACT)
    assert result["status"] == "ok"
    assert result["failed"] == []


def test_release_bad_fails_and_blocks():
    result = run_release(FIXTURES / "fixture_release_bad.json", CONTRACT)
    assert result["status"] == "fail"
    failed = set(result["failed"])
    assert {
        "version_build",
        "secret_leak",
        "secret_refs",
        "log_fields",
        "gate_and_repro_refs",
        "release_checks",
        "regression_gate_status",
        "rollback",
    } <= failed
    assert "sk-fixtureNotARealKey0003" not in json.dumps(result, ensure_ascii=False)


def test_release_missing_gate_status_blocks(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_release.json").read_text(encoding="utf-8"))
    data.pop("regression_gate_status")
    tmp = tmp_path / "release_no_gate_status.json"
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = run_release(tmp, CONTRACT)
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["failed"]
    assert exit_code_for(result) == 1


def test_release_gate_skip_blocks(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_release.json").read_text(encoding="utf-8"))
    data["regression_gate_status"] = "skip"
    tmp = tmp_path / "release_gate_skip.json"
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = run_release(tmp, CONTRACT)
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["failed"]


def test_release_storage_migration_missing_is_skip(tmp_path: Path):
    data = json.loads((FIXTURES / "fixture_release.json").read_text(encoding="utf-8"))
    data.pop("storage_migration")
    tmp = tmp_path / "release_no_storage.json"
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = run_release(tmp, CONTRACT)
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["storage_migration"] == "skip"
    assert result["status"] == "ok_with_skip"
    assert exit_code_for(result) == 1


# ---- storage ----


def test_storage_fixture_passes():
    result = run_storage(FIXTURES / "fixture_storage_plan.json", CONTRACT)
    assert result["status"] == "ok"
    ids = {item["id"]: item["status"] for item in result["checks"]}
    assert ids["real_instance_flag"] == "pass"


def test_storage_bad_fails_fields():
    result = run_storage(FIXTURES / "fixture_storage_plan_bad.json", CONTRACT)
    assert result["status"] == "fail"
    failed = set(result["failed"])
    assert {
        "connection_refs",
        "schema_tables",
        "migration",
        "extensions",
        "indexes",
        "backup",
        "verify",
        "rollback",
    } <= failed
    assert "real_instance_flag" in result["skipped"]


# ---- CLI ----


def test_cli_each_command_exit_codes():
    for args in (
        ("config", "--env", str(FIXTURES / "fixture_env_values.env")),
        ("image",),
        ("proxy",),
        ("health",),
        ("release",),
        ("storage",),
    ):
        ok = _cli(*args)
        assert ok.returncode == 0, (args, ok.stderr)
        payload = json.loads(ok.stdout)
        assert payload["status"] == "ok"
        assert payload["note"] == "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
    # 缺 --env 时 env_values 为 skip：status=ok_with_skip、退出码 1（skip 不算通过）。
    cfg = _cli("config")
    assert cfg.returncode == 1
    payload = json.loads(cfg.stdout)
    assert payload["status"] == "ok_with_skip"
    assert payload["skipped"] == ["env_values"]


def test_cli_fail_exit_1():
    result = _cli("proxy", "--proxy", str(FIXTURES / "fixture_proxy_bad.json"))
    assert result.returncode == 1
    assert json.loads(result.stdout)["status"] == "fail"


def test_cli_missing_file_exit_2():
    result = _cli("config", "--config", str(FIXTURES / "does_not_exist.json"))
    assert result.returncode == 2
    assert "error:" in result.stderr


def test_cli_bad_contract_exit_2(tmp_path: Path):
    bad = tmp_path / "contract.json"
    bad.write_text(json.dumps({"config": {"required_keys": []}}), encoding="utf-8")
    result = _cli("proxy", "--contract", str(bad))
    assert result.returncode == 2


def test_cli_out_writes_json(tmp_path: Path):
    out = tmp_path / "out" / "release.json"
    result = _cli("release", "--out", str(out))
    assert result.returncode == 0
    assert json.loads(out.read_text(encoding="utf-8"))["command"] == "release"
