from __future__ import annotations

import os

import pytest

import hf_demo

pytestmark = pytest.mark.network


@pytest.mark.skipif(
    os.environ.get("RUN_HF_TESTS") != "1",
    reason="网络测试默认跳过；设 RUN_HF_TESTS=1 且本机可访问 HuggingFace 后再跑",
)
def test_qwen_tokenizer_loads() -> None:
    tokenizer = hf_demo.load_tokenizer("Qwen/Qwen2.5-0.5B", revision="main")
    ids = tokenizer.encode("机械键盘", add_special_tokens=False)
    assert len(ids) > 0
    assert tokenizer.vocab_size > 1000


@pytest.mark.skipif(
    os.environ.get("RUN_HF_TESTS") != "1",
    reason="网络测试默认跳过；设 RUN_HF_TESTS=1 且本机可访问 HuggingFace 后再跑",
)
def test_tiny_model_has_input_embeddings() -> None:
    model = hf_demo.load_model("ckiplab/bert-tiny-chinese", revision="main")
    embedding = model.get_input_embeddings()
    assert embedding is not None
    assert embedding.weight.ndim == 2
