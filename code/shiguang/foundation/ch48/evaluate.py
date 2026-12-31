"""基础·下第 12 章：SFT 后的 held-out 评测。

自动指标只查可核对字段：格式、事实一致、长度、要点覆盖。人工 1–3 分
在 `EVAL.md` 里按 rubric 抽 20–30 条填写；本文件不调用 LLM 裁判。
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Sequence

import torch

from data import BAD_TERMS, NOUNS, NUMBER_RE, SELLING_POINTS, TASK_PREFIX, split_items
from sft_format import build_prompt, parse_response

LOGGER = logging.getLogger(__name__)
ALL_SELLING_POINTS = {point for points in SELLING_POINTS.values() for point in points}
ALL_NOUNS = {noun for nouns in NOUNS.values() for noun in nouns}
CONDITION_TERMS = ("全新", "九成新", "八成新", "七成新")
FIXED_PROMPTS = (
    {
        "task_type": "title_rewrite",
        "instruction": "把标题改写成 20 字以内，保留成色和一个卖点。",
        "input": "品类：数码；成色：九成新；卖点：青轴、箱说全；细节：黑色款，适合宿舍；原标题：机械键盘",
    },
    {
        "task_type": "selling_points",
        "instruction": "从描述中提取 3 个卖点，逐行输出。",
        "input": "描述：机械键盘，青轴，箱说全，九成新，手感好，适合宿舍。",
    },
    {
        "task_type": "tone_rewrite",
        "instruction": "把这句话改得更正式，保留原意。",
        "input": "原句：这个机械键盘是九成新，用着不错，黑色款，适合宿舍。",
    },
)


def load_model(
    model_id: str,
    revision: str = "060db6499f32faf8b98477b0a26969ef7d8b9987",
    adapter_dir: str | Path | None = None,
    device: str | None = None,
) -> tuple[Any, Any, str]:
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:  # pragma: no cover - 环境相关
        raise RuntimeError(
            "需要 transformers：`python -m pip install -r requirements.txt`"
        ) from exc

    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float32
    if device == "cuda":
        dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    tokenizer = AutoTokenizer.from_pretrained(
        model_id,
        revision=revision,
        trust_remote_code=False,
    )
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_id,
        revision=revision,
        torch_dtype=dtype,
        trust_remote_code=False,
    )
    if adapter_dir is not None:
        try:
            from peft import PeftModel
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("加载 adapter 需要 peft") from exc
        model = PeftModel.from_pretrained(model, str(adapter_dir))
    model.to(device)
    model.eval()
    model.config.use_cache = True
    return tokenizer, model, device


def generate_one(
    tokenizer: Any,
    model: Any,
    record: dict[str, str],
    device: str,
    max_new_tokens: int = 64,
    few_shot: Sequence[dict[str, str]] = (),
) -> tuple[str, str]:
    prompt = build_prompt(record, few_shot)
    encoded = tokenizer(prompt, return_tensors="pt")
    inputs = {
        key: value.to(device)
        for key, value in encoded.items()
        if key in ("input_ids", "attention_mask")
    }
    with torch.no_grad():
        output = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tokenizer.pad_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )
    generated = output[0, inputs["input_ids"].shape[1] :]
    text = tokenizer.decode(generated, skip_special_tokens=True)
    return prompt, parse_response(text)


def _body(response: str) -> str:
    return response.split("：", 1)[-1].strip() if "：" in response else response.strip()


def check_format(task_type: str, response: str) -> bool:
    prefix = TASK_PREFIX[task_type]
    return response.startswith(prefix) and bool(_body(response))


def check_fact(
    task_type: str,
    response: str,
    input_text: str,
    instruction_text: str = "",
) -> bool:
    """事实一致：只查可核对字段；指令里的 20/60/3 等数字不算输入外。"""
    allowed_numbers = set(NUMBER_RE.findall(input_text)) | set(NUMBER_RE.findall(instruction_text))
    for term in BAD_TERMS:
        if term in response and term not in input_text:
            return False
    for number in NUMBER_RE.findall(response):
        if number not in allowed_numbers:
            return False
    points = [point for point in ALL_SELLING_POINTS if point in response]
    if any(point not in input_text for point in points):
        return False
    if any(noun in response and noun not in input_text for noun in ALL_NOUNS):
        return False
    condition = next((term for term in CONDITION_TERMS if term in input_text), None)
    if task_type in ("title_rewrite", "desc_compress", "tone_rewrite") and condition:
        allowed_conditions = {condition}
        if condition == "全新":
            allowed_conditions |= {"几乎全新", "很新", "接近全新"}
        if not any(term in response for term in allowed_conditions):
            return False
    if task_type == "selling_points":
        items = split_items(_body(response))
        if len(items) < 3:
            return False
        return all(item in input_text for item in items)
    if task_type in ("title_rewrite", "desc_compress"):
        return bool(points)
    return True


def check_length(task_type: str, response: str) -> bool:
    body = _body(response)
    if task_type == "title_rewrite":
        return len(body) <= 20
    if task_type in ("desc_compress", "tone_rewrite"):
        return len(body) <= 60
    if task_type == "selling_points":
        return len(split_items(body)) >= 3
    return True


def _count_selling_points(response: str) -> int:
    return sum(1 for point in ALL_SELLING_POINTS if point in response)


def check_coverage(task_type: str, response: str) -> bool:
    if task_type == "title_rewrite":
        return _count_selling_points(response) >= 1
    if task_type == "desc_compress":
        return _count_selling_points(response) >= 1
    if task_type == "selling_points":
        return _count_selling_points(response) >= 2
    return True


def _empty_counts() -> dict[str, int]:
    return {"n": 0, "format": 0, "fact": 0, "length": 0, "coverage": 0, "all": 0}


def _add_counts(bucket: dict[str, int], metrics: dict[str, bool]) -> None:
    bucket["n"] += 1
    bucket["format"] += int(metrics["format_ok"])
    bucket["fact"] += int(metrics["fact_ok"])
    bucket["length"] += int(metrics["length_ok"])
    bucket["coverage"] += int(metrics["coverage_ok"])
    bucket["all"] += int(metrics["all_ok"])


def _rate(value: int, total: int) -> float:
    return round(value / total, 4) if total else 0.0


def _rates(bucket: dict[str, int]) -> dict[str, Any]:
    return {
        "n": bucket["n"],
        **{
            key: _rate(bucket[key], bucket["n"])
            for key in ("format", "fact", "length", "coverage", "all")
        },
    }


def evaluate_records(
    records: Sequence[dict[str, str]],
    generated: Sequence[tuple[str, str]],
    seen_templates: set[str] | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    per_task: dict[str, dict[str, int]] = {}
    per_group: dict[str, dict[str, int]] = {"seen": _empty_counts(), "unseen": _empty_counts()}
    samples: list[dict[str, Any]] = []
    overall = _empty_counts()
    for record, (prompt, output) in zip(records, generated):
        task = record["task_type"]
        group = (
            "seen"
            if seen_templates is None or record["template_id"] in seen_templates
            else "unseen"
        )
        metrics = {
            "format_ok": check_format(task, output),
            "fact_ok": check_fact(
                task,
                output,
                record["input"],
                record.get("instruction", ""),
            ),
            "length_ok": check_length(task, output),
            "coverage_ok": check_coverage(task, output),
        }
        metrics["all_ok"] = all(metrics.values())
        bucket = per_task.setdefault(task, _empty_counts())
        _add_counts(bucket, metrics)
        _add_counts(overall, metrics)
        _add_counts(per_group[group], metrics)
        samples.append(
            {
                "example_id": record["example_id"],
                "task_type": task,
                "template_id": record["template_id"],
                "template_group": group,
                "split": record["split"],
                "prompt": prompt,
                "output": output,
                **metrics,
            }
        )
    result = {
        "n": overall["n"],
        "metrics": {
            key: _rate(overall[key], overall["n"])
            for key in ("format", "fact", "length", "coverage", "all")
        },
        "per_task": {task: _rates(bucket) for task, bucket in sorted(per_task.items())},
        "template_groups": {
            group: _rates(bucket) for group, bucket in per_group.items() if bucket["n"] > 0
        },
    }
    return result, samples


def evaluate_from_config(
    config_path: str | Path,
    data_dir: str | Path | None = None,
    mode: str = "base_zero",
    adapter_dir: str | Path | None = None,
    limit: int | None = None,
    device: str | None = None,
    out_dir: str | Path | None = None,
) -> dict[str, Any]:
    from train_sft import load_config

    config = load_config(config_path)
    data_path = Path(data_dir or config.data_dir)
    test_records = [
        json.loads(line)
        for line in (data_path / "test.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    train_records = [
        json.loads(line)
        for line in (data_path / "train.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    val_records = [
        json.loads(line)
        for line in (data_path / "val.jsonl").read_text(encoding="utf-8").splitlines()
        if line
    ]
    if limit is not None:
        test_records = test_records[:limit]
    few_shot_by_task: dict[str, list[dict[str, str]]] = {}
    if mode == "base_few":
        for record in train_records:
            task = record["task_type"]
            bucket = few_shot_by_task.setdefault(task, [])
            if len(bucket) < 2:
                bucket.append(record)
    tokenizer, model, device = load_model(
        config.model_id,
        revision=config.revision,
        adapter_dir=adapter_dir if mode == "lora" else None,
        device=device,
    )
    generated: list[tuple[str, str]] = []
    for record in test_records:
        generated.append(
            generate_one(
                tokenizer,
                model,
                record,
                device=device,
                max_new_tokens=config.max_new_tokens,
                few_shot=few_shot_by_task.get(record["task_type"], []),
            )
        )
    seen_templates = {record["template_id"] for record in train_records + val_records}
    report, samples = evaluate_records(test_records, generated, seen_templates)
    result = {
        "mode": mode,
        "model_id": config.model_id,
        "revision": config.revision,
        "adapter": str(adapter_dir) if adapter_dir and mode == "lora" else None,
        "decoding": {"do_sample": False, "max_new_tokens": config.max_new_tokens},
        "n": report["n"],
        "metrics": report["metrics"],
        "per_task": report["per_task"],
        "template_groups": report["template_groups"],
    }
    base_path = Path(out_dir) if out_dir is not None else Path(config.output_dir) / "eval"
    output_path = base_path / mode
    output_path.mkdir(parents=True, exist_ok=True)
    (output_path / "eval.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with (output_path / "samples.jsonl").open("w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(json.dumps(sample, ensure_ascii=False) + "\n")
    print_eval_table(result)
    LOGGER.info("wrote %s and %s", output_path / "eval.json", output_path / "samples.jsonl")
    return result


def run_fixed_prompts(
    config_path: str | Path,
    mode: str = "compare",
    adapter_dir: str | Path | None = None,
    device: str | None = None,
    out_dir: str | Path | None = None,
) -> list[dict[str, Any]]:
    """对 §1 的三条固定 prompt 生成 base/adapter 输出，方便 before/after。"""
    from train_sft import load_config

    if mode in ("lora", "compare") and not adapter_dir:
        raise ValueError("mode=lora/compare 需要 adapter_dir")
    config = load_config(config_path)
    tokenizer, base_model, device = load_model(
        config.model_id,
        revision=config.revision,
        adapter_dir=None,
        device=device,
    )
    base_outputs = [
        generate_one(
            tokenizer,
            base_model,
            record,
            device=device,
            max_new_tokens=config.max_new_tokens,
        )[1]
        for record in FIXED_PROMPTS
    ]
    adapter_outputs: list[str] = []
    if mode in ("lora", "compare"):
        from peft import PeftModel

        adapter_model = PeftModel.from_pretrained(base_model, str(adapter_dir))
        adapter_model.to(device)
        adapter_model.eval()
        adapter_outputs = [
            generate_one(
                tokenizer,
                adapter_model,
                record,
                device=device,
                max_new_tokens=config.max_new_tokens,
            )[1]
            for record in FIXED_PROMPTS
        ]
    rows: list[dict[str, Any]] = []
    for index, record in enumerate(FIXED_PROMPTS):
        row: dict[str, Any] = {
            "task_type": record["task_type"],
            "instruction": record["instruction"],
            "input": record["input"],
        }
        if mode in ("base", "compare"):
            row["base_output"] = base_outputs[index]
        if mode in ("lora", "compare"):
            row["adapter_output"] = adapter_outputs[index]
        rows.append(row)
    output_dir = Path(out_dir) if out_dir is not None else Path(config.output_dir) / "fixed"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"fixed_{mode}.jsonl"
    with output_path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    LOGGER.info("wrote fixed prompts=%s mode=%s", output_path, mode)
    return rows


def print_eval_table(result: dict[str, Any]) -> None:
    LOGGER.info(
        "mode=%s n=%s model=%s revision=%s",
        result["mode"],
        result["n"],
        result["model_id"],
        result["revision"],
    )
    LOGGER.info(
        "%-18s %4s %7s %7s %7s %7s %7s",
        "task",
        "n",
        "format",
        "fact",
        "length",
        "cover",
        "all",
    )
    for task, values in result["per_task"].items():
        LOGGER.info(
            "%-18s %4d %7.3f %7.3f %7.3f %7.3f %7.3f",
            task,
            values["n"],
            values["format"],
            values["fact"],
            values["length"],
            values["coverage"],
            values["all"],
        )
    metrics = result["metrics"]
    LOGGER.info(
        "%-18s %4d %7.3f %7.3f %7.3f %7.3f %7.3f",
        "overall",
        result["n"],
        metrics["format"],
        metrics["fact"],
        metrics["length"],
        metrics["coverage"],
        metrics["all"],
    )
    groups = result.get("template_groups", {})
    if groups:
        LOGGER.info(
            "%-10s %4s %7s %7s %7s %7s %7s",
            "group",
            "n",
            "format",
            "fact",
            "length",
            "cover",
            "all",
        )
        for group, values in groups.items():
            LOGGER.info(
                "%-10s %4d %7.3f %7.3f %7.3f %7.3f %7.3f",
                group,
                values["n"],
                values["format"],
                values["fact"],
                values["length"],
                values["coverage"],
                values["all"],
            )


def report_from_json(path: str | Path) -> None:
    result = json.loads(Path(path).read_text(encoding="utf-8"))
    print_eval_table(result)
