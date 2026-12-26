# A10 交付检查清单（CHECKLIST）

## 结构与口径

- [x] 正文：`book/track-a/10-cost-latency.qmd`，H1 `# 成本与延迟`（不写章号）
- [x] 前置：A5–A9；下一章问题指向 A11《数据管道与标注》
- [x] 概念簇 3 个：C-A10-1 路由与预算（§2–§3、§6）；C-A10-2 缓存与误命中（§4–§5）；C-A10-3 成本核算与降级（§7–§8）；每簇均有类比（医院分诊与配药；前台便签与“相似问题”登记本；家庭账本与应急开关）
- [x] 内容边界按定稿 §3.3 第 10 条与内容规范成本与缓存条：模型路由（§2）、最小供应商接口（§2，仅示意）、token 预算（§3）、精确缓存 + TTL + 缓存键约束（§4）、语义缓存与三类误命中 + 命中后校验（§5）、个性化/鉴权数据不进共享缓存（§4、§8）、批处理（§6）、成本核算表与 P50/P95（§7）、降级与回退（§8）、L3 地图（§8）
- [x] 请求顺序全章统一（§1、图 1、§2–§4、§8 决策图）：先按规则表选档位 → 预算（用档位参数）→ 精确缓存（键含 tier）→ 语义缓存 → 未命中回源执行路由
- [x] 不写平台产品教程、不写就业承诺、不新增数据事实、不改案例圣经
- [x] 单价占位全为 null、不写死价格与模型名；档位用逻辑名 `small`/`standard`/`strong`
- [x] 离线 CPU-only 是唯一验收路径；真实网关/云缓存/向量库/批处理 API/监控平台标“未运行/未验证”
- [x] 图片放 `book/track-a/assets/images/a10/`，正文写 `assets/images/a10/...`，浅/深成对；另有 1 张 Mermaid；不做动画
- [x] 正文不写内部案例编号、方向名、裸章号；跨章用 A5–A9/A11–A16，基础册用“基础册第 N 章”

## 代码与测试

- [x] 路由：`router.py` 规则表与代码分离（含 `tenant-premium` 租户条件规则与 `requests.json` 的 Q007）；`Provider` 最小接口 + `StubProvider`；每规则/默认都有 `fallback_tier` 且不等于主档位；主路由失败回退一次、双失败 `degraded` 不无限重试
- [x] 预算：`prompt_budget = context_window_est − output_reserve`；`output_reserve <= 0` 报错；裁剪保留 system 与当前 user、从最旧轮次丢；连 system + 当前 user 都超预算返回 `over_budget`；估算与 `usage` 分字段
- [x] 精确缓存：键含 tier/temperature/max_output_tokens/system_prompt_version/归一化 prompt/kb_version/scope；缺字段报错；TTL 过期按未命中；`no_store` 写入前拦截；跨租户 `scope_mismatch`；`safe_get` 故障 fail-open；`max_entries` 淘汰（删 `created_at_ms` 最早）与 `evicted` 统计
- [x] 语义缓存：字符 n-gram 余弦（不装嵌入模型）；校验顺序与正文/图/代码一致（TTL/作用域 → 时间 → 歧义与多实体 → 实体集合 → 否定/条件）；跨租户在候选前按作用域过滤返回 `below_threshold`（`validate_hit` 的 `scope_mismatch` 仅直接校验/测试用）；`no_store` 不写入、返回 `no_store`；不确定按 `uncertain`
- [x] 批处理：交互请求不进批；按 `max_batch_size` 切批；单项失败隔离、有限重试；用量汇总；总延迟 = 等待 + 处理；`processing_ms` 为批内最大单项延迟（简化口径）；`batch_status` = `ok`/`failed`/`empty`；缓存命中由调用方 `cache_hit_ids` 注入
- [x] 成本核算表：列含 stage/usage/unit/unit_price/amount/basis/shared/extra/note；`cache_hit` 为节省行、单列、不计入成本合计与 `usage_by_stage`；`cache_hit_per_1m_tokens` 为节省单价；成本合计只要求计费单价填齐（`pending_price`），节省单价留空只让 `saving_amount=None`（`saving_pending_price`）；示例单价下成本 `0.004944`、节省额 `0.000026`；P50/P95 用真正最近秩 `ceil(pct/100 × n) − 1`（与基础册第 51 章同定义，与 A2 不同，正文写明）
- [x] 延迟：夹具键 `cache_hit_total_ms` / `cache_miss_total_ms` / `fallback_total_ms` / `semantic_check_ms` / `route_ms` / `batch_total_ms`；`latency_comparison` 给出命中节省与批处理/回退额外延迟；`usage_log.json` 的 `latency_ms` 不进账本与 P50/P95（DATA_CARD 已注明）
- [x] 离线检查：`check_cost_latency.py` / `main.py check` 9 项，文本/结构 + 小段行为；pytest 正反例与新增用例（租户规则、校验顺序、全失败批与 `batch_status`、只填计费单价、最近秩 `percentile([1,2,3,4], 50)==2.0`、延迟对比）
- [x] `main.py` 7 个命令（check + 6 个 demo）离线可跑
- [x] 只读边界：不改 A1–A9；不改主 `book/_quarto.yml`、`_quarto-publish.yml`、`index.qmd`、`published.txt`

## 未运行 / 待验证（不得写成已完成）

- [ ] 第 1 轮修改后的 `python main.py check` / 各 `demo-*` / `pytest` / `ruff` / `format` / `compileall` / `quarto render` / `count_cjk.py`：**待调度方实跑**（第 1 轮审核环境对改前版本实跑过 `check` 9/9、6 个 demo、`ruff`；pytest 未装未运行，见 `RUNS.md`）
- [ ] 真实模型/供应商 SDK/网关、真实云缓存、语义缓存框架/向量库、供应商批处理 API、成本监控平台：**未运行/未验证**（L3 地图）
- [ ] macOS/Linux、远端 CI、干净环境重装依赖：未验证
- [ ] 正式发布：不发布；`a10` 未写入 `published.txt`
