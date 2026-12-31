"""A14 练习起点：4 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
对照公共模块 inference-deploy 的检查/计算口径，但不要求导入它（只依赖标准库）。
"""

from __future__ import annotations

from typing import Any


def triage_symptom(symptom: str) -> str:
    """TODO 1：给一个推理服务症状返回“首查哪一段”。

    输入：`symptom` 取下列六值之一；输出：对应的排查段名。

    映射：
    - "oom" → "vram_and_concurrency"（权重显存与并发）
    - "ttft_high" → "queue_and_prefill"（排队与 prefill）
    - "p95_spike" → "tail_requests"（尾部请求）
    - "retry_storm" → "timeouts_and_retries"（超时与重试配置）
    - "readiness_misjudge" → "health_vs_readiness"（健康与就绪端点）
    - "config_not_effective" → "config_loaded"（配置加载与版本）

    约定：未知 symptom 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: triage_symptom")


def cost_per_million_tokens(params: dict[str, Any]) -> float:
    """TODO 2：按示例参数算每百万 token 成本。

    公式（与公共 cost 子命令一致）：
    总成本 = instances × gpu_per_instance × hourly_cost_per_gpu_example × hours
    有效 token = instances × tokens_per_second × utilization × hours × 3600
    每百万 token 成本 = 总成本 ÷ 有效 token × units。

    必需键：hourly_cost_per_gpu_example、gpu_per_instance、instances、utilization、
    tokens_per_second、hours、units。缺键或 utilization 不在 (0, 1] 时抛 ValueError。
    返回保留 6 位小数的浮点数。
    """
    raise NotImplementedError("TODO 2: cost_per_million_tokens")


def required_instances(scenario: dict[str, Any]) -> tuple[int, int]:
    """TODO 3：按容量场景算所需实例数（常态档，P95 档）。

    公式（与公共 capacity 子命令一致）：
    常态需求 = target_rps × avg_output_tokens
    峰值需求 = 常态需求 × (1 + headroom_ratio)
    所需实例数 = 向上取整(峰值需求 ÷ tokens_per_second)
    P95 档用 p95_output_tokens 替换 avg_output_tokens 再算一遍。

    必需键：target_rps、headroom_ratio、avg_output_tokens、p95_output_tokens、
    tokens_per_second。缺键或任一值不大于 0 时抛 ValueError；p95_output_tokens <
    avg_output_tokens 时抛 ValueError。返回 (常态档实例数, P95 档实例数)。
    """
    raise NotImplementedError("TODO 3: required_instances")


def pick_form(scenario: dict[str, Any]) -> tuple[str | None, str]:
    """TODO 4：按选型场景返回 (建议形态, quality_gate)；无合格形态返回 (None, ...)。

    场景必需键：sla_latency、load_shape、gpu_budget_gb、data_sensitivity、ops_capacity、
    allowed_forms；可选 model_params_b（默认 7）。缺键抛 ValueError。

    规则（与公共 select 的契约同口径的简化版）：
    - 形态与条件：
      - online_serving：load_shape == "online_realtime"，sla_latency ∈ {low, medium}，
        ops_capacity ∈ {basic, dedicated}，数据敏感度不限；
      - offline_batch：load_shape == "offline_batch"，sla_latency == "relaxed"，
        ops_capacity ∈ {basic, dedicated}，数据敏感度不限；
      - managed_api：load_shape ∈ {low_volume, online_realtime}，sla_latency ∈ {low, medium}，
        运维能力不限，但 data_sensitivity 必须为 "public"（数据可出域）。
    - 只在 allowed_forms 内挑；按 online_serving → offline_batch → managed_api 顺序取第一个合格形态。
    - quality_gate：建议形态为 managed_api → "not_required_by_quantization_choice"；
      若 gpu_budget_gb 为 None 或 model_params_b × 2.0 ≤ gpu_budget_gb → "not_required_by_quantization_choice"；
      否则需要量化 → "required"。
    - 无合格形态时返回 (None, "not_required_by_quantization_choice")。
    """
    raise NotImplementedError("TODO 4: pick_form")


__all__ = [
    "cost_per_million_tokens",
    "pick_form",
    "required_instances",
    "triage_symptom",
]
