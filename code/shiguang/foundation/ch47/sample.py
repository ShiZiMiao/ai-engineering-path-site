"""第 11 章：贪心 / 温度 / top-k 采样；只用于观察模型，不展开推理优化。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

import torch
from torch.nn import functional as F

from model import GPT
from tokenizer import load_tokenizer, special_ids
from train import load_checkpoint


def load_run(run_dir: str | Path, device: str = "cpu") -> tuple[GPT, object, dict]:
    run_path = Path(run_dir)
    payload = json.loads((run_path / "run.json").read_text(encoding="utf-8"))
    checkpoint = payload["checkpoint"]
    model, ckpt = load_checkpoint(checkpoint, torch.device(device))
    tokenizer = load_tokenizer(ckpt["tokenizer_path"])
    return model, tokenizer, payload


@torch.no_grad()
def generate(
    model: GPT,
    tokenizer,
    prompt: str,
    *,
    max_new_tokens: int = 60,
    temperature: float = 0.8,
    top_k: int = 50,
    seed: int = 42,
    device: str = "cpu",
) -> str:
    model.eval()
    special = special_ids(tokenizer)
    prompt_ids = tokenizer.encode(prompt, add_special_tokens=False).ids
    prefix = [special["<bos>"]] + prompt_ids
    ids = prefix[-(model.config.max_len - 1) :]
    generator = torch.Generator(device=device).manual_seed(seed)
    generated: list[int] = []
    for _ in range(max_new_tokens):
        input_ids = torch.tensor([ids[-model.config.max_len :]], dtype=torch.long, device=device)
        logits = model(input_ids)[:, -1, :]
        if temperature <= 0:
            next_id = int(torch.argmax(logits, dim=-1).item())
        else:
            logits = logits / temperature
            if top_k > 0:
                k = min(top_k, logits.shape[-1])
                values, indices = torch.topk(logits, k)
                filtered = torch.full_like(logits, float("-inf"))
                filtered.scatter_(1, indices, values)
                logits = filtered
            probs = F.softmax(logits, dim=-1)
            next_id = int(torch.multinomial(probs, num_samples=1, generator=generator).item())
        if next_id == special["<eos>"]:
            break
        ids.append(next_id)
        generated.append(next_id)
    return tokenizer.decode(generated, skip_special_tokens=True)


def generate_many(
    model: GPT,
    tokenizer,
    prompts: Sequence[str],
    *,
    max_new_tokens: int = 60,
    temperature: float = 0.8,
    top_k: int = 50,
    seed: int = 42,
    device: str = "cpu",
) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for index, prompt in enumerate(prompts):
        text = generate(
            model,
            tokenizer,
            prompt,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_k=top_k,
            seed=seed + index,
            device=device,
        )
        out.append(
            {
                "prompt": prompt,
                "temperature": temperature,
                "top_k": top_k,
                "seed": seed + index,
                "output": text,
            }
        )
    return out
