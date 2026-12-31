"""第 26 章：对话错误类型与用户可操作提示。

`ChatError` 只装“哪一层失败、可不可重试、下一步做什么”；
用户看到的提示由 `user_hint()` 统一生成，避免每个页面分支各写一套文案。
"""

from __future__ import annotations


class ChatError(RuntimeError):
    """一次对话调用失败。

    status: HTTP 状态码；连接/读取失败时为 0。
    code: 机器可读的错误分类，如 auth / rate_limited / stream_cut。
    retryable: 只表示“这次失败是否值得再试”，不表示“重试一定成功”。
    stage: request（请求前/连接）、headers（响应头）、stream（流中）。
    retry_after_s: 服务端 `Retry-After` 的秒数，没有则为 None。
    """

    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        retryable: bool = False,
        stage: str = "request",
        retry_after_s: float | None = None,
    ):
        super().__init__(f"{status} {code}: {message}")
        self.status = status
        self.code = code
        self.message = message
        self.retryable = retryable
        self.stage = stage
        self.retry_after_s = retry_after_s


_HINTS: dict[str, str] = {
    "connection_error": "连不上端点。先确认教学服务或 Ollama 在运行，再检查 .env 的 SHIGUANG_CHAT_BASE。",
    "request_error": "请求没有发出去。检查网络、代理与端点地址；这类错误先不要反复重试。",
    "timeout": "等待超时。流式读超时按“两次数据之间”算；先确认服务没卡住，或调大 SHIGUANG_CHAT_TIMEOUT。",
    "auth": "鉴权失败（401）：密钥缺失或无效。检查 SHIGUANG_CHAT_API_KEY；不要把密钥贴到页面或日志。",
    "forbidden": "端点拒绝了这次请求（403）。本地教学服务只把它当注入演示；真实服务要查权限配置。",
    "not_found": "路径不存在（404）。检查 SHIGUANG_CHAT_BASE 是否多写了 /v1，或端点路径是否变了。",
    "bad_request": "请求被拒绝（4xx）。先按接口文档核对字段；这类错误重试不会好。",
    "rate_limited": "被限流（429）。稍后再试；若响应带 Retry-After，就按它等待，但本章把等待封顶 5 秒。",
    "server_error": "服务端错误（5xx）。可以重试；仍失败就查服务日志。",
    "not_json": "响应不是 JSON。检查端点是否返回了 HTML 错误页或代理页面。",
    "bad_shape": "响应形状不对，缺少 choices[0].message.content 或流事件字段。先按接口文档核对。",
    "not_sse": "端点没有返回事件流。页面会尝试整段返回；检查端点是否支持 stream: true。",
    "stream_cut": "连接在结束标记前断了，回复不完整。已收到的内容只留在页面，不写入历史；可以重试。",
    "truncated": "输出被 max_tokens 截断，回复不完整；已到内容只保留上屏、不写入历史。可调大 SHIGUANG_MAX_OUTPUT_TOKENS 或缩短问题。",
}


def known_codes() -> frozenset[str]:
    """客户端能翻译成用户提示的错误码集合；服务端自定义码不在其中。"""
    return frozenset(_HINTS)


def user_hint(exc: ChatError) -> str:
    """把错误翻译成“用户下一步能做什么”，不返回 traceback 或密钥。"""
    hint = _HINTS.get(exc.code)
    if hint:
        return hint
    if exc.status >= 500:
        return "服务端错误（5xx）。可以重试；仍失败就查服务日志。"
    return f"调用失败（{exc.code}）。先看日志里的 status/code，再按接口文档排查。"
