"""C4 练习起点：4 个 TODO；tests/test_c04.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；空输入也有明确约定。
"""

from __future__ import annotations

from typing import Any

LADDER = ["queue_wait", "shorten_output", "smaller_or_quantized_model", "async_or_cache"]


def triage_symptom(symptom: str) -> str:
    """TODO 1：给一个推理服务症状返回“首查哪一段”。

    输入：`symptom` 取下列六值之一；输出：对应的排查段名。

    映射：
    - "oom" → "vram_and_concurrency"（权重显存与并发）
    - "ttft_high" → "queue_and_prefill"（排队与 prefill）
    - "tpot_high" → "decode_and_concurrency"（decode 与并发）
    - "p95_spike" → "tail_requests"（尾部请求）
    - "retry_storm" → "timeouts_and_retries"（超时与重试配置）
    - "readiness_misjudge" → "health_vs_readiness"（健康与就绪端点）

    约定：未知 symptom 抛 ValueError。
    """
    raise NotImplementedError("TODO 1: triage_symptom")


def can_degrade(record: dict[str, Any]) -> tuple[bool, list[str]]:
    """TODO 2：按降级版本与回滚记录返回 (是否可切降级版本, 阻断原因列表)。

    规则（与公共模块 degrade 的质量门/回滚口径同源）：
    - degraded_version.quality_gate 必须为 "required"；
    - degraded_version.evaluation_evidence 必须是非空字符串；
    - rollback 必须有 previous_version、trigger、checklist 三个非空字段；
    - 满足以上条件返回 (True, [])；空字典返回 (False, [...]) 且原因非空。
    """
    raise NotImplementedError("TODO 2: can_degrade")


def cost_per_million_tokens(params: dict[str, Any]) -> float:
    """TODO 3：按示例参数算每百万 token 成本。

    公式（与公共 cost 子命令一致）：
    总成本 = instances × gpu_per_instance × hourly_cost_per_gpu_example × hours
    有效 token = instances × tokens_per_second × utilization × hours × 3600
    每百万 token 成本 = 总成本 ÷ 有效 token × units。

    必需键：hourly_cost_per_gpu_example、gpu_per_instance、instances、utilization、
    tokens_per_second、hours、units。缺键或 utilization 不在 (0, 1] 时抛 ValueError。
    返回保留 6 位小数的浮点数。
    """
    raise NotImplementedError("TODO 3: cost_per_million_tokens")


def fired_steps(observation: dict[str, Any], thresholds: dict[str, Any]) -> list[str]:
    """TODO 4：按阶梯顺序返回被触发的降级档位名。

    触发条件（与公共 degrade 契约一致）：
    - queue_wait：queue_ratio >= queue_ratio_warn
    - shorten_output：p95_total_s >= p95_slo_s
    - smaller_or_quantized_model：error_rate >= error_rate_warn
    - async_or_cache：上述三项同时达到
    空 observation 或空 thresholds 抛 ValueError；缺必需键也抛 ValueError。
    """
    raise NotImplementedError("TODO 4: fired_steps")
