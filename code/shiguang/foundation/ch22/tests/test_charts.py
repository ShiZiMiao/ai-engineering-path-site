from __future__ import annotations

import pytest

from charts import create_all_charts
from load import load_dataset


@pytest.fixture(scope="module")
def lines():
    data, _ = load_dataset()
    return data


def test_create_all_charts(lines, tmp_path) -> None:
    paths = create_all_charts(lines, tmp_path, "light")
    assert len(paths) == 5
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 1000
