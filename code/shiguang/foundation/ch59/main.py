"""第 23 章 CLI：起教学服务，或当一次客户端。

在 `code/shiguang/foundation/ch59/` 下运行：
    python main.py serve
    python main.py get SP001
    python main.py list --category 数码 --max-price 200
    python main.py post SP003 --quantity 2
    python main.py auth
    python main.py stream "机械键盘 九成新"
    python main.py slow
    python main.py errors
"""

from __future__ import annotations

import argparse
import logging
import time
from collections.abc import Callable

import requests

from api_client import (
    ApiError,
    action_for,
    get_item,
    get_item_with_meta,
    get_lab_slow_with_meta,
    get_lab_status,
    list_items,
    preview_order,
    preview_order_with_meta,
    stream_echo,
)
from config import api_key, load_env_file
from server import create_server


def cmd_serve(args: argparse.Namespace) -> int:
    httpd = create_server(port=args.port)
    host, port = httpd.server_address[:2]
    print(f"教学服务已启动：http://{host}:{port}")
    print("另开一个终端运行客户端；Ctrl+C 停止。")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止。")
    finally:
        httpd.server_close()
    return 0


def cmd_get(args: argparse.Namespace) -> int:
    item, status, content_type = get_item_with_meta(args.item_id)
    print(f"status={status} content_type={content_type}")
    print(f"item_id={item['item_id']} title={item['title']}")
    print(
        f"price_yuan={item['price_yuan']} condition={item['condition']} category={item['category']}"
    )
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    data = list_items(
        category=args.category,
        max_price_yuan=args.max_price_yuan,
        limit=args.limit,
        offset=args.offset,
    )
    print(f"total={data['total']} limit={data['limit']} offset={data['offset']}")
    for item in data["items"]:
        print(
            f"{item['item_id']}  {item['title']}  {item['price_yuan']} 元  "
            f"{item['condition']}  {item['category']}"
        )
    return 0


def cmd_post(args: argparse.Namespace) -> int:
    result, status = preview_order_with_meta(args.item_id, args.quantity)
    print(f"status={status} item_id={result['item_id']} quantity={result['quantity']}")
    print(f"unit_price_yuan={result['unit_price_yuan']} total_yuan={result['total_yuan']}")
    return 0


def cmd_auth(args: argparse.Namespace) -> int:
    real_key = api_key()
    if not real_key:
        print("先在 .env 里设置 SHIGUANG_API_KEY，再跑 auth；见 README。")
        return 1
    cases = [("不带 key", ""), ("错 key", "wrong-key"), ("正确 key", real_key)]
    for label, key in cases:
        try:
            result = preview_order("SP003", 2, key=key)
            print(f"{label}: 200 total_yuan={result['total_yuan']}")
        except ApiError as exc:
            print(f"{label}: {exc.status} {exc.code}")
    return 0


def cmd_stream(args: argparse.Namespace) -> int:
    started = time.perf_counter()
    for event in stream_echo(args.text):
        elapsed = time.perf_counter() - started
        if isinstance(event, str):
            print(f"[{elapsed:5.2f}s] {event}")
        else:
            print(f"[{elapsed:5.2f}s] #{event['index']} {event['delta']!r}")
    return 0


def cmd_slow(args: argparse.Namespace) -> int:
    try:
        result, status = get_lab_slow_with_meta(args.seconds, args.timeout)
    except requests.Timeout:
        print(f"Timeout：服务端 sleep {args.seconds} 秒，客户端只等 {args.timeout} 秒")
        return 1
    print(f"status={status} slept_seconds={result['slept_seconds']}")
    return 0


def cmd_errors(args: argparse.Namespace) -> int:
    cases: list[tuple[str, Callable[[], object]]] = [
        ("400 参数错", lambda: list_items(limit=0)),
        ("404 商品不存在", lambda: get_item("SP999")),
    ]
    if api_key():
        cases.append(("409 面议", lambda: preview_order("SP007", 1)))
    else:
        print("409 面议：未配置 key，跳过；配好 .env 后重跑。")
    cases.extend(
        [
            ("429 请求太快", lambda: get_lab_status(429)),
            ("500 服务端错误", lambda: get_lab_status(500)),
        ]
    )
    for label, call in cases:
        try:
            call()
            print(f"{label}: 意外成功（教学开关应返回错误）")
        except ApiError as exc:
            print(f"{label}: {exc.status} {exc.code} -> {action_for(exc.status)}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="main.py", description="第 23 章 HTTP/API 教学客户端")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="启动本机教学服务")
    serve.add_argument("--port", type=int, default=8765)
    serve.set_defaults(func=cmd_serve)

    get = sub.add_parser("get", help="查一件商品")
    get.add_argument("item_id")
    get.set_defaults(func=cmd_get)

    listing = sub.add_parser("list", help="按品类/价格上限列商品")
    listing.add_argument("--category")
    listing.add_argument("--max-price", type=int, dest="max_price_yuan")
    listing.add_argument("--limit", type=int, default=20)
    listing.add_argument("--offset", type=int, default=0)
    listing.set_defaults(func=cmd_list)

    post = sub.add_parser("post", help="算一件商品的小计（需要 key）")
    post.add_argument("item_id")
    post.add_argument("--quantity", type=int, default=1)
    post.set_defaults(func=cmd_post)

    auth = sub.add_parser("auth", help="演示不带 key/错 key/正确 key")
    auth.set_defaults(func=cmd_auth)

    stream = sub.add_parser("stream", help="读一次 SSE 回显流")
    stream.add_argument("text")
    stream.set_defaults(func=cmd_stream)

    slow = sub.add_parser("slow", help="请求 /lab/slow，观察超时")
    slow.add_argument("--seconds", type=float, default=3.0)
    slow.add_argument("--timeout", type=float, default=1.0)
    slow.set_defaults(func=cmd_slow)

    errors = sub.add_parser("errors", help="跑 400/404/409/429/500 并给出动作")
    errors.set_defaults(func=cmd_errors)
    return parser


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    load_env_file()
    args = build_parser().parse_args()
    try:
        return int(args.func(args))
    except ApiError as exc:
        print(f"请求失败：{exc}")
        print(f"下一步：{action_for(exc.status)}")
        return 1
    except requests.RequestException as exc:
        print(f"网络/超时失败：{type(exc).__name__}")
        print("先确认教学服务已启动、base URL 与端口正确；分层排查见正文 §2。")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
