from __future__ import annotations

import requests


def test_health(base_url: str) -> None:
    response = requests.get(f"{base_url}/health", timeout=2)
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_path(base_url: str) -> None:
    response = requests.get(f"{base_url}/unknown", timeout=2)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_chat_completion_shape(base_url: str) -> None:
    response = requests.post(
        f"{base_url}/v1/chat/completions",
        json={
            "model": "teaching-chat",
            "messages": [{"role": "user", "content": "SP007 多少钱？"}],
            "temperature": 0.0,
            "max_tokens": 128,
        },
        timeout=2,
    )
    assert response.status_code == 200
    body = response.json()
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert "SP007" in body["choices"][0]["message"]["content"]
    assert "面议" in body["choices"][0]["message"]["content"]
    assert body["usage"]["prompt_tokens"] > 0
    assert body["usage"]["completion_tokens"] > 0


def test_sensitive_words_go_to_human(base_url: str) -> None:
    response = requests.post(
        f"{base_url}/v1/chat/completions",
        json={
            "model": "teaching-chat",
            "messages": [{"role": "user", "content": "SP001 能退款吗？"}],
        },
        timeout=2,
    )
    content = response.json()["choices"][0]["message"]["content"]
    assert "人工客服" in content
    assert "挂牌价" not in content


def test_personal_info_goes_to_human(base_url: str) -> None:
    response = requests.post(
        f"{base_url}/v1/chat/completions",
        json={
            "model": "teaching-chat",
            "messages": [{"role": "user", "content": "我的个人信息会被保存吗？"}],
        },
        timeout=2,
    )
    content = response.json()["choices"][0]["message"]["content"]
    assert "人工客服" in content
    assert "挂牌价" not in content


def test_follow_up_uses_history(base_url: str) -> None:
    messages = [
        {"role": "user", "content": "SP001 还在吗？"},
        {"role": "assistant", "content": "SP001 机械键盘，九成新，300 元。"},
        {"role": "user", "content": "能便宜点吗？"},
    ]
    response = requests.post(
        f"{base_url}/v1/chat/completions",
        json={"model": "teaching-chat", "messages": messages},
        timeout=2,
    )
    content = response.json()["choices"][0]["message"]["content"]
    assert "SP001" in content
    assert "议价" in content

    messages += [
        {"role": "assistant", "content": content},
        {"role": "user", "content": "成色怎么样？"},
    ]
    response = requests.post(
        f"{base_url}/v1/chat/completions",
        json={"model": "teaching-chat", "messages": messages},
        timeout=2,
    )
    content = response.json()["choices"][0]["message"]["content"]
    assert "SP001" in content
    assert "成色" in content


def test_sp001_reply_has_markdown_emphasis_and_code(base_url: str) -> None:
    response = requests.post(
        f"{base_url}/v1/chat/completions",
        json={
            "model": "teaching-chat",
            "messages": [{"role": "user", "content": "SP001 还在吗？"}],
        },
        timeout=2,
    )
    content = response.json()["choices"][0]["message"]["content"]
    assert "**SP001**" in content
    assert "```text" in content
