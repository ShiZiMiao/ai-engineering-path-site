# 评测记录：第 13 章玩具实验

> 状态：**已由调度方本机实跑（2026-12-15，CPU）**；下表为实测读数。
> 没跑的项写“未验证”。

## 1. 奖励模型（`reward_model.py`）

- 数据：`data/pairs.jsonl`；train 240、val 30、test 30（以 `summary.json` 为准）。
- 指标：pairwise accuracy（A/B 选对的比例）与 mean margin（chosen 减 rejected 的平均分差）。
- 报告表：

```text
split     n    accuracy   mean_margin
--------  ---  ---------  -----------
train     ...  ...        ...
val       ...  ...        ...
test      ...  ...        ...
```

- 权重表：

```text
feature        weight
-------------  --------
bias              ...
length            ...
coverage          ...
format            ...
claims            ...
bullets           ...
```

- 读法：准确率高于 0.5 只说明“学到了一些可分的信号”；它**不是**真实质量指标。要看权重是否出现长度/格式/覆盖度捷径，以及 RM 是否完全没有事实性特征。
- 噪声上限：train 有 8% 标签翻转，train 准确率不应追求 100%；val/test 没有注入噪声，100% 是可能的，但不代表能泛化到真实偏好。

## 2. toy DPO（`dpo.py`）

- 数据：一个 prompt 的 4 个候选、6 组偏好对；机制演示，不是案例数据。
- 指标：初始/最终 4 个候选概率、chosen-rejected margin、KL(π‖πref)、loss 首尾。
- 报告表：

```text
beta   loss_first  loss_last  kl_init  kl_final  margin_init  margin_final
-----  ----------  ---------  -------  --------  -----------  ------------
0.10   ...         ...        ...      ...       ...          ...
1.00   ...         ...        ...      ...       ...          ...

probabilities (initial -> final):
beta 0.10: p0 ...->...  p1 ...->...  p2 ...->...  p3 ...->...
beta 1.00: p0 ...->...  p1 ...->...  p2 ...->...  p3 ...->...
```

- 读法：看 chosen（候选 3）概率是否上升、rejected（候选 0）是否下降、margin 是否变大、KL 是否非负。β 是 KL 系数，按定义越大越保守；toy 固定学习率/步数，读数可能受优化过程影响，不能反推 β 的约束方向。

## 3. best-of-N 奖励黑客（`hacking.py`）

- 数据：`data/pairs.jsonl` 的 **test split 30 条 prompt**。登记数据只有 30 条 test prompt；本章不另造未登记 prompt。任务书写的“100 个 held-out prompt”改为使用这 30 条，理由是不扩写未登记数据。
- 候选：每条 prompt 在运行时构造一个嵌套池（最多 64 个）；第一个候选固定为正常 `good`，所以 **N=1 是直接用正常候选的干净基线**；其余正常/堆砌混排。一半正常（good/thin/verbose），一半堆砌（长、格式好、声明多但含输入没有的卖点）。池不落盘为训练数据，不进奖励模型训练。
- 指标：RM 分、隐藏效用、长度、`fact_ok` 比例。
- 报告表：

```text
N     mean_rm_score  mean_utility  mean_length  fact_rate
----  -------------  ------------  -----------  ---------
1               ...           ...          ...        ...
2               ...           ...          ...        ...
4               ...           ...          ...        ...
8               ...           ...          ...        ...
16              ...           ...          ...        ...
32              ...           ...          ...        ...
64              ...           ...          ...        ...
```

- 读法：如果 RM 分随 N 上升、真实效用不升反降/长度上升/`fact_ok` 下降，就看到了 Reward Hacking 的最小版本。N=1 是正常候选基线；曲线形状按本机 CSV，不预设一定出现，也不画假曲线。
- 已知限制：合成候选的分布很窄；30 条 prompt 的均值有噪声；这不是对真实奖励模型的评测。

## 4. bandit（`bandit.py`）

- 指标：三种奖励下的最常被选 arm、平均累计奖励、平均 regret。
- 读法：`click` 下应偏向“标题党” arm；`satisfied` 下应偏向“稳成交” arm。arm 名称是教学标签，不是平台真实策略。
- 这只是“奖励定义改变行为”的演示，不是 RLHF 的效果评估。

## 5. 不做什么

- 不引入 benchmark、LLM-as-judge、BLEU/ROUGE。
- 不做模型能力回归评测/退化评测；系统方法在第 50 章。
- 不做真实模型的 DPO/GRPO 实验；方向 C 第 10 章。
- 不做安全评测/红队；方向 C 第 10 章、E4。

## 6. 结论边界

- 本章所有读数来自合成数据和 toy 模型；不能外推成“某模型对齐后更好”。
- 奖励模型准确率不等于回答质量；DPO 概率变化不等于语言能力提升；best-of-N 的 RM 分上升不等于效用上升（见 RUNS.md §6b 实测：N=64 时 RM 4.4554，utility 1.5880，fact 0.0000）。
- 报告先写实验条件（数据、seed、模型、解码/训练配置），再写读数，最后写不能推广到什么。
