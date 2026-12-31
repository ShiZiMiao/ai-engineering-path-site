"""A9 mock API 测试：契约、鉴权、错误信封、CORS 预检、上传、集成流程。

全部离线：临时端口 + 标准库 http.client；不依赖 A5、不启动浏览器、不写磁盘。
"""

from __future__ import annotations

import http.client
import json
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pytest

from config import ConfigError, Settings, build_settings, load_cors_config
from cors import CorsConfigError, preflight_headers, validate_cors_config
from mock_server import make_server
from upload import MAX_UPLOAD_BYTES, handle_upload

TOKEN = "test-mock-token-constructed"
ALLOWED_ORIGIN = "http://127.0.0.1:8770"


def make_settings(cors: dict[str, Any] | None = None) -> Settings:
    return Settings(
        auth_token=TOKEN,
        host="127.0.0.1",
        port=0,
        cors=cors if cors is not None else load_cors_config(),
    )


@contextmanager
def running_mock(settings: Settings | None = None) -> Iterator[int]:
    active = settings if settings is not None else make_settings()
    server = make_server(active, port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield port
    finally:
        server.shutdown()
        server.server_close()


def request(
    port: int,
    method: str,
    path: str,
    *,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], Any]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        conn.request(method, path, body=body, headers=headers or {})
        response = conn.getresponse()
        raw = response.read()
        parsed: Any
        try:
            parsed = json.loads(raw.decode("utf-8")) if raw else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            parsed = raw.decode("utf-8", errors="replace")
        return response.status, {k.lower(): v for k, v in response.getheaders()}, parsed
    finally:
        conn.close()


def bearer() -> dict[str, str]:
    return {"Authorization": f"Bearer {TOKEN}"}


def multipart(
    *,
    filename: str = "item-photo.png",
    content_type: str = "image/png",
    content: bytes = b"\x89PNG\r\n\x1a\n" + b"0" * 32,
    purpose: str | None = "item_photo",
    field_name: str = "file",
) -> tuple[bytes, str]:
    boundary = "----a09testBoundary"
    chunks: list[bytes] = []
    if purpose is not None:
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="purpose"\r\n\r\n{purpose}\r\n'.encode()
        )
    chunks.append(
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode()
        + content
        + b"\r\n"
    )
    chunks.append(f"--{boundary}--\r\n".encode())
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


# ---------------------------------------------------------------- 契约
def test_items_contract_and_sp007() -> None:
    with running_mock() as port:
        status, _, items = request(port, "GET", "/api/v1/items", headers=bearer())
        assert status == 200
        assert len(items) == 8
        assert {item["item_id"] for item in items} == {f"SP00{i}" for i in range(1, 9)}
        sp007 = next(item for item in items if item["item_id"] == "SP007")
        assert sp007["price"] == "面议"
        assert sp007["price_yuan"] is None
        assert all(
            set(item) == {"item_id", "title", "price", "condition", "category", "price_yuan"}
            for item in items
        )


def test_item_detail_and_not_found() -> None:
    with running_mock() as port:
        status, _, item = request(port, "GET", "/api/v1/items/SP001", headers=bearer())
        assert status == 200
        assert item["item_id"] == "SP001"
        status, _, missing = request(port, "GET", "/api/v1/items/SP999", headers=bearer())
        assert status == 404
        assert missing["error"]["code"] == "not_found"
        status, _, bad = request(port, "GET", "/api/v1/items/not-an-id", headers=bearer())
        assert status == 422
        assert bad["error"]["code"] == "validation_error"
        assert bad["error"]["details"][0]["loc"] == "path.item_id"


def test_error_envelope_and_request_id_header() -> None:
    with running_mock() as port:
        status, headers, body = request(
            port,
            "GET",
            "/api/v1/items/SP999",
            headers={**bearer(), "X-Request-ID": "req-test-12345"},
        )
        assert status == 404
        assert headers["x-request-id"] == "req-test-12345"
        assert body["error"]["request_id"] == "req-test-12345"
        assert set(body["error"]) == {"code", "message", "request_id"}


