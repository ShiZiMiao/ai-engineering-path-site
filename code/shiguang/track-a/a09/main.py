"""A9 全栈联调 CLI：离线检查、CORS 演示、mock 流程演示、本地 mock 服务。

用法：
  python main.py check
  python main.py demo-cors
  python main.py demo-flow
  python main.py serve-mock --port 8771

说明：
- 运行时只用 Python 3.12 标准库；不联网、不调用 A5、不执行 JS/TS；
- check_integration.py 是文本/结构级离线检查，不是 Vitest/Playwright 运行器；
- mock 上传是教学端点，不落盘；对象存储与生产上传归 A17。
"""

from __future__ import annotations

import argparse
import http.client
import json
import threading
from pathlib import Path
from typing import Any

from check_integration import BASE_DIR, main_checks_text, run_checks
from config import (
    AUTH_TOKEN_ENV,
    ConfigError,
    build_settings,
    load_cors_config,
    load_env_file,
)
from cors import CorsConfigError, actual_headers, preflight_headers, validate_cors_config
from mock_server import make_server


def _json_body(
    conn: http.client.HTTPConnection,
    method: str,
    path: str,
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, str], Any]:
    conn.request(method, path, body=body, headers=headers or {})
    response = conn.getresponse()
    raw = response.read()
    parsed: Any
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        parsed = raw.decode("utf-8", errors="replace")
    return response.status, {k.lower(): v for k, v in response.getheaders()}, parsed


def _multipart(
    fields: dict[str, str], file_field: str, filename: str, content_type: str, content: bytes
) -> tuple[bytes, str]:
    boundary = "----a09demoBoundary"
    chunks: list[bytes] = []
    for key, value in fields.items():
        chunks.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode(
                "utf-8"
            )
        )
    chunks.append(
        (
            f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
            f"Content-Type: {content_type}\r\n\r\n"
        ).encode("utf-8")
        + content
        + b"\r\n"
    )
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def cmd_check(args: argparse.Namespace) -> int:
    base_dir = Path(args.base_dir)
    results = run_checks(base_dir)
    failed = 0
    for name, ok, detail in results:
        mark = "PASS" if ok else "FAIL"
        suffix = f"（{detail}）" if detail else ""
        print(f"[{mark}] {name}{suffix}")
        if not ok:
            failed += 1
    print(f"check 汇总：{len(results) - failed}/{len(results)} 通过")
    print(main_checks_text())
    return 0 if failed == 0 else 1


def cmd_demo_cors(args: argparse.Namespace) -> int:
    cfg = load_cors_config()
    allowed = cfg["allow_origins"][0]
    blocked = "http://127.0.0.1:9999"
    print("== 1. 允许来源的预检（OPTIONS）==")
    headers = preflight_headers(allowed, "POST", "content-type, authorization", cfg)
    print(f"Origin: {allowed} → status 204")
    for key, value in (headers or {}).items():
        print(f"  {key}: {value}")
    print("== 2. 不允许来源的预检 ==")
    denied = preflight_headers(blocked, "POST", "content-type", cfg)
    print(
        f"Origin: {blocked} → 拒绝（403）且无 Access-Control-Allow-Origin"
        f"（preflight_headers 返回 {denied}）"
    )
    print("== 3. 不允许方法的预检 ==")
    denied_method = preflight_headers(allowed, "DELETE", "", cfg)
    print(
        f"Origin: {allowed}, method DELETE → 拒绝（403）且无 Access-Control-Allow-Origin"
        f"（preflight_headers 返回 {denied_method}）"
    )
    print("== 4. 通配符 * / * + 凭据被拒绝 ==")
    bad = dict(cfg)
    bad["allow_origins"] = ["*"]
    try:
        validate_cors_config(bad)
        print("FAIL：* 与凭据同用未被拦截")
        return 1
    except CorsConfigError as exc:
        print(f"* + 凭据 → CorsConfigError: {exc}")
    bad_no_cred = dict(cfg)
    bad_no_cred["allow_origins"] = ["*"]
    bad_no_cred["allow_credentials"] = False
    try:
        validate_cors_config(bad_no_cred)
        print("FAIL：* 未被拦截")
        return 1
    except CorsConfigError as exc:
        print(f"*（无凭据）→ CorsConfigError: {exc}")
    print("== 5. 非简单请求真实响应头 ==")
    for key, value in actual_headers(allowed, cfg).items():
        print(f"  {key}: {value}")
    print("demo-cors 完成（构造示例，不是浏览器实测）")
    return 0


