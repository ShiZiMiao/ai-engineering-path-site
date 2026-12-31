"""C7：训练显存账（模型状态 + 激活粗估 + 余量）。

口径：
- 模型状态 = 参数 + 梯度 + 优化器状态（含主权重）（按每卡持有参数计算）；
- 激活粗估 = micro_batch * seq_len * hidden * layers * 参数字节 * activation_factor；
- 余量 = (模型状态 + 激活粗估) * headroom_ratio；
- 单位用十进制 GB（1 GB = 1e9 B），同时给出 GiB 换算提示。
"""

from __future__ import annotations

from model_config import GB, GIB, ModelConfig

ASSUMPTIONS_EXCLUDED = [
    "碎片与分配器缓存（fragmentation / allocator cache）",
    "通信缓冲（communication buffers）",
    "seq^2 注意力分数项（长上下文归 C9）",
    "临时工作区与库工作区（workspace）",
    "TP/PP 切分后的激活细分（粗估按整层计，属上界）",
]


def bytes_per_param(cfg: ModelConfig) -> dict:
    """单参数字节拆解：参数、梯度、主权重、优化器状态（m/v 或 momentum）。"""
    p = cfg.param_bytes
    master = 4 if p < 4 else 0
    if cfg.optimizer == "adam":
        momentum, variance = 4, 4
    elif cfg.optimizer == "sgd_momentum":
        momentum, variance = 4, 0
    else:
        momentum, variance = 0, 0
    optimizer_total = momentum + variance
    total = 2 * p + master + optimizer_total
    return {
        "params": p,
        "grads": p,
        "master": master,
        "momentum": momentum,
        "variance": variance,
        "optimizer_total": optimizer_total,
        "total": total,
    }


def compute_ledger(
    cfg: ModelConfig,
    zero_stage: int = 0,
    dp: int = 1,
    tp: int = 1,
    pp: int = 1,
) -> dict:
    """给出一张卡上的模型状态、激活粗估、余量与合计（十进制 GB）。"""
    if zero_stage not in (0, 1, 2, 3):
        raise ValueError(f"zero_stage must be 0..3, got {zero_stage}")
    if dp < 1 or tp < 1 or pp < 1:
        raise ValueError("dp/tp/pp must be >= 1")

    bp = bytes_per_param(cfg)
    total_params = cfg.total_params
    if cfg.trainable == "lora":
        # LoRA 账本口径：基座仍是完整的 total_params；trainable_ratio 是额外
        # 旁路（adapter）参数相对基座的占比，不从基座里切走。
        base_params = total_params
        trainable_params = total_params * cfg.trainable_ratio
    else:
        trainable_params = total_params
        base_params = 0.0

    # 基座权重（仅 LoRA）按推理精度占位，每卡一份、不随 ZeRO 分片（简化账）。
    base_gb = base_params * cfg.param_bytes / GB

    # TP/PP 把每个张量切开：每卡只持有 1/(tp*pp) 的参数。
    held_trainable = trainable_params / (tp * pp)
    p_gb = held_trainable * bp["params"] / GB
    g_gb = held_trainable * bp["grads"] / GB
    m_gb = held_trainable * bp["master"] / GB
    o_gb = held_trainable * bp["optimizer_total"] / GB

    if zero_stage == 0:
        trainable_state_gb = p_gb + g_gb + m_gb + o_gb
    elif zero_stage == 1:
        trainable_state_gb = p_gb + g_gb + (m_gb + o_gb) / dp
    elif zero_stage == 2:
        trainable_state_gb = p_gb + (g_gb + m_gb + o_gb) / dp
    else:
        trainable_state_gb = (p_gb + g_gb + m_gb + o_gb) / dp

    model_state_gb = base_gb + trainable_state_gb
    activation_gb = (
        cfg.micro_batch
        * cfg.seq_len
        * cfg.hidden
        * cfg.layers
        * cfg.param_bytes
        * cfg.activation_factor
        / GB
    )
    headroom_gb = (model_state_gb + activation_gb) * cfg.headroom_ratio
    total_gb = model_state_gb + activation_gb + headroom_gb

    assumptions = {
        "unit": "decimal GB (1e9 bytes); 112 GB ~= 104 GiB",
        "total_params": cfg.total_params,
        "activation_formula": "micro_batch * seq_len * hidden * layers * param_bytes * factor",
        "activation_factor": cfg.activation_factor,
        "headroom_ratio": cfg.headroom_ratio,
        "excluded": list(ASSUMPTIONS_EXCLUDED),
        "lora_note": (
            "LoRA 按纸面账：基座权重仍是完整 total_params（以推理精度占位、不随 ZeRO 分片）；"
            "trainable_ratio 是额外旁路参数相对基座的比例（不从基座里扣）；可训练参数状态 = "
            "参数本身 + 梯度 + 主权重 + 优化器状态（m/v）（70M x 16 B = 0.14 + 0.14 + 0.28 + "
            "0.56 = 1.12 GB）；不写 LoRA 实现（实现归基础册第 48 章，方法选择与成本归 C10）"
            if cfg.trainable == "lora"
            else "full：全部参数都计入梯度、主权重与优化器状态"
        ),
    }

    return {
        "name": cfg.name,
        "precision": cfg.precision,
        "optimizer": cfg.optimizer,
        "trainable": cfg.trainable,
        "trainable_ratio": cfg.trainable_ratio,
        "bytes_per_param": bp,
        "layout": {"zero_stage": zero_stage, "dp": dp, "tp": tp, "pp": pp},
        "model_state_gb": round(model_state_gb, 4),
        "base_weights_gb": round(base_gb, 4),
        "trainable_state_gb": round(trainable_state_gb, 4),
        "activation_gb": round(activation_gb, 4),
        "headroom_gb": round(headroom_gb, 4),
        "total_gb": round(total_gb, 4),
        "gib_hint": {
            "model_state_gib": round(model_state_gb * GB / GIB, 2),
            "total_gib": round(total_gb * GB / GIB, 2),
        },
        "assumptions": assumptions,
    }
