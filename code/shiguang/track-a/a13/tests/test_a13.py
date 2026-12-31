"""A13 上线前检查单编排、A12 回归门禁接入、A2 迁移映射与本机回环演练的软件测试。

所有配置、代理、发布、存储、评测报告夹具均为**构造示例/测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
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
EVAL = BASE.parents[1] / "common" / "evaluation"
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))
if str(COMMON) not in sys.path:
    sys.path.insert(0, str(COMMON))

import deploy_pipeline  # noqa: E402
import loopback_drill  # noqa: E402
import migration_map  # noqa: E402


def _write_release(tmp_path: Path, mutate) -> Path:
    data = json.loads((BASE / "fixtures" / "release_a13.json").read_text(encoding="utf-8"))
    mutate(data)
    target = tmp_path / "release_case.json"
    target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return target


def test_pipeline_all_fixtures_ok():
    result = deploy_pipeline.run_pipeline()
    assert result["status"] == deploy_pipeline.overall_status(result["checks"])
    assert result["summary"]["total"] == 6
    assert result["status"] == "ok", result
    assert result["summary"]["ok"] == 6
    assert result["summary"]["fail"] == 0


def test_pipeline_default_storage_is_a2_migration_map():
    result = deploy_pipeline.run_pipeline(["storage"])
    assert result["status"] == "ok", result
    assert result["checks"][0]["returncode"] == 0


def test_pipeline_bad_proxy_fails_exit_1():
    bad = str(COMMON / "fixtures" / "fixture_proxy_bad.json")
    result = deploy_pipeline.run_pipeline(["proxy"], {"proxy": bad})
    assert result["status"] == "fail"
    assert deploy_pipeline.exit_code_for(result["status"]) == 1
    assert result["checks"][0]["returncode"] == 1


def test_pipeline_bad_release_fixture_fails():
    bad = str(BASE / "fixtures" / "release_a13_bad.json")
    result = deploy_pipeline.run_pipeline(["release"], {"release": bad})
    assert result["status"] == "fail"
    assert result["checks"][0]["status"] == "fail"
    failed = result["checks"][0]["failed"]
    for key in ("version_build", "secret_leak", "regression_gate_status", "rollback"):
        assert key in failed
    # 检查详情不回显疑似密钥原值
    assert "sk-fixtureNotARealKey0011" not in json.dumps(result, ensure_ascii=False)


def test_pipeline_release_no_gate_fixture_blocks():
    result = deploy_pipeline.run_pipeline(["release"], {"release": str(BASE / "fixtures" / "release_a13_no_gate.json")})
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["checks"][0]["failed"]


def test_pipeline_release_gate_skip_fixture_blocks():
    result = deploy_pipeline.run_pipeline(
        ["release"], {"release": str(BASE / "fixtures" / "release_a13_gate_skip.json")}
    )
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["checks"][0]["failed"]


def test_pipeline_missing_input_is_error_exit_2():
    result = deploy_pipeline.run_pipeline(["config"], {"config": str(BASE / "fixtures" / "does_not_exist.json")})
    assert result["status"] == "error"
    assert deploy_pipeline.exit_code_for(result["status"]) == 2


def test_pipeline_unknown_check_raises():
    with pytest.raises(ValueError):
        deploy_pipeline.run_pipeline(["not_a_check"])


def test_pipeline_relative_release_resolves_from_caller_cwd():
    rel = "fixtures/release_a13.json"
    assert (BASE / rel).exists()
    result = deploy_pipeline.run_pipeline(["release"], {"release": rel}, cwd=BASE)
    assert result["status"] == "ok", result
    assert result["checks"][0]["returncode"] == 0


def test_pipeline_release_missing_gate_status_blocks(tmp_path: Path):
    tmp = _write_release(tmp_path, lambda data: data.pop("regression_gate_status"))
    result = deploy_pipeline.run_pipeline(["release"], {"release": str(tmp)})
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["checks"][0]["failed"]


def test_pipeline_release_gate_skip_blocks(tmp_path: Path):
    tmp = _write_release(tmp_path, lambda data: data.update({"regression_gate_status": "skip"}))
    result = deploy_pipeline.run_pipeline(["release"], {"release": str(tmp)})
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["checks"][0]["failed"]


def test_pipeline_empty_env_means_omit():
    result = deploy_pipeline.run_pipeline(["config"], {"env": ""})
    assert result["status"] == "ok_with_skip"
    assert result["checks"][0]["status"] == "ok_with_skip"
    assert result["checks"][0]["skipped"] == ["env_values"]
    assert result["checks"][0]["returncode"] == 1


def test_overall_status_rules():
    assert deploy_pipeline.overall_status([{"status": "ok", "returncode": 0}]) == "ok"
    assert (
        deploy_pipeline.overall_status([{"status": "ok", "returncode": 0}, {"status": "ok_with_skip", "returncode": 1}])
        == "ok_with_skip"
    )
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


def test_gate_requires_release_check():
    gate = {"baseline": None, "candidate": None, "out": "out/x.json"}
    with pytest.raises(ValueError):
        deploy_pipeline.run_pipeline(["config"], gate=gate)


def test_gate_pass_promotes_release(tmp_path: Path):
    out = tmp_path / "release_gated.json"
    gate = {"baseline": None, "candidate": None, "out": str(out)}
    result = deploy_pipeline.run_pipeline(["release"], cwd=BASE, gate=gate)
    assert result["gate"]["status"] == "pass", result
    assert result["status"] == "ok", result
    gated = json.loads(out.read_text(encoding="utf-8"))
    assert gated["regression_gate_status"] == "pass"
    assert gated["repro_manifest"].endswith("track-a/a13/fixtures/constructed_repro_manifest.json")
    # 公共发布夹具源未被改动
    common_release = json.loads((COMMON / "fixtures" / "fixture_release.json").read_text(encoding="utf-8"))
    assert common_release["repro_manifest"].startswith("c03/")


def test_gate_degraded_candidate_blocks_release(tmp_path: Path):
    out = tmp_path / "release_gated.json"
    degraded = str(EVAL / "fixtures" / "fixture_candidate_degraded.json")
    gate = {"baseline": None, "candidate": degraded, "out": str(out)}
    result = deploy_pipeline.run_pipeline(["release"], cwd=BASE, gate=gate)
    assert result["gate"]["status"] == "fail", result
    assert result["gate"]["returncode"] == 1
    assert result["status"] == "fail"
    assert "regression_gate_status" in result["checks"][0]["failed"]
    gated = json.loads(out.read_text(encoding="utf-8"))
    assert gated["regression_gate_status"] == "fail"


def test_gate_missing_candidate_is_error(tmp_path: Path):
    out = tmp_path / "release_gated.json"
    gate = {"baseline": None, "candidate": str(tmp_path / "missing.json"), "out": str(out)}
    result = deploy_pipeline.run_pipeline(["release"], cwd=BASE, gate=gate)
    assert result["gate"]["status"] == "error"
    assert result["gate"]["returncode"] == 2
    assert result["status"] == "error"


def test_migration_map_matches_a2_schema():
    result = migration_map.run_check()
    assert result["status"] == "pass", result["problems"]
    schema = result["a02_schema"]
    assert schema["embed_dim"] == 256
    assert schema["chunks"] == [
        "chunk_id",
        "doc_id",
        "doc_type",
        "strategy",
        "text",
        "start",
        "end",
        "vector",
    ]
    assert schema["index_meta"] == ["key", "value"]
    assert schema["chunks_fts"] == ["chunk_id", "tokens"]
    assert schema["vector_pack"] == "array('d')"
    assert schema["fts5"] is True


def test_migration_map_does_not_copy_public_fixture_tables():
    data = json.loads((BASE / "fixtures" / "a2_migration_map.json").read_text(encoding="utf-8"))
    tables = data["schema"]["tables"]
    assert tables == ["a2_chunks", "a2_index_meta", "a2_chunk_tokens"]
    assert "documents" not in tables and "embeddings" not in tables
    assert data["verified_on_real_instance"] is False
    assert data["connection"]["dsn_ref"].startswith("env:")
    assert data["connection"]["password_ref"].startswith("env:")


def test_migration_map_rejects_wrong_source_columns(tmp_path: Path):
    data = json.loads((BASE / "fixtures" / "a2_migration_map.json").read_text(encoding="utf-8"))
    data["source_schema"]["chunks"] = ["chunk_id", "doc_id"]
    bad = tmp_path / "bad_map.json"
    bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = migration_map.run_check(bad)
    assert result["status"] == "fail"
    assert any("source_schema.chunks" in item for item in result["problems"])


def test_migration_map_rejects_plaintext_connection(tmp_path: Path):
    data = json.loads((BASE / "fixtures" / "a2_migration_map.json").read_text(encoding="utf-8"))
    data["connection"]["dsn_ref"] = "postgresql://user:pass@db.local/rag"
    bad = tmp_path / "bad_map.json"
    bad.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    result = migration_map.run_check(bad)
    assert result["status"] == "fail"
    assert any("connection.dsn_ref" in item for item in result["problems"])


def test_drill_loopback_or_skip(tmp_path: Path):
    result = loopback_drill.run_loopback(tmp_path / "drill.log")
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
    result = loopback_drill.run_loopback(blocker / "drill.log")
    assert result["status"] == "fail"
    assert "无法写入日志文件" in result["error"]


def test_drill_port_busy_or_skip():
    result = loopback_drill.run_port_busy()
    if result["status"] == "skip":
        pytest.skip(result["reason"])
    assert result["status"] == "pass", result
    assert result["port_busy_detected"] is True
    assert result["old_version"] == "0.1.0"
    assert result["version_after"] == "0.1.0"
    assert result["second_returncode"] not in (None, 0)
    assert result["old_exit_code"] == 0


def test_drill_fallback_is_skip_not_pass():
    result = loopback_drill.run_fallback()
    assert result["status"] == "skip"
    assert "不算通过" in result["reason"]
    assert result["fixture_status"] == "ok"
