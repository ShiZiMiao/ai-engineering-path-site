"""C12 纸面 Speculative Decoding 模型：接受率、草稿长度、草稿成本与盈亏平衡。

口径（按前缀接受、首次拒绝即停的简化假设）：
- 草稿长度 γ（正整数）；接受率 α（0 < α < 1）：草稿 token 从前往后逐个判，前 i 个都被接受的概率为 α^i；
- 目标模型一次验证 γ+1 个位置（γ 个猜测 + 1 个额外 token），接受 k 个后共产出 k+1 个 token；
- 在“按前缀接受、首次拒绝即停”假设下，期望每步产出 token 数：
    E[tokens] = 1 + Σ_{i=1}^{γ} α^i = Σ_{i=0}^{γ} α^i = (1 − α^(γ+1)) / (1 − α)   （α == 1 时为 γ+1）
  推导：每步至少产出 1 个正确 token，加上第 i 个草稿被接受的期望 α^i；
- 步成本 = 目标验证成本 1.0 + γ × draft_cost_ratio（草稿成本比 = 草稿每 token 成本 / 目标每 token 成本）；
- 期望加速 = E[tokens] / (1 + γ × draft_cost_ratio)；基线（无草稿）加速 = 1；
- 盈亏平衡接受率：使 E[tokens] / (1 + γ × draft_cost_ratio) = 1 的 α（二分法在 (0,1) 上数值求解）；
- 全部为纸面模型（estimated=true, model_kind=paper_speculative_model, not_real_engine=true），
  不模拟真实采样、不实现拒绝采样，也不测真机吞吐。
"""

from __future__ import annotations

ASSUMPTIONS = [
    "草稿 token 按前缀依次接受、首次拒绝即停：前 i 个都被接受的概率为 accept_rate^i；假设各位置条件接受率相同。",
    "目标模型一次验证产出 k+1 个 token（k 个被接受的草稿 + 1 个纠正/额外 token）。",
    "步成本 = 1 + gamma × draft_cost_ratio（归一化到目标模型单步成本）；忽略验证开销与 batch 效应。",
    "期望加速 = 期望每步 token 数 ÷ 步成本；不是任何引擎或 GPU 的实测，也不是延迟分位数。",
    "正确实现需按概率比做拒绝采样才能保持目标分布；本模型只算期望收益，不实现采样算法。",
    "延迟敏感场景还要看 TPOT/尾延迟与草稿模型显存；本模型不建模。",
]
UNVERIFIED = [
    "真实模型上的接受率与 Speculative Decoding 实测加速（未验证）。",
    "真实推理引擎的验证开销、采样实现与并发下的收益（未验证）。",
]
REQUIRED = ("gamma", "accept_rate", "draft_cost_ratio")


def _num(
    value, name: str, *, minimum: float | None = None, exclusive_min: float | None = None, maximum: float | None = None
) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    out = float(value)
    if minimum is not None and out < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    if exclusive_min is not None and out <= exclusive_min:
        raise ValueError(f"{name} must be > {exclusive_min}")
    if maximum is not None and out > maximum:
        raise ValueError(f"{name} must be <= {maximum}")
    return out


def _int(value, name: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an int")
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}")
    return value


def expected_tokens_per_step(gamma: int, accept_rate: float) -> float:
    """按前缀接受（首次拒绝即停）假设下期望每步产出 token 数：1 + Σα^i = Σ_{i=0..γ} α^i = (1 − α^(γ+1)) / (1 − α)。"""
    if isinstance(gamma, bool) or not isinstance(gamma, int) or gamma < 1:
        raise ValueError("gamma must be a positive int")
    if isinstance(accept_rate, bool) or not isinstance(accept_rate, (int, float)):
        raise ValueError("accept_rate must be a number")
    a = float(accept_rate)
    if a < 0 or a > 1:
        raise ValueError("accept_rate must be in [0, 1]")
    if a == 1.0:
        return float(gamma + 1)
    return (1.0 - a ** (gamma + 1)) / (1.0 - a)


def speedup(gamma: int, accept_rate: float, draft_cost_ratio: float) -> float:
    """期望加速 = 期望每步 token 数 / (1 + gamma × draft_cost_ratio)。"""
    if isinstance(draft_cost_ratio, bool) or not isinstance(draft_cost_ratio, (int, float)):
        raise ValueError("draft_cost_ratio must be a number")
    c = float(draft_cost_ratio)
    if c < 0:
        raise ValueError("draft_cost_ratio must be >= 0")
    return expected_tokens_per_step(gamma, accept_rate) / (1.0 + gamma * c)


def break_even_accept_rate(gamma: int, draft_cost_ratio: float) -> float:
    """使加速 = 1 的接受率（二分法，精度 1e-9）；不可达时返回 >1 或 0。"""
    if isinstance(gamma, bool) or not isinstance(gamma, int) or gamma < 1:
        raise ValueError("gamma must be a positive int")
    if isinstance(draft_cost_ratio, bool) or not isinstance(draft_cost_ratio, (int, float)):
        raise ValueError("draft_cost_ratio must be a number")
    c = float(draft_cost_ratio)
    if c < 0:
        raise ValueError("draft_cost_ratio must be >= 0")
    need = 1.0 + gamma * c

    def f(a: float) -> float:
        return expected_tokens_per_step(gamma, a) - need

    if f(0.0) >= 0:
        return 0.0
    if f(1.0) < 0:
        return 1.0  # 即使 α=1 也达不到；调用方看 is_profitable=false
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if f(mid) >= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def run(cfg) -> dict:
    if not isinstance(cfg, dict):
        raise ValueError("config must be an object")
    for key in REQUIRED:
        if key not in cfg:
            raise ValueError(f"missing config key: {key}")
    gamma = _int(cfg["gamma"], "gamma")
    failed: list[str] = []
    warnings: list[str] = []
    if isinstance(cfg["accept_rate"], bool) or not isinstance(cfg["accept_rate"], (int, float)):
        raise ValueError("accept_rate must be a number")
    accept_rate = float(cfg["accept_rate"])
    if accept_rate < 0.0 or accept_rate > 1.0:
        failed.append("accept_rate_out_of_range")
        accept_rate = min(1.0, max(0.0, accept_rate))
    if isinstance(cfg["draft_cost_ratio"], bool) or not isinstance(cfg["draft_cost_ratio"], (int, float)):
        raise ValueError("draft_cost_ratio must be a number")
    draft_cost_ratio = float(cfg["draft_cost_ratio"])
    if draft_cost_ratio < 0.0:
        failed.append("draft_cost_ratio_negative")
        draft_cost_ratio = abs(draft_cost_ratio)
    if accept_rate <= 0.0:
        failed.append("accept_rate_non_positive")
    exp_tokens = expected_tokens_per_step(gamma, accept_rate)
    sp = speedup(gamma, accept_rate, draft_cost_ratio)
    be = break_even_accept_rate(gamma, draft_cost_ratio)
    if sp < 1.0:
        warnings.append("not_profitable")
    return {
        "status": "ok" if not failed else "fail",
        "gamma": gamma,
        "accept_rate": accept_rate,
        "draft_cost_ratio": draft_cost_ratio,
        "expected_tokens_per_step": round(exp_tokens, 6),
        "speedup": round(sp, 6),
        "break_even_accept_rate": round(be, 6),
        "is_profitable": sp > 1.0,
        "estimated": True,
        "model_kind": "paper_speculative_model",
        "not_real_engine": True,
        "assumptions": ASSUMPTIONS,
        "unverified": UNVERIFIED,
        "failed": failed,
        "warnings": warnings,
    }