def test_consult_stub_shape_and_validation() -> None:
    with running_mock() as port:
        body = json.dumps(
            {"item_id": "SP001", "question": "成色怎么样？"}, ensure_ascii=False
        ).encode()
        status, _, payload = request(
            port,
            "POST",
            "/api/v1/consultations",
            body=body,
            headers={**bearer(), "Content-Type": "application/json"},
        )
        assert status == 200
        assert payload["item_id"] == "SP001"
        assert payload["stub"] is True
        assert "教学桩回复，不是模型输出" in payload["answer"]
        bad = json.dumps({"item_id": "SP001", "question": "", "tenant_id": "tenant_b"}).encode()
        status, _, payload = request(
            port,
            "POST",
            "/api/v1/consultations",
            body=bad,
            headers={**bearer(), "Content-Type": "application/json"},
        )
        assert status == 422
        locs = {entry["loc"] for entry in payload["error"]["details"]}
        assert "tenant_id" in locs
        assert "question" in locs


# ---------------------------------------------------------------- 鉴权
def test_auth_required_and_errors() -> None:
    with running_mock() as port:
        status, _, body = request(port, "GET", "/api/v1/items")
        assert status == 401
        assert body["error"]["code"] == "unauthenticated"
        status, _, body = request(
            port, "GET", "/api/v1/items", headers={"Authorization": "Bearer wrong"}
        )
        assert status == 401
        assert body["error"]["code"] == "invalid_token"
        status, _, body = request(
            port, "GET", "/api/v1/items", headers={"Authorization": "Basic abc"}
        )
        assert status == 401
        assert body["error"]["code"] == "unauthenticated"
        status, _, body = request(port, "POST", "/api/v1/consultations", headers=bearer())
        assert status == 400
        assert body["error"]["code"] == "bad_request"


def test_bearer_and_session_cookie_principal() -> None:
    with running_mock() as port:
        status, _, me = request(port, "GET", "/api/v1/me", headers=bearer())
        assert status == 200
        assert me["auth_method"] == "jwt"
        assert me["username"] == "buyer_demo"
        assert me["role"] == "viewer"
        assert me["tenant_id"] == "tenant_a"
        status, _, me = request(
            port, "GET", "/api/v1/me", headers={"Cookie": "a05_session=mock-session-constructed"}
        )
        assert status == 200
        assert me["auth_method"] == "session"
        status, _, body = request(
            port, "GET", "/api/v1/me", headers={"Cookie": "a05_session=wrong"}
        )
        assert status == 401
        assert body["error"]["code"] == "invalid_token"
        status, _, body = request(
            port,
            "GET",
            "/api/v1/me",
            headers={"Cookie": "a05_session=mock-session-constructed", **bearer()},
        )
        assert status == 200
        assert body["auth_method"] == "jwt"


def test_session_login_and_logout() -> None:
    with running_mock() as port:
        good = json.dumps({"username": "buyer_demo", "password": "password"}).encode()
        status, headers, body = request(
            port,
            "POST",
            "/api/v1/auth/session",
            body=good,
            headers={"Content-Type": "application/json", "X-Request-ID": "req-login-12345"},
        )
        assert status == 200
        assert body == {
            "username": "buyer_demo",
            "role": "viewer",
            "tenant_id": "tenant_a",
            "expires_in": 1800,
        }
        assert headers["x-request-id"] == "req-login-12345"
        cookie = headers["set-cookie"]
        assert cookie.startswith("a05_session=mock-session-constructed;")
        assert "HttpOnly" in cookie
        assert "SameSite=Lax" in cookie
        bad = json.dumps({"username": "buyer_demo", "password": "wrong"}).encode()
        status, _, body = request(
            port,
            "POST",
            "/api/v1/auth/session",
            body=bad,
            headers={"Content-Type": "application/json"},
        )
        assert status == 401
        assert body["error"]["code"] == "invalid_credentials"
        status, _, body = request(
            port,
            "POST",
            "/api/v1/auth/session",
            body=b"not json",
            headers={"Content-Type": "application/json"},
        )
        assert status == 400
        assert body["error"]["code"] == "bad_request"
        status, headers, body = request(
            port,
            "POST",
            "/api/v1/auth/logout",
            headers={"Cookie": "a05_session=mock-session-constructed"},
        )
        assert status == 200
        assert body == {"ok": True}
        assert "Max-Age=0" in headers["set-cookie"]
        status, _, body = request(port, "POST", "/api/v1/auth/logout")
        assert status == 401
        assert body["error"]["code"] == "unauthenticated"


# ---------------------------------------------------------------- CORS
def test_cors_preflight_allows_whitelisted_origin() -> None:
    with running_mock() as port:
        status, headers, _ = request(
            port,
            "OPTIONS",
            "/api/v1/consultations",
            headers={
                "Origin": ALLOWED_ORIGIN,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type, authorization",
            },
        )
        assert status == 204
        assert headers["access-control-allow-origin"] == ALLOWED_ORIGIN
        assert headers["vary"] == "Origin"
        assert headers["access-control-allow-credentials"] == "true"
        assert "POST" in headers["access-control-allow-methods"]
        assert "Authorization" in headers["access-control-allow-headers"]


