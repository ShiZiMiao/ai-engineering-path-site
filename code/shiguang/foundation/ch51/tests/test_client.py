from __future__ import annotations

import pytest

import localclient
import stubserver
from stubserver import _Handler


def test_ask_against_stub_server() -> None:
    with stubserver.serve() as base_url:
        result = localclient.ask(
            base_url=base_url,
            model="demo",
            prompt="写一个标题",
            max_tokens=8,
            temperature=0.0,
            seed=42,
        )
    assert result.text == "标题：九成新机械键盘"
    assert result.eval_count == 3
    assert result.ttft_s is not None
    assert result.ttft_s >= 0.0
    assert result.total_s >= result.ttft_s
    assert result.tokens_per_s == pytest.approx(100.0)
    assert result.prefill_tokens_per_s == pytest.approx(1000.0)
    assert result.tpot_s is not None
    assert result.tpot_s > 0.0
    assert _Handler.last_payload["options"]["top_k"] == 0


def test_connection_error_is_actionable() -> None:
    with pytest.raises(localclient.OllamaError) as excinfo:
        localclient.ask(
            base_url="http://127.0.0.1:1",
            model="demo",
            prompt="hi",
            timeout_s=0.5,
        )
    assert "ollama" in str(excinfo.value).lower()
