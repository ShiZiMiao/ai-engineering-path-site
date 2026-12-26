# A11 数据卡：A10 用量日志只读派生视图与构造夹具

> **派生视图，来源 A10 构造用量日志，不改源；教学运行产物。**
> 本卡只记录派生视图与检查口径，不改写 A10 夹具或任何登记设定；不发布、不作为验收标准答案、不新增数据登记条目。

| 项 | 内容 |
|---|---|
| 名称 | A11 派生视图（A10 构造用量日志的只读视图） |
| 来源 | `code/shiguang/track-a/a10/fixtures/usage_log.json`；A11 通过 `view.py` 只读加载，不修改/不复制源文件、不落盘数据行 |
| 派生关系 | 派生视图，来源 A10 构造用量日志，不改源；不是新数据集，不是 A10 成本核算表的输入重算 |
| 字段 | `request_id`（唯一键）、`tenant`（分组列）、`task`、`tier`、`input_tokens`、`output_tokens`、`cache_hit`、`fallback_used`、`batch`、`latency_ms`（保留原字段名，不新增） |
| 规模与计数 | 7 行（`R001–R007`，复跑为准）；缺失 0、重复 0（只读视图由源文件产生，不落盘） |
| 切分与 seed | 无可切分日期列、无 split 列、无标签列、无文本列；不新增 seed/切分（A10 源为单日构造样本） |
| 许可与隐私 | 数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名（本视图无行字段 `license`；教学示例标签只写在卡片许可栏） |
| 偏差与不适用 | 单日构造用量、少量行；不能做时间趋势/时间切分/分组切分/标签分布/去重检查；不代表平台真实日志或真实账单；不用于成本、缓存或模型能力结论；不与 A10 其他夹具合并 |
| 角色映射 | `contract.json`：`id_col=request_id`、`group_col=tenant`；`time_col`/`text_col`/`label_col`/`split_col` 均为 `null`；缺失率阈值 0.0 |
| 数据测试 | `run_checks.py` 调公共源 `checks.run_checks`：schema `pass`、distribution `pass`、leakage `skip`（契约 `split_col` 为 null，原因写入 `skipped`） |
| 维护命令 | `python view.py`；`python run_checks.py`；`python run_checks.py --fixture`；`python -m pytest -q`；`python -m ruff check .`；`python -m ruff format --check .`；`python -m compileall -q .` |
| 构造夹具 | `fixtures/fixture_request_log.csv`（14 行，`FX301–FX314`；含 `unknown` 许可、`[手机号]` 占位符与可注入故障）与 `fixtures/constructed_double_label.csv`（16 行，标注员甲/乙）均为**构造示例/测试夹具，不是数据集**；不用于业务读数、不进案例圣经、不作验收 gold |
| 复现清单 | 代码 commit：以仓库实际 commit 为准（未提交时标“工作区版本”）；数据版本=本数据卡；config=`contract.json` 与 `fixtures/fixture_request_log_contract.json`；命令见 README §4；结果位置 `out/check.json`、`out/fixture_check.json`（不入 git）；未验证项见 `review-record.md` |
| 版本 | 工作区版本；`contract.json` 为 v1（角色映射）；A10 源夹具变化时重读并更新本卡 |

**数据卡与复现清单的分工**：本卡回答“这份派生视图是什么、能查什么、不能用于什么”；复现清单（见 README §4 与 `RUNS.md`）回答“怎么跑、用哪版代码与配置、结果落哪”。
