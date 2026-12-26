"""复现清单测试：manifest 字段、写入与校验。"""

from __future__ import annotations

from repro import check_manifest, collect_manifest, write_repro


def test_manifest_roundtrip(dataset, bundle, artifact_dir, freeze_payload, tmp_path):
    raw, splits = dataset
    manifest = collect_manifest(raw, splits, bundle, freeze_payload, artifact_dir)
    assert manifest["model_version"] == "t1-hist-v1"
    assert manifest["data"]["split"] == {"train": 3472, "val": 736, "test": 742}
    assert manifest["data"]["sha256"] == bundle.meta["data_sha256"]
    manifest_path = tmp_path / "manifest.json"
    repro_path = tmp_path / "REPRODUCIBILITY.md"
    write_repro(manifest, manifest_path, repro_path)
    assert check_manifest(manifest_path, raw, splits, artifact_dir) == []
    assert "六项清单" in repro_path.read_text(encoding="utf-8")


def test_manifest_detects_changed_data(dataset, bundle, artifact_dir, freeze_payload, tmp_path):
    raw, splits = dataset
    manifest = collect_manifest(raw, splits, bundle, freeze_payload, artifact_dir)
    manifest_path = tmp_path / "manifest.json"
    repro_path = tmp_path / "REPRODUCIBILITY.md"
    write_repro(manifest, manifest_path, repro_path)
    tampered = raw.copy()
    tampered.loc[0, "title"] = "改写标题，数据指纹应变化"
    problems = check_manifest(manifest_path, tampered, splits, artifact_dir)
    assert any("数据指纹" in item for item in problems)
