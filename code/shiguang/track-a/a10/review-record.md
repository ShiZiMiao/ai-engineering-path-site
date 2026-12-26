# A10 AI 生成代码审查记录（review-record）

> 口径：AI 生成代码必须有人工核对记录；未运行项如实写“未运行/待调度方实跑”；离线检查不是真实模型评测，不连接真实网关/云缓存/向量库。

## 1. 意图

在 A5–A9 的服务与前端之上，用离线 CPU-only 的 Python 标准库教学代码演示模型路由与回退、token 预算与裁剪、精确缓存与 TTL/隔离、语义缓存与三类误命中校验、批处理与部分失败、成本核算表与 P50/P95 延迟、降级回退；全部夹具为构造示例，不调用真实模型/外部 API/云缓存/向量库。

## 2. 改动（第 1 轮审核后）

- `ledger.py`：`cache_hit` 行改为**节省行**（不计入成本合计与 `usage_by_stage`）；`cache_hit_per_1m_tokens` 定义为节省单价；新增 `cache_saved_tokens`、`saving_amount`、`saving_pending_price`；成本合计只要求计费单价已填；`percentile` 改为真正最近秩 `ceil(pct/100 × n) − 1`；新增 `latency_comparison`。
- `main.py`：`demo-ledger` 输出成本（`0.004944`）与节省额（`0.000026`）分开、显示对比字段；`demo-batch` 输出 `batch_status`。
- `batch.py`：新增 `batch_status` 属性（`ok`/`failed`/`empty`）。
- `semantic_cache.py`：`validate_hit` 顺序与正文一致（TTL/作用域 → 时间 → 歧义与多实体 → 实体 → 否定/条件）；`lookup` 补跨租户过滤注释。
- `fixtures/route_table.json`、`fixtures/requests.json`：新增 `tenant-premium` 规则与 Q007。
- `fixtures/latency_samples.json`：新增 `fallback_total_ms`。
- `check_cost_latency.py`、`tests/test_a10.py`、`tests/test_cost_latency.py`：同步新断言与新用例。
- 正文与图：统一请求顺序（先路由选档→预算→缓存→未命中执行路由）、重画降级决策图、修正成本口径与延迟字段、补 L3 地图四栏表、重写 §5 跨租户与校验顺序说明、重写必做 3/4/7。
- 文档：README/RUNS/CHECKLIST/DATA_CARD 同步；RUNS 记录第 1 轮审核环境对改前版本的实跑结果，改后待调度方实跑。

## 3. 我跑了什么

- 第 1 轮审核环境（只读，对**修改前**版本）实跑：`python -B main.py check` 9/9 通过；6 个 demo 跑通且与正文节选一致；`ruff check --no-cache .`、`ruff format --check --no-cache .` 通过；`pytest` 因未安装未运行；`compileall` 因只读目录写不了 `__pycache__` 未完成。
- 本轮（修改后）环境：**未执行命令**（无执行权限），改动仅做静态核对；`main.py check`、`pytest`、`ruff`、`format`、`compileall`、`quarto render`、`count_cjk.py` **待调度方实跑**。

## 4. 我查了什么（静态）

| 项 | 核对内容 |
|---|---|
| 成本口径 | `cache_hit` 只进 `saving_rows` / `cache_saved_tokens` / `saving_amount`，不进 `cost_rows` / `usage_by_stage` / `total_amount`；`pending_price` 只看计费行；`saving_pending_price` 只看节省行；成本公式与正文一致；示例价下 `880/1e6×2 + 398/1e6×8 = 0.004944`、节省 `52/1e6×0.5 = 0.000026` |
| 分位数 | `percentile` 公式 `math.ceil(pct/100 × n) − 1`；`[1,2,3,4]` P50=2、P95=4；与基础册第 51 章 `batchlab.percentile` 同定义；正文与 README 注明 A2 下标不同、不改 A2 |
| 延迟 | 夹具键与正文/图一致（`cache_hit_total_ms`、`cache_miss_total_ms`、`fallback_total_ms`、`semantic_check_ms`、`route_ms`、`batch_total_ms`）；`latency_comparison` 有命中节省与批处理/回退额外延迟；`usage_log.json` 的 `latency_ms` 不进账本（DATA_CARD/usage_log note 已注明） |
| 语义校验顺序 | 代码顺序：TTL/作用域 → 时间 → `UNCERTAIN_WORDS` → 多实体 → 实体 → 否定/条件；正文/图/代码节选注释一致；新增 `test_semantic_validate_order_time_before_uncertain` 与检查器断言 |
| 跨租户 | `lookup` 在相似度前按 `entry.scope != lookup_scope` 过滤，返回 `below_threshold`；正文/图/README 写明与精确缓存 `scope_mismatch` 的区别 |
| 批处理 | 注释改为缓存命中由调用方 `cache_hit_ids` 注入；正文说明 `processing_ms` 为批内最大单项延迟（简化口径）；`batch_status` 三态；新增全失败测试与检查器断言 |
| L3 地图 | §8 改为四栏表（解决什么/风险/为什么不在本章验收/归哪章），删除“每条要写……”元指令；Mermaid 加 L3 未验证节点 |
| 路由租户 | `route_table.json` 增 `tenant-premium`（`tenant_tier=premium`）；`requests.json` 增 Q007；正文/图/检查器/pytest 同步 |
| 顺序 | §1、图 1（SVG 标题/desc/节点）、§2、§3、§4、§8 Mermaid 统一为“先路由选档 → 预算 → 精确缓存 → 语义缓存 → 未命中执行路由” |
| 必做 3/4/7 | 必做 3 给出具体改写点（`compute_budget` 的 `<= 0`）；必做 4 加跑 `demo-semantic`；必做 7 改为填两个计费价核对 `0.004944`，再填节省价核对 `0.000026` 单列 |
| 边界 | 不改 A1–A9；不发布；不写 `published.txt`；无真实 PII/密钥；未写死价格与模型名 |

## 5. 发现

- 第 1 轮 P0/P1 问题均已在正文、代码、夹具与测试中统一；P2 中与口径直接相关的项（§7 字段、L3 表、必做 3/4、`shared`/`extra` 示例、`usage_tokens` 字段对应、`回源/误拦/单发/熔断` 解释、术语“模型能力回归评测”）一并修正。
- 本轮改动后尚未复跑命令，存在残余风险：新断言与格式化可能需按实跑输出微调（如长正则行、字典换行、`2.6e-05` 的浮点显示）。

## 6. 结论

改动口径已在代码、夹具、测试、正文与图中对齐；第 1 轮审核环境对改前版本的 `check` 9/9 与 6 个 demo 通过记录在 RUNS；改后版本待调度方实跑回填。在调度方实跑通过前，不宣称“已通过工程门”。

## 7. 残余风险与未运行项

- `main.py check`、6 个 `demo-*`、`pytest`、`ruff check`、`ruff format --check`、`compileall`、`quarto render`、`count_cjk.py`：本轮改后**待调度方实跑**。
- pytest 需联网安装；离线或装不上时 `main.py check` 与 6 个 demo 仍可只靠标准库运行。
- 语义缓存是字符 n-gram 余弦教学实现，只看字面，阈值 0.55 为构造值；`below_threshold` 与校验拒绝是两层。
- `batch.py` 是本地教学实现，`processing_ms` 取批内最大单项延迟为简化口径；真实批处理 API 的异步队列、完成通知与计费规则未实现。
- 真实模型/网关/云缓存/向量库/批处理 API/成本监控平台：只给 L3 地图，未接入、未验证。
- 本目录代码为教学示例，不构成生产级路由、缓存或成本核算方案。