def _start_mock(args: argparse.Namespace) -> tuple[Any, int]:
    load_env_file()
    try:
        settings = build_settings()
    except ConfigError as exc:
        print(f"ConfigError: {exc}")
        print(f"提示：可复制 .env.example 为 .env，或先设置 {AUTH_TOKEN_ENV} 本地占位令牌。")
        raise SystemExit(1) from exc
    server = make_server(settings, port=0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def cmd_demo_flow(args: argparse.Namespace) -> int:
    try:
        server, port = _start_mock(args)
    except SystemExit as exc:
        return int(exc.code or 1)
    try:
        settings = server.RequestHandlerClass.settings
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        print(f"mock 已启动：http://127.0.0.1:{port}/")
        status, _, payload = _json_body(conn, "GET", "/api/v1/items")
        print(f"1. 无凭证 GET /api/v1/items → {status} {payload['error']['code']}")
        bearer = {"Authorization": f"Bearer {settings.auth_token}"}
        status, _, me = _json_body(conn, "GET", "/api/v1/me", headers=bearer)
        print(
            f"2. Bearer GET /api/v1/me → {status} {me['username']}/{me['role']}/{me['tenant_id']} ({me['auth_method']})"
        )
        status, _, items = _json_body(conn, "GET", "/api/v1/items", headers=bearer)
        null_items = [item["item_id"] for item in items if item["price_yuan"] is None]
        print(
            f"3. Bearer GET /api/v1/items → {status} {len(items)} 件，price_yuan 为 null 的：{null_items}"
        )
        status, _, item = _json_body(conn, "GET", "/api/v1/items/SP001", headers=bearer)
        print(f"4. GET /api/v1/items/SP001 → {status} {item['title']}")
        status, _, missing = _json_body(conn, "GET", "/api/v1/items/SP999", headers=bearer)
        print(
            f"5. GET /api/v1/items/SP999 → {status} {missing['error']['code']}（构造的不存在编号）"
        )
        consult_body = json.dumps(
            {"item_id": "SP001", "question": "成色怎么样？"}, ensure_ascii=False
        ).encode("utf-8")
        status, _, consult = _json_body(
            conn,
            "POST",
            "/api/v1/consultations",
            body=consult_body,
            headers={**bearer, "Content-Type": "application/json"},
        )
        print(
            f"6. POST /api/v1/consultations → {status} stub={consult['stub']}（教学桩回复，不是模型输出）"
        )
        body, ctype = _multipart(
            {"purpose": "item_photo"},
            "file",
            "item-photo.png",
            "image/png",
            b"\x89PNG\r\n\x1a\n" + b"0" * 64,
        )
        status, _, uploaded = _json_body(
            conn,
            "POST",
            "/api/v1/mock/uploads",
            body=body,
            headers={**bearer, "Content-Type": ctype},
        )
        print(
            f"7. POST /api/v1/mock/uploads（PNG）→ {status} stored={uploaded['stored']} size_bytes={uploaded['size_bytes']}"
        )
        bad_body, bad_ctype = _multipart({}, "file", "notes.txt", "text/plain", b"hello")
        status, _, rejected = _json_body(
            conn,
            "POST",
            "/api/v1/mock/uploads",
            body=bad_body,
            headers={**bearer, "Content-Type": bad_ctype},
        )
        print(
            f"8. POST /api/v1/mock/uploads（text/plain）→ {status} {rejected['error']['code']} details={rejected['error']['details'][0]['loc']}"
        )
        status, _, again = _json_body(
            conn, "GET", "/api/v1/me", headers={"Authorization": "Bearer wrong-token"}
        )
        print(f"9. 错误 Bearer GET /api/v1/me → {status} {again['error']['code']}")
        session = {"Cookie": "a05_session=mock-session-constructed"}
        status, _, session_me = _json_body(conn, "GET", "/api/v1/me", headers=session)
        print(f"10. Cookie GET /api/v1/me → {status} auth_method={session_me['auth_method']}")
        login_body = json.dumps({"username": "buyer_demo", "password": "password"}).encode("utf-8")
        status, login_headers, login_payload = _json_body(
            conn,
            "POST",
            "/api/v1/auth/session",
            body=login_body,
            headers={"Content-Type": "application/json"},
        )
        print(
            f"11. POST /api/v1/auth/session → {status} {login_payload['username']}/{login_payload['role']}，"
            f"Set-Cookie 含 HttpOnly={'HttpOnly' in login_headers.get('set-cookie', '')}"
        )
        status, _, logout_payload = _json_body(conn, "POST", "/api/v1/auth/logout", headers=session)
        print(
            f"12. POST /api/v1/auth/logout → {status} ok={logout_payload['ok']}（清 Session Cookie）"
        )
        print("demo-flow 完成（全部为构造示例/教学 mock，不是 A5 或平台响应）")
        conn.close()
        return 0
    finally:
        server.shutdown()
        server.server_close()


def cmd_serve_mock(args: argparse.Namespace) -> int:
    load_env_file()
    if args.port is not None:
        import os

        os.environ["A09_MOCK_PORT"] = str(args.port)
    try:
        settings = build_settings()
    except ConfigError as exc:
        print(f"ConfigError: {exc}")
        print(f"提示：可复制 .env.example 为 .env，或先设置 {AUTH_TOKEN_ENV} 本地占位令牌。")
        return 1
    from mock_server import serve_forever

    serve_forever(settings)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A9 全栈联调：离线检查与教学 mock（教学）")
    sub = parser.add_subparsers(dest="command", required=True)
    check_parser = sub.add_parser(
        "check", help="离线检查契约、CORS、鉴权、上传、前端测试源码与清单"
    )
    check_parser.add_argument("--base-dir", default=str(BASE_DIR))
    sub.add_parser("demo-cors", help="演示 CORS 预检允许/拒绝与 * 拦截（构造示例）")
    sub.add_parser("demo-flow", help="启动临时 mock 走一遍联调流程（构造示例）")
    serve_parser = sub.add_parser("serve-mock", help="启动本地 mock 服务（只绑回环）")
    serve_parser.add_argument("--port", type=int, default=None, help="覆盖 A09_MOCK_PORT")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return cmd_check(args)
    if args.command == "demo-cors":
        return cmd_demo_cors(args)
    if args.command == "demo-flow":
        return cmd_demo_flow(args)
    if args.command == "serve-mock":
        return cmd_serve_mock(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
