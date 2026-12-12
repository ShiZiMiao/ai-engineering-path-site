"""冻结测试：charter 解析、test 指纹、hash 一致性与拒绝过期。"""

from __future__ import annotations

import pytest

from freeze import (
    FreezeError,
    assert_freeze_matches,
    git_commit,
    read_charter_values,
    split_fingerprint,
)
from p1config import CHARTER_PATH


def test_charter_values():
    values = read_charter_values(CHARTER_PATH)
    assert float(values["t1_target_mae"]) == 22.0
    assert float(values["t1_min_mae"]) == 23.326
    assert values["t2_decision"] == "no_model_launch"
    assert float(values["t2_capacity"]) == 0.05


def test_test_fingerprint(dataset):
    _raw, splits = dataset
    assert len(split_fingerprint(splits.test)) == 64
    assert split_fingerprint(splits.test) == split_fingerprint(splits.test.copy())


def test_freeze_matches(dataset, bundle, artifact_dir, freeze_payload):
    _raw, splits = dataset
    assert freeze_payload["model_version"] == "t1-hist-v1"
    assert freeze_payload["n_test"] == 742
    assert_freeze_matches(
        freeze_payload,
        CHARTER_PATH,
        artifact_dir,
        splits.test,
        splits.val,
        bundle,
    )


def test_edited_threshold_raises(dataset, bundle, artifact_dir, freeze_payload):
    _raw, splits = dataset
    tampered = dict(freeze_payload)
    tampered["t1_target_mae"] = 99.0
    with pytest.raises(FreezeError):
        assert_freeze_matches(
            tampered,
            CHARTER_PATH,
            artifact_dir,
            splits.test,
            splits.val,
            bundle,
        )


def test_tampered_test_raises(dataset, bundle, artifact_dir, freeze_payload):
    _raw, splits = dataset
    tampered = splits.test.copy()
    tampered.loc[0, "listing_id"] = "L9999"
    with pytest.raises(FreezeError):
        assert_freeze_matches(
            freeze_payload,
            CHARTER_PATH,
            artifact_dir,
            tampered,
            splits.val,
            bundle,
        )


def test_git_commit_shape():
    value = git_commit()
    assert value == "not-a-git-repo" or len(value) >= 7
