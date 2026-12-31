from __future__ import annotations

import json

import requests

from demo_server import serve


def _post(url: str, payload: dict, *, stream: bool = False):
    return requests.post(
        f"{url}/v1/chat/completions",
        json=payload,
        timeout=5,
        stream=stream,
    )


def _payload(text: str = "SP001 还在吗？", *, stream: bool = False) -> dict:
    return {
        "model": "teaching-chat",
        "messages": [{"role": "user", "content": text}],
        "temperature": 0.0,
        "max_tokens": 128,
        "stream": stream,
    }


def test_health(base_url: str) -> None:
    response = requests.get(f"{base_url}/health", timeout=2)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_path(base_url: str) -> None:
    response = requests.get(f"{base_url}/unknown", timeout=2)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_chat_completion_shape(base_url: str) -> None:
    response = _post(base_url, _payload("SP007 多少钱？"))
    assert response.status_code == 200
    body = response.json()
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert "SP007" in body["choices"][0]["message"]["content"]
    assert "面议" in body["choices"][0]["message"]["content"]
    assert body["usage"]["prompt_tokens"] > 0
    assert body["usage"]["completion_tokens"] > 0


def test_sensitive_words_go_to_human(base_url: str) -> None:
    body = _post(base_url, _payload("SP001 能退款吗？")).json()
    content = body["choices"][0]["message"]["content"]
    assert "人工客服" in content
    assert "挂牌价" not in content


def test_personal_info_goes_to_human(base_url: str) -> None:
    body = _post(base_url, _payload("我的个人信息会被保存吗？")).json()
    content = body["choices"][0]["message"]["content"]
    assert "人工客服" in content
    assert "挂牌价" not in content


def test_follow_up_uses_history(base_url: str) -> None:
    messages = [
        {"role": "user", "content": "SP001 还在吗？"},
        {"role": "assistant", "content": "SP001 机械键盘，九成新，300 元。"},
        {"role": "user", "content": "能便宜点吗？"},
    ]
    payload = {"model": "teaching-chat", "messages": messages}
    content = _post(base_url, payload).json()["choices"][0]["message"]["content"]
    assert "SP001" in content
    assert "议价" in content


def test_sp001_reply_has_markdown_emphasis_and_code(base_url: str) -> None:
    body = _post(base_url, _payload("SP001 还在吗？")).json()
    content = body["choices"][0]["message"]["content"]
    assert "**SP001**" in content
    assert "```text" in content


def test_stream_shape(base_url: str) -> None:
    response = _post(base_url, _payload(stream=True), stream=True)
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("text/event-stream")
    lines = [line for line in response.iter_lines(decode_unicode=True) if line]
    events = [json.loads(line[len("data: ") :]) for line in lines if line.startswith("data: {")]
    assert events[0]["object"] == "chat.completion.chunk"
    assert events[0]["choices"][0]["delta"]["role"] == "assistant"
    content = "".join(
        event["choices"][0]["delta"].get("content", "") for event in events if event.get("choices")
    )
    assert "SP001" in content
    assert "data: [DONE]" in lines


def test_429_includes_retry_after() -> None:
    with serve(port=0, fail_mode="429", fail_times=0) as url:
        response = _post(url, _payload())
    assert response.status_code == 429
    assert response.headers["Retry-After"] == "1"
    assert response.json()["error"]["code"] == "rate_limited"


def test_fail_times_recovers_after_n_requests() -> None:
    with serve(port=0, fail_mode="401", fail_times=1) as url:
        first = _post(url, _payload())
        second = _post(url, _payload())
    assert first.status_code == 401
    assert second.status_code == 200


def test_fail_times_zero_is_continuous() -> None:
    with serve(port=0, fail_mode="403", fail_times=0) as url:
        first = _post(url, _payload())
        second = _post(url, _payload())
    assert first.status_code == 403
    assert second.status_code == 403


def test_bad_json_returns_non_json() -> None:
    with serve(port=0, fail_mode="bad_json", fail_times=0) as url:
        response = _post(url, _payload())
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("text/html")


def test_not_sse_returns_json() -> None:
    with serve(port=0, fail_mode="not_sse", fail_times=0) as url:
        response = _post(url, _payload(stream=True), stream=True)
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("application/json")
    assert response.headers["Connection"] == "close"
    assert "SP001" in response.json()["choices"][0]["message"]["content"]


def test_not_sse_fallback_does_not_traceback(capfd) -> None:
    with serve(port=0, fail_mode="not_sse", fail_times=0) as url:
        first = _post(url, _payload(stream=True), stream=True)
        first.close()
        second = _post(url, _payload())
        assert second.status_code == 200
    captured = capfd.readouterr()
    assert "Traceback" not in captured.err


def test_bad_shape_stream_has_no_choices() -> None:
    with serve(port=0, fail_mode="bad_shape", fail_times=0) as url:
        response = _post(url, _payload(stream=True), stream=True)
        lines = [line for line in response.iter_lines(decode_unicode=True) if line]
    assert response.status_code == 200
    first_event = json.loads(lines[0][len("data: ") :])
    assert "choices" not in first_event


def test_cut_stream_has_no_done() -> None:
    with serve(port=0, fail_mode="cut", fail_times=0) as url:
        response = _post(url, _payload(stream=True), stream=True)
        lines = [line for line in response.iter_lines(decode_unicode=True) if line]
    assert response.status_code == 200
    assert any(line.startswith("data: {") for line in lines)
    assert "data: [DONE]" not in lines
