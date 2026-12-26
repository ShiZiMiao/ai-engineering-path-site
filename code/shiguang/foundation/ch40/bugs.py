"""第 4 章十种训练故障的注册表。

每条记录是一个“原因族”，对应一个可复现的 flag；正文 §2 的表与
§6 的 symptom atlas 共用这份顺序。故障注入只用于教学，不是生产做法。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class BugSpec:
    """一条训练故障的元数据。"""

    name: str
    layer: str
    title: str
    symptom: str
    fastest_check: str
    fix: str
    section: str


BUGS: tuple[BugSpec, ...] = (
    BugSpec(
        "no-scale",
        "数据",
        "输入未标准化/尺度过大",
        "初始 loss 可能只略高；首层激活可能饱和；final 不一定差",
        "init-loss 看 x 的 mean/std/min/max",
        "标准化/缩放输入；train 统计量复用到 val",
        "§3、§5",
    ),
    BugSpec(
        "misalign",
        "数据",
        "标签错位或随机",
        "loss 平在 ln2 附近；单批也学不动；val acc 接近 0.5",
        "overfit-batch + 标签分布/对齐检查",
        "重新对齐特征与标签；固定索引",
        "§3、§4、§6",
    ),
    BugSpec(
        "nan",
        "数据",
        "输入/标签含 NaN/Inf",
        "首步或前几步 loss=NaN；反向未执行，grad_norm=0",
        "init-loss 的 finite/NaN 计数",
        "清洗/替换；DataLoader 前断言有限",
        "§3、§6",
    ),
    BugSpec(
        "double-sigmoid",
        "模型/损失",
        "损失与输出不匹配（double sigmoid）",
        "初始 loss 偏高；有下限；梯度偏小",
        "检查 forward 末尾是否已 sigmoid，再对 loss 类型",
        "用 logits + BCEWithLogitsLoss，或匹配的 loss",
        "§3、§6",
    ),
    BugSpec(
        "zero-init",
        "模型/损失",
        "初始化全零或过小",
        "首步 loss 贴 ln2；隐藏层首步梯度≈0；后续可能非零",
        "init-loss 的激活/逐层梯度统计",
        "换回默认/合适初始化，打破对称",
        "§5、§6",
    ),
    BugSpec(
        "capacity",
        "模型/损失",
        "容量不足（线性模型学非线性）",
        "降后平台/val gap；单批 PASS 不能排除容量不足",
        "overfit-batch + 全量曲线",
        "加隐藏层/宽度/非线性；系统调参与消融第 5 章",
        "§4、§6",
    ),
    BugSpec(
        "lr-high",
        "优化/超参",
        "学习率太大",
        "可能先降后炸/NaN；本章 lr=10 短跑仍收敛",
        "lr-probe + 逐层 grad norm",
        "降 lr；再查输入尺度/初始化",
        "§5、§6",
    ),
    BugSpec(
        "lr-low",
        "优化/超参",
        "学习率太小",
        "loss 几乎不动；梯度正常但参数更新很小",
        "lr-probe + 逐层 param delta",
        "提 lr；查是否有调度把 lr 降没",
        "§5、§6",
    ),
    BugSpec(
        "no-zero-grad",
        "代码/工程",
        "忘记 zero_grad()",
        "loss 震荡/上升；梯度范数随 step 增大",
        "打印 grad norm；对照 no-zero-grad flag",
        "backward 前清空梯度",
        "§5、§6",
    ),
    BugSpec(
        "partial-optimizer",
        "代码/工程",
        "参数没进优化器/只优化一部分",
        "部分层 param delta=0；loss 下降很慢或平台",
        "逐层 param delta；检查 model.parameters()",
        "把全部可训练参数传给 optimizer；解冻",
        "§5、§6",
    ),
)

BUG_NAMES: tuple[str, ...] = tuple(bug.name for bug in BUGS)
BUG_CHOICES: tuple[str, ...] = ("none", *BUG_NAMES)
BUG_LAYERS: dict[str, str] = {bug.name: bug.layer for bug in BUGS}
