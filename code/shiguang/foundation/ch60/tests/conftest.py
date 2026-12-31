from __future__ import annotations

import os

import pytest

from model_server import serve


@pytest.fixture()
def base_url() -> str:
    old = os.environ.get("SHIGUANG_CHAT_BASE")
    with serve(port=0, mode="normal") as url:
        os.environ["SHIGUANG_CHAT_BASE"] = url
        try:
            yield url
        finally:
            if old is None:
                os.environ.pop("SHIGUANG_CHAT_BASE", None)
            else:
                os.environ["SHIGUANG_CHAT_BASE"] = old