def test_cors_preflight_rejects_unknown_origin_and_method() -> None:
    with running_mock() as port:
        status, headers, body = request(
            port,
            "OPTIONS",
            "/api/v1/consultations",
            headers={"Origin": "http://127.0.0.1:9999", "Access-Control-Request-Method": "POST"},
        )
        assert status == 403
        assert "access-control-allow-origin" not in headers
        assert body["error"]["code"] == "forbidden"
        assert headers["vary"] == "Origin"
        status, headers, _ = request(
            port,
            "OPTIONS",
            "/api/v1/items",
            headers={"Origin": ALLOWED_ORIGIN, "Access-Control-Request-Method": "DELETE"},
        )
        assert status == 403
        assert "access-control-allow-origin" not in headers


def test_cors_actual_response_headers() -> None:
    with running_mock() as port:
        status, headers, _ = request(
            port, "GET", "/api/v1/items", headers={**bearer(), "Origin": ALLOWED_ORIGIN}
        )
        assert status == 200
        assert headers["access-control-allow-origin"] == ALLOWED_ORIGIN
        assert headers["vary"] == "Origin"
        assert headers["access-control-expose-headers"] == "X-Request-ID, Retry-After"
        status, headers, _ = request(
            port, "GET", "/healthz", headers={"Origin": "http://127.0.0.1:9999"}
        )
        assert status == 200
        assert "access-control-allow-origin" not in headers
        assert headers["vary"] == "Origin"


def test_cors_config_rejects_wildcard_with_credentials() -> None:
    base = load_cors_config()
    bad = dict(base)
    bad["allow_origins"] = ["*"]
    with pytest.raises(CorsConfigError, match="不能包含 \\* 或通配符"):
        validate_cors_config(bad)
    bad_no_cred = dict(base)
    bad_no_cred["allow_origins"] = ["*"]
    bad_no_cred["allow_credentials"] = False
    with pytest.raises(CorsConfigError, match="不能使用 \\* 或通配符"):
        validate_cors_config(bad_no_cred)
    bad2 = dict(base)
    bad2["allow_origins"] = ["http://127.0.0.1:8770*"]
    with pytest.raises(CorsConfigError):
        validate_cors_config(bad2)
    assert preflight_headers("http://127.0.0.1:9999", "POST", "content-type", base) is None


# ---------------------------------------------------------------- 上传
def test_upload_valid_png_and_jpeg() -> None:
    with running_mock() as port:
        for filename, ctype in (
            ("item-photo.png", "image/png"),
            ("a.jpg", "image/jpeg"),
            ("b.webp", "image/webp"),
        ):
            body, content_type = multipart(filename=filename, content_type=ctype)
            status, _, payload = request(
                port,
                "POST",
                "/api/v1/mock/uploads",
                body=body,
                headers={**bearer(), "Content-Type": content_type},
            )
            assert status == 201, payload
            assert payload["ok"] is True
            assert payload["stored"] is False
            assert payload["content_type"] == ctype
            assert payload["size_bytes"] == len(b"\x89PNG\r\n\x1a\n" + b"0" * 32)


def test_upload_rejections_and_request_id() -> None:
    with running_mock() as port:
        body, content_type = multipart(filename="notes.txt", content_type="text/plain")
        status, headers, payload = request(
            port,
            "POST",
            "/api/v1/mock/uploads",
            body=body,
            headers={**bearer(), "Content-Type": content_type, "X-Request-ID": "req-upload-422"},
        )
        assert status == 422
        assert payload["error"]["code"] == "validation_error"
        assert payload["error"]["details"][0]["loc"] == "file"
        assert payload["error"]["request_id"] == "req-upload-422"
        assert headers["x-request-id"] == "req-upload-422"
        over = b"\x89PNG\r\n\x1a\n" + b"0" * (MAX_UPLOAD_BYTES + 1)
        body, content_type = multipart(content=over)
        status, headers, payload = request(
            port,
            "POST",
            "/api/v1/mock/uploads",
            body=body,
            headers={**bearer(), "Content-Type": content_type},
        )
        assert status == 422
        assert any("1 MiB" in entry["msg"] for entry in payload["error"]["details"])
        assert payload["error"]["request_id"] == headers["x-request-id"]
        empty, content_type = multipart(content=b"")
        status, _, payload = request(
            port,
            "POST",
            "/api/v1/mock/uploads",
            body=empty,
            headers={**bearer(), "Content-Type": content_type},
        )
        assert status == 422
        missing, content_type = multipart(field_name="avatar")
        status, _, payload = request(
            port,
            "POST",
            "/api/v1/mock/uploads",
            body=missing,
            headers={**bearer(), "Content-Type": content_type},
        )
        assert status == 422
        assert any(
            entry["loc"] == "file" and "缺少" in entry["msg"]
            for entry in payload["error"]["details"]
        )


