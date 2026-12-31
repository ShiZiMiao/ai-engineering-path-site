# B2 评测协议 / 评测卡（构造示例）

> **构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经。** 本文件按构造评估报告样例填写，说明一页评测协议应固定哪些项；所有数值均为手写示例，不是任何真实模型结果，也不作为验收标准答案。

| 项 | 填写内容 |
|---|---|
| 评测集版本 | `eval-demo-v1`（构造示例）；改题/改口径要升版本并重跑基线 |
| 切分与 seed | 时间切分，`time_col=event_time`，`seed=0`（构造示例）；说明按时间滚动还是按组切分 |
| 代码与数据版本 | 代码 `working-tree`；数据 `constructed-v1`；复跑命令见下 |
| 主指标 | 分类：F1；回归/排序按任务替换；分类/回归公式回链基础册第 29 章，不重推 |
| 护栏指标 | 例如延迟 P95、成本/千次、关键切片指标；主指标涨而护栏破不发版 |
| 切片与样本量 | 整体 `all` 与至少两个切片（如 `slice_a`）；每片写样本量 `n`，过小切片标“波动大、不作结论” |
| 区间 | 二项比例区间或配对差值区间（构造示例可写占位，实际计算用公共源 `python main.py interval`） |
| 阈值与校准 | 业务阈值与代价口径写清；概率是否校准过；校准深入回链后续章 |
| 成本与延迟 | `latency_p95_ms`、`cost_per_1k` 等护栏；不接受“指标涨但成本翻倍” |
| 基线 | 基线版本与基线指标；候选相对基线的差值；模型能力回归评测用固定版本评测集 |
| 不适用 | 例如“离线评估不能替代线上 A/B 结论”；列出不能回答的问题 |
| 风险 | 样本偏差、评测集规模不足、切分泄漏、离在线分布差异等 |
| 字段核对命令 | `python report_check.py --report fixtures/constructed_eval_report_complete.json --out out/report_check_complete.json`（**只核对报告字段，不执行评测或回归门禁**；评测/门禁复跑命令见下） |
| 评测/门禁复跑命令 | 在 `code/shiguang/common/evaluation/` 下：`python main.py metrics --task classification`（以该 README 为准）；门禁对照：`python main.py gate --baseline fixtures/fixture_baseline.json --candidate fixtures/fixture_candidate.json --out out/gate.json`（注入退化用 `fixtures/fixture_candidate_degraded.json`，退出码 1）；本文件是评测协议模板，不绑定固定模型，复跑读数以构造夹具为准 |
| 结论边界 | 构造示例，不代表任何真实模型；不写平台真实结论、跑分或榜单 |

**离线→上线前最小检查**：评测集版本固定且无泄漏 → 指标与业务问题对齐（含护栏）→ 切片与样本量、区间 → 阈值与校准 → 成本与延迟 → 模型能力回归评测无退化 → 上线验证入口（A/B 只作在线评估黄金标准引子，实验设计留 B9）。
