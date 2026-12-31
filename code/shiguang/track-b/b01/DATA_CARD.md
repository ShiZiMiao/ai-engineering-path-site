# B1 数据卡：§6.12 只读派生视图

> **派生视图，来源 §6.12，不改源；教学运行产物。**
> 本卡只记录派生视图与检查口径，不改写 §6.12 的登记设定；不发布、不作为验收标准答案、不新增数据登记条目。

| 项 | 内容 |
|---|---|
| 名称 | B1 §6.12 只读派生视图（合成买家 90 天行为表） |
| 来源 | `code/shiguang/foundation/ch32/data.py` 运行时 `generate_users(seed=2032)`；B1 通过 `code/shiguang/track-b/b01/view.py` 只读调用，不复制生成器、不改源、不落盘 |
| 派生关系 | 派生视图，来源 §6.12，不改源；不是新数据集，不是 §6.3 的聚合；`orders_90d`/`gmv_90d` 由生成器直接生成 |
| 字段 | `user_id`（索引，不进特征）；`orders_90d`、`gmv_90d`、`views_90d`、`active_days_90d`、`days_since_last_active`、`return_rate`、`category_count`（7 个行为特征，保留原字段名） |
| 规模与计数 | 600 行；缺失 0、重复 0（只读视图由生成器产生，不落盘） |
| 切分与 seed | seed=2032（只读生成器口径，不新造 seed）；**无 split 列、无日期列、无分组列、无标签列**；不做时间切分，不新增切分 |
| 许可与隐私 | 数据许可：待确认 / 教学示例；合成数据，无第三方许可，无真实个人信息，不写具体许可证名（本视图无行字段 `license`；教学示例标签只写在卡片许可栏） |
| 偏差与不适用 | 90 天窗口汇总表，不能做时间趋势/时间切分；`return_rate=0` 对 0 单用户是教学约定；`category_count` 是浏览口径；生成组与注入异常是生成装置，不能当业务结论；不用于 P1 定价/风控/平台真实结论；不与 §6.3 订单表 join/对账 |
| 角色映射 | `contract.json`：`id_col=user_id`；`time_col`/`group_col`/`text_col`/`label_col`/`split_col` 均为 `null`；缺失率阈值 0.0 |
| 数据测试 | `run_checks.py` 调公共源 `checks.run_checks`：schema `pass`、distribution `pass`、leakage `skip`（契约 `split_col` 为 null，原因写入 `skipped`） |
| 维护命令 | `python run_checks.py`；`python -m pytest -q`；`python -m ruff check .`；`python -m ruff format --check .`；`python -m compileall -q .` |
| 可选对照 | `view.load_orders_readonly()` 只读 §6.3 `orders.csv`（60 行原始/56 条唯一业务键）作单表清洗对照；不 join、不对账、不合并 |
| 复现清单 | 本目录尚未纳入版本库，代码 commit 不适用（当前为工作区版本；纳入版本库后回填真实 commit）、数据版本=本数据卡、seed=2032、config=`contract.json`、命令见 README §4、结果位置 `out/check.json`（不入 git）；未验证项见 `review-record.md` |
| 版本 | 工作区版本；`contract.json` 为 v1（角色映射）；源数据节变化时重读并更新本卡 |

**数据卡与复现清单的分工**：本卡回答“这份派生视图是什么、能查什么、不能用于什么”；复现清单（见 README §4 与 `RUNS.md`）回答“怎么跑、用哪版代码与 seed、结果落哪”。
