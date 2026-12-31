"""第 23 章 API 测试：起临时端口，测电线的行为，不测实现细节。"""

from __future__ import annotations

import threading

import pytest
import requests

from server import create_server

SESSION = requests.Session()
SESSION.trust_env = False  # 测试绕过本机 HTTP_PROXY，避免代理劫持 127.0.0.1


@pytest.fixture()
def server(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("SHIGUANG_API_KEY", "test-key")
    httpd = create_server(port=0)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    try:
        yield f"http://{host}:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def test_list_envelope_and_price_types(server: str) -> None:
    resp = SESSION.get(f"{server}/api/items", timeout=5)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 8
    assert len(data["items"]) == 8
    assert set(data["items"][0]) == {"item_id", "title", "condition", "category", "price_yuan"}

    by_id = {item["item_id"]: item for item in data["items"]}
    assert by_id["SP001"]["price_yuan"] == 300
    assert type(by_id["SP001"]["price_yuan"]) is int
    assert by_id["SP007"]["price_yuan"] is None


def test_filter_computer_under_200(server: str) -> None:
    resp = SESSION.get(
        f"{server}/api/items",
        params={"category": "数码", "max_price_yuan": 200},
        timeout=5,
    )
    data = resp.json()
    assert data["total"] == 1
    assert data["items"][0]["item_id"] == "SP008"


def test_unknown_item_404(server: str) -> None:
    resp = SESSION.get(f"{server}/api/items/SP999", timeout=5)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "not_found"


def test_preview_requires_key(server: str) -> None:
    url = f"{server}/api/orders/preview"
    body = {"item_id": "SP003", "quantity": 2}

    no_key = SESSION.post(url, json=body, timeout=5)
    assert no_key.status_code == 401
    assert no_key.json()["error"]["code"] == "unauthorized"

    wrong_key = SESSION.post(
        url,
        json=body,
        headers={"Authorization": "Bearer wrong-key"},
        timeout=5,
    )
    assert wrong_key.status_code == 401

    ok = SESSION.post(
        url,
        json=body,
        headers={"Authorization": "Bearer test-key"},
        timeout=5,
    )
    assert ok.status_code == 200
    assert ok.json()["total_yuan"] == 900


def test_preview_price_on_request_409(server: str) -> None:
    resp = SESSION.post(
        f"{server}/api/orders/preview",
        json={"item_id": "SP007", "quantity": 1},
        headers={"Authorization": "Bearer test-key"},
        timeout=5,
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "price_on_request"


def test_preview_bad_quantity_400(server: str) -> None:
    resp = SESSION.post(
        f"{server}/api/orders/preview",
        json={"item_id": "SP003", "quantity": 0},
        headers={"Authorization": "Bearer test-key"},
        timeout=5,
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "invalid_quantity"


def test_lab_429_has_retry_after(server: str) -> None:
    resp = SESSION.get(f"{server}/lab/status/429", timeout=5)
    assert resp.status_code == 429
    assert resp.headers["Retry-After"] == "1"
    assert resp.json()["error"]["code"] == "rate_limited"


def test_sse_stream_ends_with_done(server: str) -> None:
    with SESSION.get(
        f"{server}/lab/stream",
        params={"text": "机械键盘"},
        stream=True,
        timeout=10,
    ) as resp:
        assert resp.status_code == 200
        assert resp.headers["Content-Type"].startswith("text/event-stream")
        lines = [line for line in resp.iter_lines(decode_unicode=True) if line]

    assert lines[-1] == "data: [DONE]"
    data_lines = [line for line in lines if line.startswith("data: {")]
    assert len(data_lines) == 4
