"""A6 前端基础：a06 本地静态服务 + A5 同源代理 + 静态自检 CLI。

用法：
  python main.py serve [--port 8770] [--api-base http://127.0.0.1:8769] [--demo-delay-ms 0]
  python main.py check

说明：
- 运行时只用 Python 标准库；页面是 static/ 下的原生 HTML/CSS/JS；
- 先按 A5 README 启动 A5（127.0.0.1:8769），再启动本服务（127.0.0.1:8770）；
- GET /api/demo/stream 是 a06 本地教学演示端点，不是 A5 接口或平台接口；
- 不联网、无 API key、无 Node/构建工具；安装 pytest/ruff 需联网一次。
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import sys
from pathlib import Path

from config import (
    DEFAULT_API_BASE,
    DEFAULT_PORT,
    ConfigError,
    build_settings,
)
from serve import make_server

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

EXTERNAL_URL_PATTERN = re.compile(r"https?://", re.IGNORECASE)
INLINE_EVENT_PATTERN = re.compile(r"\son[a-z]+\s*=", re.IGNORECASE)
INLINE_SCRIPT_PATTERN = re.compile(r"<script(?![^>]*\bsrc\s*=)[^>]*>", re.IGNORECASE)
INNERHTML_ASSIGN_PATTERN = re.compile(r"\.innerHTML\s*(?:\+?=|\.\s*push\s*\()")


def _setup_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")


def _read_static(name: str) -> str:
    path = STATIC_DIR / name
    if not path.is_file():
        raise ConfigError(f"缺少静态文件：{path}")
    return path.read_text(encoding="utf-8")


def run_checks(static_dir: Path = STATIC_DIR) -> list[tuple[str, bool, str]]:
    """静态自检（静态检查只是最低防线，不替代浏览器人工验收与后续章的类型/测试）。"""
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, bool(ok), detail))

    html_path = static_dir / "index.html"
    css_path = static_dir / "styles.css"
    js_path = static_dir / "app.js"
    for path in (html_path, css_path, js_path):
        check(f"静态文件存在：{path.name}", path.is_file())
    if not all(p.is_file() for p in (html_path, css_path, js_path)):
        return results

    html = html_path.read_text(encoding="utf-8")
    css = css_path.read_text(encoding="utf-8")
    js = js_path.read_text(encoding="utf-8")

    # 结构与语义
    check('HTML 有 lang="zh-CN"', 'lang="zh-CN"' in html)
    check('HTML 有 <meta charset="utf-8">', 'charset="utf-8"' in html.lower())
    check("HTML 有 viewport 标签", 'name="viewport"' in html)
    check("HTML 有 <label for> 关联", bool(re.search(r"<label[^>]+for=\"[^\"]+\"", html)))
    buttons = re.findall(r"<button\b", html)
    typed_buttons = re.findall(r"<button[^>]*\btype=\"(?:submit|button)\"", html)
    check("HTML 所有 button 有 type", len(buttons) == len(typed_buttons))
    check("HTML 有 aria-live 状态区", 'aria-live="polite"' in html)
    check("HTML 引用 styles.css 与 app.js", "/styles.css" in html and "/app.js" in html)

    # 安全与边界
    check("HTML 无内联事件属性（onclick 等）", not INLINE_EVENT_PATTERN.search(html))
    check("HTML 无内联 <script> 代码（只用外链 app.js）", not INLINE_SCRIPT_PATTERN.search(html))
    check("HTML 无外部 http(s) 资源", not EXTERNAL_URL_PATTERN.search(html))
    check("CSS 无外部 http(s) 资源", not EXTERNAL_URL_PATTERN.search(css))
    check("JS 无外部 http(s) 资源", not EXTERNAL_URL_PATTERN.search(js))
    check("JS 不把数据写入 innerHTML", not INNERHTML_ASSIGN_PATTERN.search(js))
    check("JS 不用 eval / new Function", not re.search(r"\beval\s*\(|new\s+Function\s*\(", js))
    check("JS 不把 token 拼进 URL 查询串", not re.search(r"token=", js, re.IGNORECASE))
    check("JS 不用 localStorage/sessionStorage 存 token", not re.search(r"localStorage", js))
    check("JS 用 textContent 渲染文本", "textContent" in js)
    check("JS 用 encodeURIComponent 拼路径参数", "encodeURIComponent" in js)
    check("JS 使用 EventSource 并在 [DONE]/终态时 close()", "EventSource" in js and "close()" in js)
    check("JS 使用 AbortController", "AbortController" in js)
    check("JS 不硬编码真实密钥样式长串", not re.search(r"sk-[A-Za-z0-9]{16,}", js))
    check("页面标注教学演示端点边界", "教学演示" in html or "教学演示" in js)
    check("页面标注教学桩回复说明", "教学桩" in html or "教学桩" in js)

    return results


def cmd_check(args: argparse.Namespace) -> int:
    static_dir = Path(args.static_dir)
    results = run_checks(static_dir)
    failed = 0
    for name, ok, detail in results:
        mark = "PASS" if ok else "FAIL"
        suffix = f"（{detail}）" if detail else ""
        print(f"[{mark}] {name}{suffix}")
        if not ok:
            failed += 1
    print(f"check 汇总：{len(results) - failed}/{len(results)} 通过")
    return 0 if failed == 0 else 1


def cmd_serve(args: argparse.Namespace) -> int:
    api_base = args.api_base or os.environ.get("A06_API_BASE", DEFAULT_API_BASE)
    port = args.port if args.port is not None else int(os.environ.get("A06_PORT", DEFAULT_PORT))
    settings = build_settings(
        static_dir=str(STATIC_DIR),
        port=int(port),
        api_base=api_base,
        demo_delay_ms=args.demo_delay_ms,
    )
    server = make_server(settings)
    print(f"页面与同源代理只绑定回环地址：http://127.0.0.1:{settings.port}/")
    print(
        f"代理目标 A5：http://{settings.api_host}:{settings.api_port}（只代理 /api/v1/ 与只读 /openapi.json）"
    )
    print("教学演示端点：GET /api/demo/stream（a06 本地端点，不是 A5 接口或平台接口）")
    print("先按 A5 README 启动 A5（8769），再启动本服务；Ctrl+C 停止。")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="A6 前端基础：a06 本地静态服务与代理（离线教学）")
    sub = parser.add_subparsers(dest="command", required=True)

    serve_parser = sub.add_parser("serve", help="启动静态页面与同源代理（只绑定 127.0.0.1）")
    serve_parser.add_argument("--port", type=int, default=None, help="默认 8770（或 A06_PORT）")
    serve_parser.add_argument(
        "--api-base", default=None, help="默认 http://127.0.0.1:8769（或 A06_API_BASE）"
    )
    serve_parser.add_argument(
        "--demo-delay-ms",
        type=int,
        default=None,
        help="教学演示参数：非 SSE 代理响应延迟与 /api/demo/stream 块间延迟（毫秒）；不给时 0/300",
    )

    check_parser = sub.add_parser("check", help="静态自检（结构、安全约定、无外链等）")
    check_parser.add_argument("--static-dir", default=str(STATIC_DIR))
    return parser


def main(argv: list[str] | None = None) -> int:
    _setup_logging()
    args = build_parser().parse_args(argv)
    try:
        if args.command == "serve":
            return cmd_serve(args)
        if args.command == "check":
            return cmd_check(args)
    except ConfigError as exc:
        print(f"配置错误：{exc}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
