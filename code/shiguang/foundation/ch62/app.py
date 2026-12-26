"""第 26 章：流式聊天页面。

终端 A：python demo_server.py --port 8768 --delay 0.03
终端 B：streamlit run app.py --server.address 127.0.0.1
"""

from __future__ import annotations

import streamlit as st

import config
import state
from chat_client import chat, chat_stream
from errors import ChatError, user_hint
from logging_setup import get_logger, log_event, setup_logging

config.load_env_file()

st.set_page_config(
    page_title="拾光集市 · 客服对话（流式教学）",
    page_icon="💬",
    layout="centered",
)

problems = config.validate()
if problems:
    st.error("配置有问题，应用没有启动：")
    for problem in problems:
        st.markdown(f"- {problem}")
    st.caption("改好 `.env` 或环境变量后，重启 `streamlit run app.py --server.address 127.0.0.1`。")
    st.stop()

setup_logging(config.log_level())
logger = get_logger(__name__)

if "messages" not in st.session_state:
    st.session_state.messages = state.new_messages()

messages = st.session_state.messages
awaiting = state.last_role(messages) == "user"
if not awaiting and "retry_turn" in st.session_state:
    del st.session_state["retry_turn"]
retrying = awaiting and "retry_turn" in st.session_state
pending_code = st.session_state["pending_code"] if "pending_code" in st.session_state else ""
truncated_pending = pending_code == "truncated"
filtered_pending = pending_code == "filtered"


def clear_pending() -> None:
    for key in ("pending_partial", "pending_error", "pending_code"):
        if key in st.session_state:
            del st.session_state[key]


def usage_label() -> str:
    return "usage（教学估算）" if config.chat_model() == "teaching-chat" else "usage"


def clear_notice() -> None:
    if "turn_notice" in st.session_state:
        del st.session_state["turn_notice"]


def set_notice(text: str) -> None:
    st.session_state.turn_notice = text


def fail_turn(message: str, partial: str = "", code: str = "") -> None:
    """把失败/断流留在页面上，并重跑以启用侧栏重试与禁用输入框。"""
    clear_notice()
    st.session_state.pending_partial = partial
    st.session_state.pending_error = message
    st.session_state.pending_code = code
    st.rerun()


with st.sidebar:
    st.header("会话")
    st.caption(f"后端：{config.chat_base()}")
    st.caption(f"模型：{config.chat_model()}")
    st.caption(f"流式：{'开' if config.stream_enabled() else '关'}；重试：{config.retry_max()} 次")
    st.caption("流式不返回用量；非流式才显示 usage。")
    st.caption("单用户、本地运行；历史只在当前浏览器会话。")
    if st.button("清空对话"):
        st.session_state.messages = state.clear_messages()
        if "retry_turn" in st.session_state:
            del st.session_state["retry_turn"]
        clear_pending()
        clear_notice()
        st.rerun()
    if st.button("重试上一条", disabled=not awaiting or truncated_pending or filtered_pending):
        st.session_state.retry_turn = True
        st.rerun()
    regenerable = state.can_regenerate(messages)
    if st.button(
        "重新生成上一条",
        disabled=not regenerable,
        help="去掉最后一条 assistant，用同一条 user 重新请求",
    ):
        st.session_state.messages = state.drop_last_assistant(messages)
        st.session_state.retry_turn = True
        clear_pending()
        clear_notice()
        st.rerun()
    st.download_button(
        "导出对话（Markdown）",
        data=state.export_markdown(messages),
        file_name="chat.md",
        mime="text/markdown",
        disabled=not state.visible_messages(messages),
        help="导出当前 user/assistant 历史为 chat.md，不含 system",
    )

st.title("拾光集市 · 客服对话")
st.caption("教学演示：回答来自本地教学回放服务或第 15 章的 Ollama；不构成平台承诺。")


