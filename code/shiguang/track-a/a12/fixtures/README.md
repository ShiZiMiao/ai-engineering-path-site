# A12 夹具说明（构造示例/测试夹具，不是数据集）

本目录所有文件都是**构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经**。
数值均为手写示例，不是任何真实模型/平台的结果，也不作为验收标准答案；不复用 A1–A11 任何读数，
不新增数据登记条目、不新增 seed、不新增 ID 体系（如需 ID 用泛化前缀 `FXA`）。

| 文件 | 内容 | 用途 |
|---|---|---|
| `constructed_protocol_complete.json` | 完整评测协议（构造示例）：评测集版本、切分、seed、主指标、护栏、切片与样本量、区间、成本与延迟、复跑命令、不适用、风险 | `protocol_check.py` 通过路径 |
| `constructed_protocol_missing.json` | 故意缺必填字段的评测协议（构造示例） | `protocol_check.py` 失败路径（退出码 1） |
| `constructed_pair_checks.csv` | 12 行配对 0/1 通过标记（手写示例，只服务 `main.py interval --input ...`），列 `row,sys_v1,sys_v2` | 公共包 `interval` 演示；复用 `code/shiguang/common/evaluation/fixtures/contract.json` 的 `paired_cols` 与 `bootstrap_seed`，不新增 seed |

- 以上文件都不写入 `summary.json`，不作为验收 gold；正文与 README 不预填其运行读数。
- 公共模块 `code/shiguang/common/evaluation/fixtures/` 中的 `contract.json` 与 `fixture_*` 同样是测试夹具，不是数据集。
