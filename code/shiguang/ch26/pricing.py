"""第 26 章定价教学损失：参考价 = 历史成交价 * k。

260/280 来自 docs/case-shiguang.md §5.1 的机械键盘案例事实；
本模块只把它们用作教学装置，不是 P1 模型，不是平台定价规则。
"""

from __future__ import annotations

BASE_PRICE = 260.0
TARGET_PRICE = 280.0


def optimal_k() -> float:
    """让参考价等于 280 的 k：280 / 260。"""
    return TARGET_PRICE / BASE_PRICE


def markup() -> float:
    """280 相对 260 的加价幅度：(280 - 260) / 260。"""
    return (TARGET_PRICE - BASE_PRICE) / BASE_PRICE


def pricing_loss_raw(k: float) -> float:
    """原始平方误差 (260k - 280)^2，单位是元^2。"""
    return (BASE_PRICE * k - TARGET_PRICE) ** 2


def pricing_grad_raw(k: float) -> float:
    """原始损失对 k 的导数：2(260k - 280) * 260。"""
    return 2.0 * (BASE_PRICE * k - TARGET_PRICE) * BASE_PRICE


def pricing_loss_scaled(k: float) -> float:
    """除以 260^2 后的损失 (k - 280/260)^2；最优点不变。"""
    return (k - optimal_k()) ** 2


def pricing_grad_scaled(k: float) -> float:
    """缩放损失对 k 的导数：2(k - 280/260)。"""
    return 2.0 * (k - optimal_k())


def pricing_summary(k: float = 1.0) -> dict[str, float]:
    """返回 §1 用到的关键数字。"""
    return {
        "k": float(k),
        "base_price": BASE_PRICE,
        "target_price": TARGET_PRICE,
        "optimal_k": optimal_k(),
        "markup": markup(),
        "raw_loss": pricing_loss_raw(k),
        "raw_grad": pricing_grad_raw(k),
        "scaled_loss": pricing_loss_scaled(k),
        "scaled_grad": pricing_grad_scaled(k),
    }
