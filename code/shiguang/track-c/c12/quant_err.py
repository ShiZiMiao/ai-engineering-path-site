"""C12 toy 量化误差模拟器：RTN / GPTQ-toy / AWQ-toy / FP8。

口径：
- 权重矩阵 W（rows × cols）与校准输入 X（calib_rows × cols）由显式 seed 确定性生成（均匀分布 [-init_range, init_range]）；
- 离群通道：outlier_channels 指定列整体乘 outlier_scale（模拟少数极大权重把整组 scale 撑大）；
- 对称量化：qmax = 2^(bits-1) − 1，scale = amax / qmax，q = clip(round(w/scale), −qmax, qmax)；
- 非对称量化：qmin = 0，qmax = 2^bits − 1，scale = (max − min)/qmax，zp = round(−min/scale)，
  q = clip(round(w/scale) + zp, 0, qmax)，反量化 (q − zp) × scale；
- per-tensor / per-channel（按列）/ group（按行、每 group_size 列一组）；
- GPTQ-toy：按列从左到右量化（per-channel 对称），把每列残差按 gptq_feedback 反馈到下一列，
  是误差反馈的教学简化，不是论文的二阶 Hessian 近似；
- AWQ-toy：用校准输入的平均绝对值作为通道重要度 s_j，先乘 s_j^awq_alpha 再按 group/group_size
  做对称量化，反量化后除以 s_j^awq_alpha（保护高激活通道的精度）；
- FP8：按 E4M3（3 位尾数、bias 7、最大值 448）或 E5M2（2 位尾数、bias 15、最大值 57344）
  取整到最近的可表示值，超范围截断并计数 saturated_count；
- 输出 bytes_per_param、effective_bytes_per_param（含 scale/零点元数据）、weight_rel_error、
  output_cosine（固定输入下输出向量不是权重）、max_abs_error、outlier_note；
- 全部是 toy 矩阵（estimated=true, model_kind=toy_quant_simulator, not_real_engine=true），
  不是真实模型权重，不宣称真实模型精度或质量。
"""

from __future__ import annotations

import math
import random

ASSUMPTIONS = [
    "W 与 X 由显式 seed 的伪随机均匀分布生成，是 toy 矩阵，不是真实模型权重。",
    "离群通道用 outlier_channels × outlier_scale 构造；真实模型的离群值是训练与校准数据分布的产物。",
    "对称/非对称、per-tensor/per-channel/group、位宽与分组全部由配置显式给出，无静默默认。",
    "GPTQ-toy 只在相邻列做误差反馈（gptq_feedback 显式），不是论文的二阶 Hessian 近似。",
    "AWQ-toy 用校准输入平均绝对值作通道重要度，scale = s_j^awq_alpha 后再量化，不是论文的原始网格搜索实现。",
    "FP8 是 E4M3/E5M2 的最近值取整玩具，不含真实硬件指令、累加精度与引擎算子；超范围截断并计入 saturated_count。",
    "output_cosine 是固定输入下输出向量的余弦（不是权重矩阵的余弦），不能当作模型质量。",
    "effective_bytes_per_param 在 bits/8 之上加 scale/零点元数据（每块 4 字节，非对称 8 字节；FP8 为 0）；"
    "未计入引擎对齐、padding 与 kernel 约束。",
]
UNVERIFIED = [
    "真实模型权重上的 GPTQ/AWQ/FP8 量化精度与质量退化（未验证）。",
    "真实 GPU 上的 FP8/INT8/INT4 推理算子速度与显存占用（未验证）。",
]
REQUIRED_TOP = (
    "rows",
    "cols",
    "seed",
    "calib_rows",
    "calib_seed",
    "init_range",
    "calib_range",
    "outlier_channels",
    "outlier_scale",
    "fixed_input",
    "scheme",
    "scope",
    "group_size",
    "bits",
    "method",
    "gptq_feedback",
    "awq_alpha",
    "awq_eps",
    "fp8_format",
)
FP8_FORMATS = {
    "E4M3": {"mantissa_bits": 3, "max": 448.0, "min_exp": -6},
    "E5M2": {"mantissa_bits": 2, "max": 57344.0, "min_exp": -14},
}


