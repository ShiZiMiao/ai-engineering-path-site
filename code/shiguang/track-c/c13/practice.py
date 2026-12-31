"""C13 练习起点：4 个 TODO；tests/test_practice.py 在未实现时自动 skip，实现后按断言校验。

每个函数的输入输出格式写在 docstring 里；夹具是测试夹具，不是数据集；
练习只验证函数行为，不产生业务读数，也不是任何模型能力或论文复现结论。
"""

from __future__ import annotations


def kd_loss(
    student_logits: list[float],
    teacher_logits: list[float],
    label: int,
    temperature: float,
    alpha: float,
) -> float:
    """TODO 1：KD 损失 = alpha*T^2*CE(教师软分布, 学生软分布) + (1-alpha)*CE(硬标签, 学生硬分布)。

    其中软分布是 softmax(z_s / T)、softmax(z_t / T)，硬分布是 softmax(z_s)；交叉熵按 −Σ p log q 计。
    输入：两个等长的 logits 列表；label 合法下标；temperature > 0；alpha ∈ [0, 1]。
    输出：float。约定：非法数值抛 ValueError。
    """
    raise NotImplementedError("TODO 1: kd_loss")


def remaining_params(scheme: str, hidden: int, features: int, sparsity: float) -> int:
    """TODO 2：剪枝后剩余参数量。unstructured：round(total×(1-sparsity))；structured：round(h×(1-sparsity))×features。

    输入：scheme ∈ {"unstructured","structured"}；hidden/features 为正整数；sparsity ∈ [0,1)。
    输出：int。约定：非法参数或结构化比例不能整除（非整数行）抛 ValueError。
    """
    raise NotImplementedError("TODO 2: remaining_params")


def ties_trim_mask(task_vectors: list[list[float]], top_k_pct: float) -> list[list[float]]:
    """TODO 3：TIES 的 trim 步——每个任务向量只保留全局 |tau| 最大的 ceil(total×top_k_pct) 个，其余置 0。

    输入：task_vectors 为非空、等长的向量列表；top_k_pct ∈ (0, 1]。
    输出：与输入同形状的新列表（不修改输入）。约定：非法参数抛 ValueError。
    """
    raise NotImplementedError("TODO 3: ties_trim_mask")


def claim_status(
    original: float,
    reproduced: list[float],
    tolerance: float,
    level: str,
    seed_count: int,
    trend: str | None = None,
) -> str:
    """TODO 4：单条主张的复现状态。

    - reproduced：level="bitwise" 且所有复现值与原文完全相等；
    - statistical_only：均值在容差内，且满足其一——level="bitwise" 未全等但 seed_count ≥ 2；或 level ∈ {"statistical","trend"} 且 seed_count ≥ 2（单 seed 不得宣称统计复现；level="trend" 在容差内也归 statistical_only）；
    - trend_only：level ∈ {"statistical","trend"}、均值超容差，且 trend 方向一致（"higher" 均值>原文，"lower" 均值<原文）；"same" 只表示均值落在容差内，走 statistical_only 不产生 trend_only；
    - not_reproduced：以上都不满足；level="paper_only" 返回 "paper_only_unverified"。
    输入：original 为原文值；reproduced 为非空数值列表；tolerance ≥ 0；level ∈ {"bitwise","statistical","trend","paper_only"}；
    seed_count 为 seed 数；trend 可为 None/"higher"/"lower"/"same"。输出：str。约定：非法参数抛 ValueError。
    """
    raise NotImplementedError("TODO 4: claim_status")
