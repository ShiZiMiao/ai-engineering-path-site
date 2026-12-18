"""第 9 章 §5–§6：HuggingFace 最小闭环与模型卡/许可证读取。

`transformers` 只在函数内部 import：`python main.py embed` 与离线测试不会
触发 HuggingFace；`compare`/`hf` 子命令才会联网或读本地缓存。
"""

from __future__ import annotations

import os
from typing import Any, Sequence

QWEN_TOKENIZER_ID = "Qwen/Qwen2.5-0.5B"
GPT2_TOKENIZER_ID = "openai-community/gpt2"
TINY_MODEL_ID = "ckiplab/bert-tiny-chinese"


def _imports() -> tuple[Any, Any, Any]:
    """延迟 import transformers；缺包时给可执行的提示。"""
    try:
        from transformers import AutoModel, AutoTokenizer, pipeline
    except ImportError as exc:  # pragma: no cover - 环境相关
        raise RuntimeError(
            "需要 transformers：在本目录执行 `python -m pip install -r requirements.txt`"
        ) from exc
    return AutoTokenizer, AutoModel, pipeline


def load_tokenizer(
    model_id: str,
    revision: str = "main",
    local_files_only: bool = False,
):
    """加载 tokenizer；正式复现请把 revision 换成模型页的 commit hash。"""
    AutoTokenizer, _, _ = _imports()
    return AutoTokenizer.from_pretrained(
        model_id,
        revision=revision,
        local_files_only=local_files_only,
    )


def load_model(
    model_id: str,
    revision: str = "main",
    local_files_only: bool = False,
):
    """加载模型；CPU 前向即可，不下载 Qwen 0.5B 全量权重。"""
    _, AutoModel, _ = _imports()
    model = AutoModel.from_pretrained(
        model_id,
        revision=revision,
        local_files_only=local_files_only,
    )
    model.eval()
    return model


def compare_tokenizers(
    sentences: Sequence[str],
    qwen_revision: str = "main",
    gpt2_revision: str = "main",
    local_files_only: bool = False,
) -> None:
    """同一批句子在 Qwen 与 GPT-2 tokenizer 下的 token 数。"""
    qwen = load_tokenizer(QWEN_TOKENIZER_ID, qwen_revision, local_files_only)
    gpt2 = load_tokenizer(GPT2_TOKENIZER_ID, gpt2_revision, local_files_only)
    print(f"qwen={QWEN_TOKENIZER_ID} revision={qwen_revision} vocab={qwen.vocab_size}")
    print(f"gpt2={GPT2_TOKENIZER_ID} revision={gpt2_revision} vocab={gpt2.vocab_size}")
    print(f"{'chars':>5} {'qwen':>5} {'gpt2':>5}  text")
    for text in sentences:
        qwen_tokens = qwen.tokenize(text)
        gpt2_tokens = gpt2.tokenize(text)
        print(f"{len(text):>5} {len(qwen_tokens):>5} {len(gpt2_tokens):>5}  {text[:36]}")
    print("\nqwen tokens:", qwen.tokenize(sentences[0]))
    print("gpt2 tokens:", gpt2.tokenize(sentences[0]))


def _find_span(ids: list[int], sub: list[int]) -> tuple[int, int] | None:
    """在 ids 中找连续子序列；找不到返回 None。"""
    if not sub or len(sub) > len(ids):
        return None
    for start in range(len(ids) - len(sub) + 1):
        if ids[start : start + len(sub)] == sub:
            return start, start + len(sub)
    return None


def _word_vector(embedding_weight: Any, tokenizer: Any, word: str) -> Any | None:
    """取一个词（可能由多个子词组成）的静态向量平均；含 unk 时跳过。"""
    ids = tokenizer.encode(word, add_special_tokens=False)
    if not ids:
        return None
    unk_id = getattr(tokenizer, "unk_token_id", None)
    if unk_id is not None and unk_id in ids:
        return None
    return embedding_weight[ids].mean(dim=0)