def test_upload_requires_auth_and_cleans_filename() -> None:
    with running_mock() as port:
        body, content_type = multipart(filename="../../etc/passwd.png")
        status, _, payload = request(
            port, "POST", "/api/v1/mock/uploads", body=body, headers={"Content-Type": content_type}
        )
        assert status == 401
        status, _, payload = request(
            port,
            "POST",
            "/api/v1/mock/uploads",
            body=body,
            headers={**bearer(), "Content-Type": content_type},
        )
        assert status == 201
        assert payload["filename"] == "passwd.png"
        assert payload["stored"] is False


def test_upload_handler_does_not_write_disk() -> None:
    body, content_type = multipart()
    outcome = handle_upload(body, content_type, "req-direct-12345")
    assert outcome.status_code == 201
    assert outcome.payload["stored"] is False
    assert not any(Path(".").glob("item-photo.png"))


# ---------------------------------------------------------------- 集成流程
def test_fullstack_mock_flow_steps() -> None:
    with running_mock() as port:
        status, _, items = request(port, "GET", "/api/v1/items", headers=bearer())
        assert status == 200 and len(items) == 8
        status, _, me = request(port, "GET", "/api/v1/me", headers=bearer())
        assert status == 200 and me["username"] == "buyer_demo"
        status, _, item = request(port, "GET", "/api/v1/items/SP001", headers=bearer())
        assert status == 200 and item["title"] == "机械键盘 87键 箱说齐全"
        body = json.dumps(
            {"item_id": "SP001", "question": "成色怎么样？"}, ensure_ascii=False
        ).encode()
        status, _, consult = request(
            port,
            "POST",
            "/api/v1/consultations",
            body=body,
            headers={**bearer(), "Content-Type": "application/json"},
        )
        assert status == 200 and consult["stub"] is True
        upload_body, upload_type = multipart()
        status, _, uploaded = request(
            port,
            "POST",
            "/api/v1/mock/uploads",
            body=upload_body,
            headers={**bearer(), "Content-Type": upload_type},
        )
        assert status == 201 and uploaded["stored"] is False
        status, _, body = request(port, "GET", "/api/v1/me")
        assert status == 401 and body["error"]["code"] == "unauthenticated"


# ---------------------------------------------------------------- 配置
def test_settings_validation() -> None:
    with pytest.raises(ConfigError):
        build_settings({})
    with pytest.raises(ConfigError):
        build_settings({"A09_MOCK_AUTH_TOKEN": "  "})
    with pytest.raises(ConfigError):
        build_settings({"A09_MOCK_AUTH_TOKEN": "t", "A09_MOCK_HOST": "0.0.0.0"})
    with pytest.raises(ConfigError):
        build_settings({"A09_MOCK_AUTH_TOKEN": "t", "A09_MOCK_HOST": "::1"})
    with pytest.raises(ConfigError):
        build_settings({"A09_MOCK_AUTH_TOKEN": "t", "A09_MOCK_PORT": "99999"})
    settings = build_settings({"A09_MOCK_AUTH_TOKEN": "t"})
    assert settings.host == "127.0.0.1"
    assert settings.port == 8771
    assert settings.cors["allow_credentials"] is True


def test_env_file_does_not_override_existing() -> None:
    from config import load_env_file

    with tempfile.TemporaryDirectory() as tmp:
        env_path = Path(tmp) / ".env"
        env_path.write_text("A09_MOCK_PORT=9999\nA09_MOCK_HOST=localhost\n", encoding="utf-8")
        env = {"A09_MOCK_PORT": "8771"}
        filled = load_env_file(env_path, env)
        assert env["A09_MOCK_PORT"] == "8771"
        assert env["A09_MOCK_HOST"] == "localhost"
        assert "A09_MOCK_HOST" in filled
        assert "A09_MOCK_PORT" not in filled
