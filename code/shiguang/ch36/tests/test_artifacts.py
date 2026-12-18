"""artifact 测试：保存/加载、特征顺序、版本与 hash。"""

from __future__ import annotations

import json
import shutil

import pytest

from artifacts import (
    ArtifactMismatch,
    artifact_sha256,
    load_bundle,
)
from features import T1_FEATURES


def test_save_load_roundtrip(bundle, artifact_dir, tmp_path):
    target = tmp_path / "artifacts"
    shutil.copytree(artifact_dir, target)
    loaded = load_bundle(target)
    assert loaded.meta["feature_names"] == list(T1_FEATURES)
    assert loaded.meta["model_version"] == "t1-hist-v1"
    assert artifact_sha256(target) == artifact_sha256(artifact_dir)


def test_feature_mismatch_raises(bundle, artifact_dir, tmp_path):
    target = tmp_path / "artifacts"
    shutil.copytree(artifact_dir, target)
    meta_path = target / "t1_hist_v1.meta.json"
    payload = json.loads(meta_path.read_text(encoding="utf-8"))
    payload["feature_names"] = list(reversed(payload["feature_names"]))
    meta_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ArtifactMismatch):
        load_bundle(target)


def test_missing_artifact_raises(tmp_path):
    with pytest.raises(ArtifactMismatch):
        load_bundle(tmp_path / "absent")
