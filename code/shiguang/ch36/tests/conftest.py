"""共享 fixture：数据、artifact、冻结；只跑一次，避免每个测试重复训练。"""

from __future__ import annotations

import pytest

from artifacts import data_fingerprint, save_bundle, train_price_bundle
from data import load_data
from freeze import build_freeze
from p1config import CHARTER_PATH, SEED


@pytest.fixture(scope="session")
def dataset():
    return load_data(SEED)


@pytest.fixture(scope="session")
def bundle(dataset):
    raw, splits = dataset
    return train_price_bundle(splits.train, data_fingerprint(raw), SEED)


@pytest.fixture(scope="session")
def artifact_dir(tmp_path_factory, bundle):
    path = tmp_path_factory.mktemp("artifacts")
    save_bundle(bundle, path)
    return path


@pytest.fixture(scope="session")
def freeze_payload(tmp_path_factory, dataset, bundle, artifact_dir):
    _raw, splits = dataset
    target = tmp_path_factory.mktemp("freeze") / "freeze.json"
    return build_freeze(
        CHARTER_PATH,
        artifact_dir,
        splits.val,
        splits.test,
        bundle,
        target,
    )
