"""C10 微调方法成本账：Full / LoRA / QLoRA / Adapter / Prefix / Prompt 的纸面估算。

只做纸面算术与配置检查；不导入训练框架、不测量 GPU、不训练模型。
夹具是测试夹具，不是数据集；数值为构造示例，不是任何真实模型或硬件的实测。
所有参数（模型规模、方法超参、字节系数、预算、最大可训练比例）必须显式给出，无静默默认。
"""

from __future__ import annotations

from typing import Any

METHODS = ("full", "lora", "qlora", "adapter", "prefix", "prompt")
REQUIRED_KEYS = (
    "base_params",
    "hidden_size",
    "num_layers",
    "method",
    "method_params",
    "bytes_per_param",
    "activation_gb",
    "reserve_gb",
    "budget_gb",
    "max_trainable_ratio",
)
BYTES_KEYS = ("base", "trainable_weight", "gradient", "optimizer_state")
NEEDED_METHOD_PARAMS = {
    "full": (),
    "lora": ("rank", "targets_per_layer"),
    "qlora": ("rank", "targets_per_layer"),
    "adapter": ("adapter_dim",),
    "prefix": ("prefix_len",),
    "prompt": ("prompt_len",),
}
GB = 1_000_000_000.0
INFERENCE_OVERHEAD = {
    "full": "无额外推理开销：微调后的权重就是基座本身",
    "lora": "低秩旁路可合并进基座（合并后无额外开销）；未合并时多一次旁路计算",
    "qlora": "基座以低比特驻留，推理需对应的低比特算子；LoRA 旁路可合并",
    "adapter": "每层串联一个小模块，推理增加额外计算，通常不能直接合并",
    "prefix": "每层注意力前拼接可学习 KV 前缀，占用上下文长度并增加计算，不能合并",
    "prompt": "只在输入端增加可学习提示向量，占用上下文长度，不改权重",
}
CAN_MERGE: dict[str, bool | None] = {
    "full": None,
    "lora": True,
    "qlora": True,
    "adapter": False,
    "prefix": False,
    "prompt": False,
}


def _require_positive_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError(f"{name} 必须为正整数：{value}")
    return value


