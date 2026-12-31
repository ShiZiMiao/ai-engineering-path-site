"""第 25 章：Streamlit 网页聊天应用。

运行前先在另一个终端启动教学回放服务：
    python demo_server.py --port 8767
再运行：
    streamlit run app.py --server.address 127.0.0.1
"""

from __future__ import annotations

import streamlit as st

import config
import state
from chat_client import ChatError, chat

config.load_env_file()

st.set_page_config(
    page_title="拾光集市 · 客服对话（教学）",
    page_icon="💬",
    layout="centered",
)

if "messages" not in st.session_state:
    st.session_state.messages = state.new_messages()

with st.sidebar:
    st.header("会话")
    st.caption(f"后端：{config.chat_base()}")
    st.caption(f"模型：{config.chat_model()}")
    st.caption("单用户、本地运行；历史只在当前浏览器会话。")
    if st.button("清空对话"):
        st.session_state.messages = state.clear_messages()
        st.rerun()

st.title("拾光集市 · 客服对话")
st.caption("教学演示：回答来自本地教学回放服务或第 15 章的 Ollama；不构成平台承诺。")

prompt = st.chat_input("问问 SP001 的成色或价格…")
text = prompt.strip() if prompt else ""

history = state.visible_messages(st.session_state.messages)
if not history and not text:
    st.markdown("### 从一件商品开始")
    st.markdown("- SP001 还在吗？\n- SP001 成色怎么样？\n- SP001 能便宜点吗？")

for message in history:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if text:
    st.session_state.messages = state.append_user(st.session_state.messages, text)
    with st.chat_message("user"):
        st.markdown(text)
    with st.chat_message("assistant"):
        with st.spinner("正在回复…"):
            try:
                result = chat(st.session_state.messages)
            except ChatError as exc:
                st.error(f"调用失败：{exc}")
                st.caption("检查 demo_server 是否在运行，或 .env 的 base/model 是否正确。")
            else:
                if not result.text.strip():
                    st.error("模型返回了空内容；未追加到历史。")
                else:
                    st.markdown(result.text)
                    st.session_state.messages = state.append_assistant(
                        st.session_state.messages, result.text
                    )
                    if result.prompt_tokens or result.completion_tokens:
                        label = (
                            "usage（教学估算）"
                            if config.chat_model() == "teaching-chat"
                            else "usage"
                        )
                        st.caption(
                            f"{label}：prompt={result.prompt_tokens} "
                            f"completion={result.completion_tokens}"
                        )

st.caption("教学演示；F5/新标签页会开新会话，历史会丢失。")