def _num(value, name: str, *, minimum: float | None = None, exclusive_min: float | None = None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    out = float(value)
    if minimum is not None and out < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if exclusive_min is not None and out <= exclusive_min:
        raise ValueError(f"{name} must be > {exclusive_min}")
    return out


def _int(value, name: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def _gen_matrix(rows: int, cols: int, seed: int, scale: float) -> list[list[float]]:
    rng = random.Random(seed)
    return [[rng.uniform(-scale, scale) for _ in range(cols)] for _ in range(rows)]


def _round_half_away(x: float) -> float:
    return math.floor(x + 0.5) if x >= 0 else math.ceil(x - 0.5)


def _quant_block_symmetric(values: list[float], bits: int) -> tuple[list[float], int]:
    qmax = 2 ** (bits - 1) - 1
    amax = max((abs(v) for v in values), default=0.0)
    scale = amax / qmax if amax > 0 else 1.0
    deq = []
    for v in values:
        q = _round_half_away(v / scale)
        q = max(-qmax, min(qmax, q))
        deq.append(q * scale)
    return deq, 4


def _quant_block_asymmetric(values: list[float], bits: int) -> tuple[list[float], int]:
    qmax = 2**bits - 1
    lo = min(values)
    hi = max(values)
    scale = (hi - lo) / qmax if hi > lo else 1.0
    zp = int(max(0, min(qmax, _round_half_away(-lo / scale))))
    deq = []
    for v in values:
        q = _round_half_away(v / scale) + zp
        q = max(0, min(qmax, q))
        deq.append((q - zp) * scale)
    return deq, 8


def _quant_block(values: list[float], bits: int, scheme: str) -> tuple[list[float], int]:
    if scheme == "symmetric":
        return _quant_block_symmetric(values, bits)
    return _quant_block_asymmetric(values, bits)


def _blocks(rows: int, cols: int, scope: str, group_size: int | None):
    """返回 (块索引列表, 每块的行列坐标列表)。"""
    if scope == "per_tensor":
        return [[(r, c) for r in range(rows) for c in range(cols)]]
    if scope == "per_channel":
        return [[(r, c) for r in range(rows)] for c in range(cols)]
    if scope == "group":
        assert group_size is not None
        out = []
        for r in range(rows):
            for start in range(0, cols, group_size):
                out.append([(r, c) for c in range(start, start + group_size)])
        return out
    raise ValueError("unknown scope")


def _quantize_platform(W: list[list[float]], bits: int, scheme: str, scope: str, group_size: int | None):
    rows = len(W)
    cols = len(W[0])
    W_hat = [[0.0] * cols for _ in range(rows)]
    blocks = _blocks(rows, cols, scope, group_size)
    for block in blocks:
        vals = [W[r][c] for r, c in block]
        deq, _ = _quant_block(vals, bits, scheme)
        for (r, c), v in zip(block, deq):
            W_hat[r][c] = v
    return W_hat, blocks


def _gptq_toy(W: list[list[float]], bits: int, feedback: float):
    rows = len(W)
    cols = len(W[0])
    W_work = [row[:] for row in W]
    W_hat = [[0.0] * cols for _ in range(rows)]
    qmax = 2 ** (bits - 1) - 1
    for j in range(cols):
        col = [W_work[r][j] for r in range(rows)]
        amax = max((abs(v) for v in col), default=0.0)
        scale = amax / qmax if amax > 0 else 1.0
        deq = []
        err = []
        for v in col:
            q = max(-qmax, min(qmax, _round_half_away(v / scale)))
            qv = q * scale
            deq.append(qv)
            err.append(v - qv)
        for r in range(rows):
            W_hat[r][j] = deq[r]
        if j + 1 < cols:
            for r in range(rows):
                W_work[r][j + 1] += err[r] * feedback
        # 后续列仍按处理后的权重继续量化
    return W_hat


def _awq_toy(
    W: list[list[float]],
    X: list[list[float]],
    bits: int,
    scope: str,
    group_size: int | None,
    alpha: float,
    eps: float,
):
    rows = len(W)
    cols = len(W[0])
    importance = []
    for c in range(cols):
        s = sum(abs(X[r][c]) for r in range(len(X))) / len(X) + eps
        importance.append(s)
    scales = [s**alpha for s in importance]
    W_scaled = [[W[r][c] * scales[c] for c in range(cols)] for r in range(rows)]
    W_q, _ = _quantize_platform(W_scaled, bits, "symmetric", scope, group_size)
    W_hat = [[W_q[r][c] / scales[c] for c in range(cols)] for r in range(rows)]
    return W_hat, importance


def _fp8_round(x: float, fmt: str) -> tuple[float, bool]:
    spec = FP8_FORMATS[fmt]
    if x == 0.0:
        return 0.0, False
    sign = -1.0 if x < 0 else 1.0
    ax = abs(x)
    max_val = spec["max"]
    if ax >= max_val:
        return sign * max_val, True
    mant = spec["mantissa_bits"]
    min_exp = spec["min_exp"]
    e = math.floor(math.log2(ax))
    if e < min_exp:
        step = 2.0 ** (min_exp - mant)
    else:
        step = 2.0 ** (e - mant)
    q = _round_half_away(ax / step) * step
    if q > max_val:
        q = max_val
    return sign * q, False


def _fp8_quantize(W: list[list[float]], fmt: str):
    rows = len(W)
    cols = len(W[0])
    W_hat = [[0.0] * cols for _ in range(rows)]
    saturated = 0
    for r in range(rows):
        for c in range(cols):
            v, sat = _fp8_round(W[r][c], fmt)
            W_hat[r][c] = v
            if sat:
                saturated += 1
    return W_hat, saturated


def _fro(W: list[list[float]]) -> float:
    return math.sqrt(sum(v * v for row in W for v in row))


def _metrics(W_orig, W_hat, x: list[float]) -> dict:
    rows = len(W_orig)
    cols = len(W_orig[0])
    num = 0.0
    den = 0.0
    max_abs = 0.0
    for r in range(rows):
        for c in range(cols):
            d = W_hat[r][c] - W_orig[r][c]
            num += d * d
            den += W_orig[r][c] * W_orig[r][c]
            max_abs = max(max_abs, abs(d))
    rel = math.sqrt(num / den) if den > 0 else 0.0
    y = [sum(W_orig[r][c] * x[c] for c in range(cols)) for r in range(rows)]
    y_hat = [sum(W_hat[r][c] * x[c] for c in range(cols)) for r in range(rows)]
    dot = sum(a * b for a, b in zip(y, y_hat))
    ny = math.sqrt(sum(a * a for a in y))
    nyh = math.sqrt(sum(a * a for a in y_hat))
    cos = dot / (ny * nyh) if ny > 0 and nyh > 0 else 0.0
    cos = max(-1.0, min(1.0, cos))
    return {"weight_rel_error": rel, "output_cosine": cos, "max_abs_error": max_abs}


def validate_config(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in REQUIRED_TOP:
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    rows = _int(cfg["rows"], "rows", minimum=1)
    cols = _int(cfg["cols"], "cols", minimum=1)
    seed = _int(cfg["seed"], "seed")
    calib_rows = _int(cfg["calib_rows"], "calib_rows", minimum=1)
    calib_seed = _int(cfg["calib_seed"], "calib_seed")
    init_range = _num(cfg["init_range"], "init_range", exclusive_min=0)
    calib_range = _num(cfg["calib_range"], "calib_range", exclusive_min=0)
    outlier_channels = cfg["outlier_channels"]
    if not isinstance(outlier_channels, list):
        raise ValueError("outlier_channels must be a list")
    outlier_scale = _num(cfg["outlier_scale"], "outlier_scale", minimum=1.0)
    fixed_input = cfg["fixed_input"]
    if not isinstance(fixed_input, list):
        raise ValueError("fixed_input must be a list")
    scheme = cfg["scheme"]
    scope = cfg["scope"]
    if scheme not in ("symmetric", "asymmetric"):
        raise ValueError("scheme must be 'symmetric' or 'asymmetric'")
    if scope not in ("per_tensor", "per_channel", "group"):
        raise ValueError("scope must be 'per_tensor', 'per_channel' or 'group'")
    method = cfg["method"]
    if method not in ("rtn", "gptq_toy", "awq_toy", "fp8"):
        raise ValueError("method must be 'rtn', 'gptq_toy', 'awq_toy' or 'fp8'")
    group_size = _int(cfg["group_size"], "group_size", minimum=0)
    bits = _int(cfg["bits"], "bits", minimum=0)
    gptq_feedback = _num(cfg["gptq_feedback"], "gptq_feedback", minimum=-1.0)
    awq_alpha = _num(cfg["awq_alpha"], "awq_alpha", minimum=0.0)
    awq_eps = _num(cfg["awq_eps"], "awq_eps", exclusive_min=0)
    fp8_format = cfg["fp8_format"]
    if not isinstance(fp8_format, str):
        raise ValueError("fp8_format must be a string")
    return {
        "rows": rows,
        "cols": cols,
        "seed": seed,
        "calib_rows": calib_rows,
        "calib_seed": calib_seed,
        "init_range": init_range,
        "calib_range": calib_range,
        "outlier_channels": outlier_channels,
        "outlier_scale": outlier_scale,
        "fixed_input": fixed_input,
        "scheme": scheme,
        "scope": scope,
        "group_size": group_size,
        "bits": bits,
        "method": method,
        "gptq_feedback": gptq_feedback,
        "awq_alpha": awq_alpha,
        "awq_eps": awq_eps,
        "fp8_format": fp8_format,
    }


def _run_one(v: dict) -> tuple[dict, list[str], list[str]]:
    failed: list[str] = []
    warnings: list[str] = []
    rows = v["rows"]
    cols = v["cols"]

    if len(v["fixed_input"]) != cols:
        raise ValueError("fixed_input length must equal cols")
    x = [_num(val, "fixed_input[]") for val in v["fixed_input"]]
    for ch in v["outlier_channels"]:
        if isinstance(ch, bool) or not isinstance(ch, int) or ch < 0 or ch >= cols:
            failed.append(f"outlier_channel_out_of_range:{ch}")
    if v["scope"] == "group":
        if v["group_size"] < 1:
            failed.append("invalid_group_size")
        elif cols % v["group_size"] != 0:
            failed.append("group_size_not_dividing_cols")
        elif v["group_size"] > cols:
            failed.append("invalid_group_size")
    if v["method"] == "fp8":
        if v["fp8_format"] not in FP8_FORMATS:
            failed.append(f"unknown_fp8_format:{v['fp8_format']}")
    else:
        if v["bits"] not in (4, 8):
            failed.append(f"unsupported_bits:{v['bits']}")
    if v["method"] == "gptq_toy" and v["scope"] != "per_channel":
        failed.append("gptq_toy_requires_per_channel")
    if v["method"] == "awq_toy" and (v["awq_alpha"] <= 0 or v["awq_alpha"] > 1):
        failed.append("awq_alpha_out_of_range")
    if failed:
        return {}, failed, warnings

    W = _gen_matrix(rows, cols, v["seed"], v["init_range"])
    for ch in v["outlier_channels"]:
        for r in range(rows):
            W[r][ch] *= v["outlier_scale"]
    X = _gen_matrix(v["calib_rows"], cols, v["calib_seed"], v["calib_range"])

    saturated = 0
    if v["method"] == "fp8":
        W_hat, saturated = _fp8_quantize(W, v["fp8_format"])
        blocks = [[(r, c) for r in range(rows) for c in range(cols)]]
        metadata_bytes = 0
        bytes_per_param = 1.0
    elif v["method"] == "gptq_toy":
        W_hat = _gptq_toy(W, v["bits"], v["gptq_feedback"])
        blocks = [[(r, c) for r in range(rows)] for c in range(cols)]
        metadata_bytes = 4 * len(blocks)
        bytes_per_param = v["bits"] / 8.0
    elif v["method"] == "awq_toy":
        W_hat, _ = _awq_toy(W, X, v["bits"], v["scope"], v["group_size"], v["awq_alpha"], v["awq_eps"])
        blocks = _blocks(rows, cols, v["scope"], v["group_size"])
        metadata_bytes = (8 if v["scheme"] == "asymmetric" else 4) * len(blocks)
        bytes_per_param = v["bits"] / 8.0
    else:
        W_hat, blocks = _quantize_platform(W, v["bits"], v["scheme"], v["scope"], v["group_size"])
        metadata_bytes = (8 if v["scheme"] == "asymmetric" else 4) * len(blocks)
        bytes_per_param = v["bits"] / 8.0

    m = _metrics(W, W_hat, x)
    effective = bytes_per_param + metadata_bytes / (rows * cols)
    outlier_note = (
        f"outlier_channels={v['outlier_channels']}, outlier_scale={v['outlier_scale']}, "
        f"init_range={v['init_range']}, 列数={cols}, 行数={rows}"
    )
    result = {
        "status": "ok",
        "scheme": "fp8" if v["method"] == "fp8" else v["scheme"],
        "scope": v["scope"],
        "group_size": v["group_size"],
        "bits": 8 if v["method"] == "fp8" else v["bits"],
        "method": v["method"],
        "fp8_format": v["fp8_format"] if v["method"] == "fp8" else None,
        "rows": rows,
        "cols": cols,
        "seed": v["seed"],
        "bytes_per_param": round(bytes_per_param, 6),
        "metadata_bytes_per_param": round(metadata_bytes / (rows * cols), 6),
        "effective_bytes_per_param": round(effective, 6),
        "weight_rel_error": round(m["weight_rel_error"], 6),
        "output_cosine": round(m["output_cosine"], 6),
        "max_abs_error": round(m["max_abs_error"], 6),
        "saturated_count": saturated,
        "outlier_note": outlier_note,
        "estimated": True,
        "model_kind": "toy_quant_simulator",
        "not_real_engine": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
    return result, failed, warnings


def run(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    v = validate_config(cfg)
    base, failed, warnings = _run_one(v)
    variants_out: list[dict] = []
    if "variants" in cfg:
        variants = cfg["variants"]
        if not isinstance(variants, list):
            raise ValueError("variants must be a list")
        names: set[str] = set()
        for idx, var in enumerate(variants):
            if not isinstance(var, dict):
                raise ValueError("each variant must be an object")
            if "name" not in var or not isinstance(var["name"], str) or not var["name"]:
                raise ValueError(f"variants[{idx}].name must be a non-empty string")
            if var["name"] in names:
                raise ValueError(f"duplicate variant name: {var['name']}")
            names.add(var["name"])
            merged = dict(cfg)
            merged.pop("variants", None)
            for key, value in var.items():
                if key != "name":
                    merged[key] = value
            vv = validate_config(merged)
            res, vf, _ = _run_one(vv)
            if vf:
                failed = failed + [f"{var['name']}:{f}" for f in vf]
            entry = {"name": var["name"]}
            entry.update(res if res else {"status": "fail", "failed": vf})
            variants_out.append(entry)

    if not base:
        return {
            "status": "fail",
            "failed": failed or ["quant_failed"],
            "warnings": warnings,
            "variants": variants_out,
            "estimated": True,
            "model_kind": "toy_quant_simulator",
            "not_real_engine": True,
            "assumptions": ASSUMPTIONS,
            "unverified": UNVERIFIED,
        }
    base["variants"] = variants_out
    if failed:
        base["status"] = "fail"
        base["failed"] = failed
    return base
