"""第 24 章 CLI：教学服务、问答、多轮、token 预算、抽取、评测、护栏。"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager

import model_server
from chat_client import ChatError, chat
from config import load_env_file
from context import ContextBudgetError, estimate_messages, fit_history
from eval_prompts import print_metrics, run_live, run_replay
from extract import extract_with_retry
from guard import check_output, contains_injection, redact_pii
from prompts import build_messages


@contextmanager
def temporary_base(mode: str) -> Iterator[str]:
    """起一个临时教学服务，把 SHIGUANG_CHAT_BASE 指过去，结束后恢复。"""
    old = os.environ.get("SHIGUANG_CHAT_BASE")
    with model_server.serve(port=0, mode=mode) as url:
        os.environ["SHIGUANG_CHAT_BASE"] = url
        try:
            yield url
        finally:
            if old is None:
                os.environ.pop("SHIGUANG_CHAT_BASE", None)
            else:
                os.environ["SHIGUANG_CHAT_BASE"] = old


def apply_base(base: str | None) -> None:
    if base:
        os.environ["SHIGUANG_CHAT_BASE"] = base.rstrip("/")


def system_for(args: argparse.Namespace) -> dict[str, str]:
    if args.system:
        return {"role": "system", "content": args.system}
    return build_messages("", version=args.prompt)[0]


def cmd_serve(args: argparse.Namespace) -> int:
    return model_server.run_forever(mode=args.mode, port=args.port)


def cmd_ask(args: argparse.Namespace) -> int:
    apply_base(args.base)
    messages = build_messages(args.text, version=args.prompt)
    if args.system:
        messages[0]["content"] = args.system
    print("request_messages=" + json.dumps(messages, ensure_ascii=False))
    result = chat(messages)
    print(f"assistant: {result.text}")
    print(
        f"usage: prompt={result.prompt_tokens} "
        f"completion={result.completion_tokens} "
        f"total={result.prompt_tokens + result.completion_tokens}"
    )
    print(f"messages={len(messages)}")
    return 0


def cmd_chat(args: argparse.Namespace) -> int:
    apply_base(args.base)
    system = system_for(args)
    messages = [system]
    print("输入空行或 exit 结束；每轮会打印当前消息数组。")
    while True:
        try:
            text = input("user> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text or text.lower() == "exit":
            break

        if args.no_history:
            current = [system, {"role": "user", "content": text}]
        else:
            current = messages + [{"role": "user", "content": text}]

        print("messages=" + json.dumps(current, ensure_ascii=False))
        result = chat(current)
        print(f"assistant: {result.text}")
        print(
            f"messages={len(current)} prompt={result.prompt_tokens} "
            f"completion={result.completion_tokens}"
        )
        if not args.no_history:
            messages = current + [{"role": "assistant", "content": result.text}]
    return 0


def cmd_tokens(args: argparse.Namespace) -> int:
    turns = [
        "SP001 还在吗？",
        "能便宜点吗？260 行不行？",
        "那成色怎么样？",
        "SP003 呢？多少钱？",
        "SP003 450 能少点吗？",
        "好，我再看看。",
    ]
    system = build_messages("", version=args.prompt)[0]
    messages = [system]
    print("turn prompt completion total messages")
    total = 0
    with temporary_base("normal"):
        for index, text in enumerate(turns[: args.turns], start=1):
            current = messages + [{"role": "user", "content": text}]
            if args.max_prompt_tokens is not None:
                current, dropped = fit_history(current, args.max_prompt_tokens)
                if dropped:
                    print(f"  clipped dropped={dropped} messages={len(current)}")
            result = chat(current)
            total += result.prompt_tokens + result.completion_tokens
            print(
                f"{index:>4} {result.prompt_tokens:>6} {result.completion_tokens:>10} "
                f"{result.prompt_tokens + result.completion_tokens:>5} {len(current):>8}"
            )
            messages = current + [{"role": "assistant", "content": result.text}]
    print(f"estimated_total_tokens={total}")
    print(f"final_messages={len(messages)} estimated_prompt_tokens={estimate_messages(messages)}")
    return 0


def cmd_extract(args: argparse.Namespace) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        with temporary_base(args.mode):
            result = extract_with_retry(args.text, version=args.prompt)
    except ChatError as exc:
        print(f"调用失败：{exc}")
        print("extract 会起临时教学服务；检查 --mode 与端口是否被占用。")
        return 1

    inquiry = result.inquiry
    print(f"redacted_input={result.safe_text}")
    for attempt in result.attempts_log:
        print(f"attempt {attempt.number} input_user={attempt.input_user}")
        print(f"attempt {attempt.number} output={attempt.raw_output}")
        if attempt.error:
            print(f"attempt {attempt.number} error={attempt.error}")
    print(
        f"result: item_id={inquiry.item_id} intent={inquiry.intent} "
        f"budget_yuan={inquiry.budget_yuan} needs_human={inquiry.needs_human} "
        f"attempts={result.attempts} fallback={result.fallback}"
    )
    if result.error:
        print(f"last_error: {result.error}")
    return 0


def cmd_eval(args: argparse.Namespace) -> int:
    try:
        result = (
            run_live(args.prompt, args.split) if args.live else run_replay(args.prompt, args.split)
        )
    except ChatError as exc:
        print(f"调用失败：{exc}")
        print("--live 需要把 SHIGUANG_CHAT_BASE 指到一个真实端点；离线回放不要加 --live。")
        return 1
    print_metrics(args.prompt, result)
    if args.live:
        print(f"recorded={result['recorded']}")
        print("真实模型读数随模型/版本/参数变化；未实跑时请标“未实跑/待读者自测”。")
    return 0


def cmd_guard(args: argparse.Namespace) -> int:
    if args.text:
        print(f"redacted={redact_pii(args.text)}")
        print(f"injection={contains_injection(args.text)}")
    if args.output:
        result = check_output(args.output)
        print(f"guard={'ok' if result.ok else 'block'}")
        if result.reasons:
            print("reasons=" + "；".join(result.reasons))
    if not args.text and not args.output:
        print("至少给一个 --text 或 --output")
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 24 章：提示与消息")
    sub = parser.add_subparsers(dest="command", required=True)

    serve = sub.add_parser("serve", help="启动教学对话服务")
    serve.add_argument("--mode", choices=model_server.MODES, default="normal")
    serve.add_argument("--port", type=int, default=8766, help="默认 8766；被占用时换一个")
    serve.set_defaults(func=cmd_serve)

    ask = sub.add_parser("ask", help="问一次")
    ask.add_argument("text")
    ask.add_argument("--prompt", choices=("v1", "v2"), default="v2")
    ask.add_argument("--system", default="", help="覆盖 system prompt，便于观察角色影响")
    ask.add_argument("--base", default="", help="覆盖 SHIGUANG_CHAT_BASE（端口不同时用）")
    ask.set_defaults(func=cmd_ask)

    chat_cmd = sub.add_parser("chat", help="多轮对话")
    chat_cmd.add_argument("--no-history", action="store_true", help="不发送历史")
    chat_cmd.add_argument("--prompt", choices=("v1", "v2"), default="v2")
    chat_cmd.add_argument("--system", default="", help="覆盖 system prompt")
    chat_cmd.add_argument("--base", default="", help="覆盖 SHIGUANG_CHAT_BASE")
    chat_cmd.set_defaults(func=cmd_chat)

    tokens = sub.add_parser("tokens", help="6 轮 token 预算演示")
    tokens.add_argument("--turns", type=int, default=6)
    tokens.add_argument("--prompt", choices=("v1", "v2"), default="v2")
    tokens.add_argument(
        "--max-prompt-tokens",
        type=int,
        default=None,
        help="按预算裁剪历史；太小会报预算错误",
    )
    tokens.set_defaults(func=cmd_tokens)

    extract = sub.add_parser("extract", help="结构化抽取（自带临时教学服务）")
    extract.add_argument("text")
    extract.add_argument("--mode", choices=model_server.MODES, default="normal")
    extract.add_argument("--prompt", choices=("v1", "v2"), default="v2")
    extract.set_defaults(func=cmd_extract)

    evaluate = sub.add_parser("eval", help="提示词评测（默认回放构造输出）")
    evaluate.add_argument("--prompt", choices=("v1", "v2"), default="v2")
    evaluate.add_argument("--split", choices=("all", "dev", "holdout"), default="dev")
    evaluate.add_argument("--live", action="store_true", help="调用真实端点；L3/选做")
    evaluate.set_defaults(func=cmd_eval)

    guard = sub.add_parser("guard", help="PII 脱敏与输出检查")
    guard.add_argument("--text", default="")
    guard.add_argument("--output", default="")
    guard.set_defaults(func=cmd_guard)

    return parser


def main(argv: list[str] | None = None) -> int:
    load_env_file()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ContextBudgetError as exc:
        print(f"预算错误：{exc}")
        return 1
    except ChatError as exc:
        print(f"调用失败：{exc}")
        print("先运行 python main.py serve（另一个终端），再跑 ask/chat。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
