# A12 评测协议（构造示例）

> **构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经。** 所有数值均为手写示例，不是任何真实模型或平台的结果，也不作为验收标准答案。

| 项 | 填写内容 |
|---|---|
| 评测集版本 | `constructed-eval-demo-v1`（构造示例）；改题/改口径要升版本并重跑基线 |
| 切分 | dev/test 两段（构造示例）：dev 调参，test 只评一次；不重跑 test、不据 test 调参 |
| seed | `0`（构造示例）；区间/bootstrap 的 seed 以公共契约 `code/shiguang/common/evaluation/fixtures/contract.json` 的 `bootstrap_seed` 为准，不另设默认值 |
| 主指标 | `retrieval_recall_at_3`（构造示例；RAG 分科示意；分类/回归/排序按任务替换） |
| 护栏指标 | `latency_p95_ms`、`cost_per_1k`、`safe_degrade_rate`（构造示例；主指标涨而护栏破不发版） |
| 切片与样本量 | `all=30`、`slice_faq=7`、`slice_policy=6`（构造示例；看涨点要拆切片，小切片只作观察） |
| 区间 | Wilson 区间 + 配对差值 bootstrap 区间（`type=wilson_and_paired_bootstrap`，`seed=20261223`，`confidence_level=0.95`；只核对字段，实际计算用公共包 `main.py interval`） |
| 成本与延迟 | `latency_p95_ms=120`、`cost_per_1k=0.8`（构造示例；口径回链 A10 与基础册第 51 章） |
| 复跑命令 | `python protocol_check.py --protocol fixtures/constructed_protocol_complete.json`（只核对协议字段；指标/门禁复跑命令见公共包 README） |
| 不适用 | 不做线上 A/B 结论，只作构造示例 |
| 风险 | 构造样例，不代表真实模型或平台结果；样本小，不能报显著性 |

**离线到上线前最小检查**：评测集版本固定且无泄漏 → 主指标与护栏对齐 → 切片与样本量、区间 → 成本与延迟 → 模型能力回归评测无退化 → 小流量验证入口（A/B 只作在线评估的黄金标准引子，实验设计留后续专门章）。

**本文件不是门禁**：`protocol_check.py` 只核对字段与术语，不计算指标，也不替代公共包 `metrics` / `agreement` / `interval` / `calibration` / `gate` / `judge`。