def _require_number(value: Any, name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value != value:
        raise ValueError(f"{name} 必须为数值：{value}")
    return float(value)


def validate_config(cfg: dict[str, Any]) -> dict[str, Any]:
    """校验并归一化成本配置；缺字段/类型错误/非法取值抛 ValueError。"""
    if not isinstance(cfg, dict):
        raise ValueError("配置必须是对象")
    for key in REQUIRED_KEYS:
        if key not in cfg:
            raise ValueError(f"配置缺少必填字段：{key}")
    method = cfg["method"]
    if method not in METHODS:
        raise ValueError(f"未知 method：{method}")
    base_params = _require_positive_int(cfg["base_params"], "base_params")
    hidden = _require_positive_int(cfg["hidden_size"], "hidden_size")
    layers = _require_positive_int(cfg["num_layers"], "num_layers")
    mp = cfg["method_params"]
    if not isinstance(mp, dict):
        raise ValueError("method_params 必须是对象")
    for key in NEEDED_METHOD_PARAMS[method]:
        if key not in mp:
            raise ValueError(f"method_params 缺少字段：{key}")
        _require_positive_int(mp[key], f"method_params.{key}")
    bp = cfg["bytes_per_param"]
    if not isinstance(bp, dict):
        raise ValueError("bytes_per_param 必须是对象")
    bytes_cfg: dict[str, float] = {}
    for key in BYTES_KEYS:
        if key not in bp:
            raise ValueError(f"bytes_per_param 缺少字段：{key}")
        value = _require_number(bp[key], f"bytes_per_param.{key}")
        if value < 0:
            raise ValueError(f"bytes_per_param.{key} 不能为负：{value}")
        bytes_cfg[key] = value
    activation = _require_number(cfg["activation_gb"], "activation_gb")
    reserve = _require_number(cfg["reserve_gb"], "reserve_gb")
    budget = _require_number(cfg["budget_gb"], "budget_gb")
    max_ratio = _require_number(cfg["max_trainable_ratio"], "max_trainable_ratio")
    if activation < 0 or reserve < 0 or budget <= 0:
        raise ValueError("activation_gb/reserve_gb 不能为负，budget_gb 必须为正")
    if max_ratio <= 0:
        raise ValueError(f"max_trainable_ratio 必须为正：{max_ratio}")
    return {
        "method": method,
        "base_params": base_params,
        "hidden_size": hidden,
        "num_layers": layers,
        "method_params": {k: int(v) for k, v in mp.items()},
        "bytes_per_param": bytes_cfg,
        "activation_gb": activation,
        "reserve_gb": reserve,
        "budget_gb": budget,
        "max_trainable_ratio": max_ratio,
    }


def trainable_params(cfg: dict[str, Any]) -> int:
    """按方法公式算可训练参数（纯算术，不涉及任何框架实现）。"""
    method = cfg["method"]
    if method == "full":
        return cfg["base_params"]
    h = cfg["hidden_size"]
    layers = cfg["num_layers"]
    mp = cfg["method_params"]
    if method in ("lora", "qlora"):
        return layers * mp["targets_per_layer"] * 2 * h * mp["rank"]
    if method == "adapter":
        return layers * 2 * h * mp["adapter_dim"]
    if method == "prefix":
        return layers * 2 * mp["prefix_len"] * h
    if method == "prompt":
        return mp["prompt_len"] * h
    raise ValueError(f"未知 method：{method}")


def run(cfg: dict[str, Any]) -> dict[str, Any]:
    """输出方法成本账与显式假设；超预算/比例越界写 failed 并判 fail。"""
    params = validate_config(cfg)
    method = params["method"]
    base_params = params["base_params"]
    trainable = trainable_params(params)
    ratio = trainable / base_params
    bp = params["bytes_per_param"]
    base_weights_gb = base_params * bp["base"] / GB
    extra_trainable_weights_gb = 0.0 if method == "full" else trainable * bp["trainable_weight"] / GB
    trainable_state_gb = trainable * (bp["gradient"] + bp["optimizer_state"]) / GB
    activation = params["activation_gb"]
    reserve = params["reserve_gb"]
    total_gb = base_weights_gb + extra_trainable_weights_gb + trainable_state_gb + activation + reserve
    fits_24gb = total_gb <= 24.0
    fits_budget = total_gb <= params["budget_gb"]
    failed: list[str] = []
    if ratio > params["max_trainable_ratio"]:
        failed.append("trainable_ratio_exceeds_max")
    if not fits_budget:
        failed.append("over_budget")
    downgrade_routes: list[str] = []
    if not fits_budget or not fits_24gb:
        for candidate in ("lora", "qlora"):
            if candidate != method:
                downgrade_routes.append(candidate)
        downgrade_routes.extend(
            ["smaller_base_model", "activation_checkpointing_or_smaller_batch", "multi_gpu_full_finetune"]
        )
    return {
        "status": "fail" if failed else "ok",
        "failed": failed,
        "warnings": [],
        "method": method,
        "base_params": base_params,
        "trainable_params": trainable,
        "trainable_ratio": round(ratio, 6),
        "memory_state_gb": round(base_weights_gb + extra_trainable_weights_gb + trainable_state_gb, 4),
        "activation_estimate_gb": round(activation, 4),
        "reserve_gb": round(reserve, 4),
        "total_estimate_gb": round(total_gb, 4),
        "budget_gb": params["budget_gb"],
        "fits_24gb": fits_24gb,
        "fits_budget": fits_budget,
        "max_trainable_ratio": params["max_trainable_ratio"],
        "downgrade_routes": downgrade_routes,
        "inference_overhead": INFERENCE_OVERHEAD[method],
        "can_merge": CAN_MERGE[method],
        "estimated": True,
        "assumptions": [
            "十进制 GB（1 GB = 1e9 字节）；显存账按构造配置的 bytes_per_param 计算，不是任何硬件的实测值",
            "可训练参数：full=base_params；lora/qlora=层数×每层目标模块数×2×hidden_size×rank；"
            "adapter=层数×2×hidden_size×adapter_dim；prefix=层数×2×prefix_len×hidden_size；prompt=prompt_len×hidden_size",
            "memory_state_gb = 基座权重 + 额外可训练权重（full 的基座权重即训练权重，不重复计）+ 可训练参数的梯度与优化器状态",
            "total_estimate_gb = memory_state_gb + activation_gb + reserve_gb；activation_gb/reserve_gb 为显式构造值，"
            "不是按 batch/seq 推导的实测值",
            "fits_24gb 按 24 GB 上限判断；fits_budget 按配置 budget_gb 判断；超出任一时给出降级路线",
            "trainable_ratio 超过 max_trainable_ratio 判 trainable_ratio_exceeds_max；超出预算判 over_budget（均写进 failed）",
        ],
        "unverified": [
            "未训练任何真实模型、未测量真实 GPU 显存、未导入 PyTorch/Transformers/TRL/PEFT",
            "activation_gb、reserve_gb、bytes_per_param 均为构造示例；真实项目应按框架与硬件实测校准",
        ],
    }
