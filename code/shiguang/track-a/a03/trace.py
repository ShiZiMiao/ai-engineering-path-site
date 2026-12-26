"""A3 轨迹记录导出入口；实现见 trajectory.py。

代码内部统一从 `trajectory` 导入（避免与 Python 标准库 `trace` 同名造成混淆）。
"""

from __future__ import annotations

from trajectory import append_trace, estimate_tokens, format_trace

__all__ = ["append_trace", "estimate_tokens", "format_trace"]
