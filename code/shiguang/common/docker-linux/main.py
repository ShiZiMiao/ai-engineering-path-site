"""docker-linux 公共源 CLI：config / image / proxy / health / release / storage。

默认参数指向 fixtures/ 里的**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。
退出码：0 仅 status="ok"（全通过）；1 任一 fail，或 status 为 ok_with_skip / skip（跳过不算通过）；
2 参数/输入/契约错误。不调用 Docker、不连接真实数据库、不访问外网；health --url 只允许本机回环。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from common import CheckError, exit_code_for, load_contract
from config_check import run_config
from health_check import run_health
from image_check import run_image
from proxy_check import run_proxy
from release_check import run_release
from storage_check import run_storage

BASE = Path(__file__).resolve().parent
FIXTURES = BASE / "fixtures"
DEFAULT_CONTRACT = str(FIXTURES / "contract.json")
DEFAULT_CONFIG = str(FIXTURES / "fixture_config.json")
DEFAULT_ENV_EXAMPLE = str(FIXTURES / "fixture_env.example")
DEFAULT_DOCKERFILE = str(FIXTURES / "fixture_Dockerfile")
DEFAULT_DOCKERIGNORE = str(FIXTURES / "fixture_dockerignore")
DEFAULT_PROXY = str(FIXTURES / "fixture_proxy.json")
DEFAULT_HEALTH = str(FIXTURES / "fixture_health.json")
DEFAULT_RELEASE = str(FIXTURES / "fixture_release.json")
DEFAULT_STORAGE = str(FIXTURES / "fixture_storage_plan.json")


def _print_json(data: dict[str, Any]) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _finish(result: dict[str, Any], out: str | None) -> int:
    if out:
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    _print_json(result)
    return exit_code_for(result)


def cmd_config(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_config(args.config, args.env_example, args.env, contract)
    return _finish(result, args.out)


def cmd_image(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_image(args.dockerfile, args.dockerignore, args.tag, contract)
    return _finish(result, args.out)


def cmd_proxy(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_proxy(args.proxy, contract)
    return _finish(result, args.out)


def cmd_health(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_health(args.fixture, args.url, contract)
    return _finish(result, args.out)


def cmd_release(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_release(args.release, contract)
    return _finish(result, args.out)


def cmd_storage(args: argparse.Namespace) -> int:
    contract = load_contract(args.contract)
    result = run_storage(args.plan, contract)
    return _finish(result, args.out)


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--contract", default=DEFAULT_CONTRACT, help="契约路径（默认 fixtures/contract.json）")
    parser.add_argument("--out", default=None, help="可选：把结果 JSON 写到该路径")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="docker-linux 公共源 CLI（测试夹具，不是数据集）")
    sub = parser.add_subparsers(dest="command", required=True)

    cfg = sub.add_parser("config", help="配置与密钥检查（必需键、引用名、密钥扫描、.env.example）")
    cfg.add_argument("--config", default=DEFAULT_CONFIG)
    cfg.add_argument("--env-example", default=DEFAULT_ENV_EXAMPLE)
    cfg.add_argument("--env", default=None, help="可选：环境变量值文件；缺省时 env_values 为 skip")
    _add_common(cfg)
    cfg.set_defaults(func=cmd_config)

    img = sub.add_parser("image", help="镜像构建清单静态校验（无 Docker）")
    img.add_argument("--dockerfile", default=DEFAULT_DOCKERFILE)
    img.add_argument("--dockerignore", default=DEFAULT_DOCKERIGNORE)
    img.add_argument("--tag", default=None, help="镜像标签/版本；缺省时读 Dockerfile 的 image-tag 注释")
    _add_common(img)
    img.set_defaults(func=cmd_image)

    proxy = sub.add_parser("proxy", help="反向代理与 HTTPS 配置静态校验")
    proxy.add_argument("--proxy", default=DEFAULT_PROXY)
    _add_common(proxy)
    proxy.set_defaults(func=cmd_proxy)

    health = sub.add_parser("health", help="进程与本机回环服务健康检查（--fixture 或 --url）")
    health.add_argument("--fixture", default=None)
    health.add_argument("--url", default=None, help="只允许 http://127.0.0.1 或 http://localhost")
    _add_common(health)
    health.set_defaults(func=cmd_health)

    release = sub.add_parser("release", help="发布门禁与回滚检查")
    release.add_argument("--release", default=DEFAULT_RELEASE)
    _add_common(release)
    release.set_defaults(func=cmd_release)

    storage = sub.add_parser("storage", help="存储上线切换检查单（不连接真实数据库）")
    storage.add_argument("--plan", default=DEFAULT_STORAGE)
    _add_common(storage)
    storage.set_defaults(func=cmd_storage)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "health" and args.fixture is None and args.url is None:
        args.fixture = DEFAULT_HEALTH
    try:
        return int(args.func(args))
    except CheckError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