def static_context_demo(
    model_id: str = TINY_MODEL_ID,
    revision: str = "main",
    local_files_only: bool = False,
) -> None:
    """静态 token 向量 vs 同一 token 在不同句子里的上下文向量。"""
    import torch

    tokenizer = load_tokenizer(model_id, revision, local_files_only)
    model = load_model(model_id, revision, local_files_only)
    config = model.config
    params = sum(parameter.numel() for parameter in model.parameters())
    print(f"model={model_id} revision={revision}")
    print(
        "config: "
        f"model_type={getattr(config, 'model_type', '?')} "
        f"vocab_size={getattr(config, 'vocab_size', '?')} "
        f"hidden_size={getattr(config, 'hidden_size', '?')} "
        f"layers={getattr(config, 'num_hidden_layers', '?')}"
    )
    print(f"params={params}")
    print(f"len(tokenizer)={len(tokenizer)} tokenizer.vocab_size={tokenizer.vocab_size}")

    embedding_weight = model.get_input_embeddings()
    if embedding_weight is None:
        print("model.get_input_embeddings() 返回 None，跳过静态向量")
        return
    embedding_weight = embedding_weight.weight
    pairs = (("键盘", "鼠标"), ("耳机", "不粘锅"))
    for left, right in pairs:
        left_vec = _word_vector(embedding_weight, tokenizer, left)
        right_vec = _word_vector(embedding_weight, tokenizer, right)
        if left_vec is None or right_vec is None:
            print(f"static {left}/{right}: token 不在词表，跳过")
            continue
        cosine = torch.nn.functional.cosine_similarity(
            left_vec.unsqueeze(0), right_vec.unsqueeze(0)
        ).item()
        print(f"static cos({left},{right})={cosine:.4f}")

    sentences = ("机械键盘的按键失灵了。", "他键盘弹得很好。")
    vectors = []
    for sentence in sentences:
        encoded = tokenizer(sentence, return_tensors="pt")
        span = _find_span(
            encoded["input_ids"][0].tolist(),
            tokenizer.encode("键盘", add_special_tokens=False),
        )
        if span is None:
            print(f"context: 在“{sentence}”里找不到“键盘”，跳过")
            continue
        with torch.no_grad():
            output = model(**encoded, output_hidden_states=True)
        hidden = output.last_hidden_state[0, span[0] : span[1]].mean(dim=0)
        vectors.append((sentence, hidden))
    if len(vectors) == 2:
        cosine = torch.nn.functional.cosine_similarity(
            vectors[0][1].unsqueeze(0), vectors[1][1].unsqueeze(0)
        ).item()
        print(f"context cos(键盘|句1, 键盘|句2)={cosine:.4f}")
    print("note: 余弦只说明这组向量下的相似度，不直接等于词义相同/不同。")

    try:
        _, _, pipeline = _imports()
        pipe = pipeline("feature-extraction", model=model, tokenizer=tokenizer, device=-1)
        features = pipe(sentences[0])
        print(
            "pipeline feature-extraction: "
            f"batch={len(features)} tokens={len(features[0])} hidden={len(features[0][0])}"
        )
    except Exception as exc:  # pragma: no cover - 版本/模型差异
        print(f"pipeline 跳过：{type(exc).__name__}: {exc}")


def license_summary(
    model_id: str = TINY_MODEL_ID,
    revision: str = "main",
    local_files_only: bool = False,
) -> None:
    """读模型卡的 license 字段与前几个文件名/大小；离线时跳过联网读取。"""
    if local_files_only:
        print("local_files_only=True：跳过 model_info 联网读取；请直接查看本地 README/LICENSE。")
        return
    try:
        from huggingface_hub import model_info
    except ImportError as exc:  # pragma: no cover - 环境相关
        raise RuntimeError("需要 huggingface_hub：pip install -r requirements.txt") from exc

    info = model_info(model_id, revision=revision, files_metadata=True)
    card = info.card_data
    if isinstance(card, dict):
        license_value = card.get("license")
    else:
        license_value = getattr(card, "license", None) if card is not None else None
    print(f"model={model_id} revision={revision} license={license_value!r}")
    print(f"lastModified={getattr(info, 'lastModified', '?')}")
    for sibling in (info.siblings or [])[:8]:
        print(f"  {sibling.rfilename} size={sibling.size}")


def run(
    model_id: str = TINY_MODEL_ID,
    revision: str = "main",
    local_files_only: bool = False,
) -> int:
    """`python main.py hf` 的入口：逐段执行，返回失败段数（0 表示全部成功）。"""
    sections = (
        ("tokenizer + model + static/context", static_context_demo),
        ("model card + license", license_summary),
    )
    failed = 0
    for title, function in sections:
        print(f"\n== {title} ==")
        try:
            function(model_id, revision, local_files_only)
        except Exception as exc:  # pragma: no cover - 网络/模型差异
            failed += 1
            print(f"[error] {type(exc).__name__}: {exc}")
            print(
                "排查：检查网络/代理、HF_ENDPOINT、revision、local_files_only；不要跳过证据写成通过。"
            )
    return failed


def revision_from_env(default: str = "main") -> str:
    """允许用环境变量传 commit hash，避免把某个 commit 写死进正文。"""
    return os.environ.get("HF_REVISION", default)
