# A18 增长：埋点、反馈闭环、灰度 测试夹具数据卡

> **性质**：合成**测试夹具**，不是数据集、不是平台真实埋点日志/用户反馈/增长读数，**不进入案例圣经**；由 `a18/data.py` 运行时生成（`source=synthetic`、`license=教学示例`、固定内部 seed、ID 前缀泛化 `XE`/`XF`/`XG`/`XS`/`XD`）；不新增案例数据事实，不用于生产选型、业务读数或增长结论。
> **口径**：事件契约、分类法、状态流、SLA、切片下限、灰度比例与护栏阈值均为**教学示例参数**，不是平台规则、埋点规范或 SLO。

## 1. 生成与复跑

```powershell
cd code/shiguang/track-a/a18
python main.py data
```

- 生成器：`code/shiguang/track-a/a18/data.py`；`gen_seed=3081`（本章不做 train/dev/test 切分，因此没有 `split_seed`）。
- 产物：`data/events.jsonl`、`data/feedback.jsonl`、`data/sellers.json`、`data/exposures.jsonl`、`data/summary.json`。
- 计数与分布以 `data/summary.json` 为准；`data/` 已被 `.gitignore` 忽略，不提交。
- 本目录夹具独立自持：不引用、不复制 A17 目录或夹具文件；字段命名与 A17 语义对齐但文件互不共用。

## 2. 规模与字段

| 产物 | 设定 |
|---|---|
| 事件流 `events.jsonl` | 94 条 `XE0001–XE0094`：`draft_created` 40 条、`draft_decided` 30 条、`item_published` 24 条；字段 `event_id, event_name, event_time, processing_time, schema_version, seller_id, draft_id`（按事件另有 `channel` / `seller_segment` / `decision` / `item_id`），以及可选关联键 `request_id` / `trace_id`（对齐 A5/A15 字段口径） |
| 反馈 `feedback.jsonl` | 12 条 `XF0001–XF0012`：字段 `feedback_id, channel, category, severity, status, owner, created_at, summary, action`（`wont_fix` 带 `reason`，`duplicate` 带 `merged_into`） |
| 卖家 `sellers.json` | 60 个 `XS0001–XS0060`：前 20 个 `new`，其余 `returning` |
| 曝光 `exposures.jsonl` | 按 `stage_1`（10%、`all`）确定性分桶生成 `XG…`：字段 `exposure_id, rule, stage, segment, version, seller_id, exposure_time, request_id, trace_id` |

## 3. 口径

- 事件名与字段只用于教学校验；不在契约内的事件、缺必填、类型不符、PII 字段、重复 `event_id`、超窗迟到分别给原因码。
- `channel` 取 `in_app_rating`/`free_text`/`ticket`/`interview_summary`；`category` 取 `bug`/`usability`/`pricing`/`trust`/`other`；`severity` 取 `high`/`medium`/`low`，SLA 示例 24/72/168 小时。
- 闭环状态 `new → triaged → in_progress → resolved → closed`，另有终态 `wont_fix`/`duplicate`；终态占全部反馈的比率即闭环率；超时未闭环（`overdue_open`）只算处理中 `new`/`triaged`/`in_progress`，`resolved` 已处理完待确认、不计入。
- 灰度分桶 `sha256("a18:" + version + ":" + seller_id)` 前 8 位十六进制 mod 100，命名空间 `a18:` 与 A17 区分。
- 护栏键序固定：`error_rate`、`negative_feedback_rate`、`p95_ms`、`cost_per_1000`、`reject_rate`；阈值为示例参数。

## 4. 不适用与边界

- 不是平台真实埋点日志、真实用户反馈、真实转化率或增长收益，不写“增长了多少”。
- 不是 A/B 实验数据；分阶段灰度不设对照组、不估因果，实验设计只回链基础册第 25 章与 B9/B10。
- 不登记案例圣经、不改 §6.33/§6.34；`fixtures/` 全部是测试夹具，不是数据集。