def run_assistant() -> None:
    """对当前 messages 的最后一条 user 生成 assistant；成功才追加历史。"""
    messages = st.session_state.messages
    with st.chat_message("assistant"):
        if not config.stream_enabled():
            with st.spinner("正在回复…"):
                try:
                    result = chat(messages)
                except ChatError as exc:
                    fail_turn(user_hint(exc), code=exc.code)
                    return
                if not result.text.strip():
                    fail_turn("模型返回了空内容。")
                    return
                st.markdown(result.text)
                st.session_state.messages = state.append_assistant(messages, result.text)
                clear_pending()
                if result.prompt_tokens or result.completion_tokens:
                    set_notice(
                        f"{usage_label()}：prompt={result.prompt_tokens} "
                        f"completion={result.completion_tokens}"
                    )
                else:
                    clear_notice()
                st.rerun()
            return

        placeholder = st.empty()
        retry_slot = st.empty()
        acc = ""

        def on_retry(attempt: int, exc: ChatError, wait_s: float) -> None:
            retry_slot.caption(f"第 {attempt} 次尝试失败（{exc.code}），{wait_s:.1f}s 后重试…")

        try:
            for delta in chat_stream(messages, on_retry=on_retry):
                acc += delta
                placeholder.markdown(acc + "▌")
        except ChatError as exc:
            retry_slot.empty()
            if not acc and exc.code in {"not_sse", "bad_shape"}:
                log_event(logger, "ui.fallback", fallback_from=exc.code)
                try:
                    result = chat(messages)
                except ChatError as fallback_exc:
                    fail_turn(user_hint(fallback_exc), code=fallback_exc.code)
                    return
                if not result.text.strip():
                    fail_turn("模型返回了空内容。")
                    return
                placeholder.markdown(result.text)
                st.session_state.messages = state.append_assistant(messages, result.text)
                clear_pending()
                notice = "当前端点流式不可用，已改用整段返回。"
                if result.prompt_tokens or result.completion_tokens:
                    notice += (
                        f" {usage_label()}：prompt={result.prompt_tokens} "
                        f"completion={result.completion_tokens}"
                    )
                set_notice(notice)
                st.rerun()
                return
            fail_turn(user_hint(exc), partial=acc, code=exc.code)
            return

        retry_slot.empty()
        if not acc.strip():
            fail_turn("模型没有返回内容。")
            return
        placeholder.markdown(acc)
        st.session_state.messages = state.append_assistant(messages, acc)
        clear_pending()
        set_notice("流式不返回用量；成本核算见第 15/24 章。")
        st.rerun()


prompt = st.chat_input(
    "先重试上一条或清空对话…" if awaiting else "问问 SP001 的成色或价格…",
    disabled=awaiting,
)
text = prompt.strip() if prompt else ""

history = state.visible_messages(messages)
if not history and not text and not awaiting:
    st.markdown("### 从一件商品开始")
    st.markdown("- SP001 还在吗？\n- SP001 成色怎么样？\n- SP001 能便宜点吗？")

for message in history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if "turn_notice" in st.session_state:
    st.caption(st.session_state["turn_notice"])

if "pending_error" in st.session_state and not retrying:
    with st.chat_message("assistant"):
        if "pending_partial" in st.session_state:
            partial = st.session_state["pending_partial"]
        else:
            partial = ""
        if truncated_pending:
            if partial:
                st.markdown(partial)
                st.warning(
                    f"{st.session_state.pending_error} "
                    "已到内容只保留在页面上，未写入历史；请调大 "
                    "SHIGUANG_MAX_OUTPUT_TOKENS 或缩短问题后清空重发，"
                    "不要直接重试同一上限。"
                )
            else:
                st.error(f"调用失败：{st.session_state.pending_error}")
                st.caption(
                    "请调大 SHIGUANG_MAX_OUTPUT_TOKENS 或缩短问题后清空重发；重试同一上限不会成功。"
                )
        elif partial:
            st.markdown(partial)
            if filtered_pending:
                st.warning(
                    f"{st.session_state.pending_error} "
                    "已到内容只保留在页面上，未写入历史；换个说法或清空重发，不要直接重试。"
                )
            else:
                st.warning(
                    f"{st.session_state.pending_error} "
                    "已到内容只保留在页面上，未写入历史；可点侧栏“重试上一条”，"
                    "或把 SHIGUANG_STREAM 设为 0 再试。"
                )
        else:
            st.error(f"调用失败：{st.session_state.pending_error}")
            st.caption("失败不会追加假 assistant；修好服务或配置后点侧栏“重试上一条”。")

if text:
    st.session_state.messages = state.append_user(messages, text)
    if "retry_turn" in st.session_state:
        del st.session_state["retry_turn"]
    clear_pending()
    clear_notice()
    with st.chat_message("user"):
        st.markdown(text)
    run_assistant()
elif awaiting and "retry_turn" in st.session_state:
    del st.session_state["retry_turn"]
    clear_pending()
    clear_notice()
    run_assistant()

st.caption("教学演示；F5/新标签页会开新会话，历史会丢失。")
