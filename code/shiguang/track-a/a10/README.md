# A10 成本与延迟

本目录是 A10 的教学代码：在 A5–A9 的服务与前端之上，离线演示 **模型路由与最小供应商接口、token 预算与裁剪、精确缓存（键/TTL/隔离）、语义缓存与三类误命中、批处理与部分失败、成本核算表与 P50/P95 延迟、降级与回退**；配一个 **Python 标准库离线检查脚本** `check_cost_latency.py` 与可离线运行的 pytest。

> **构造示例，不是真实账单。** 运行时与离线检查只用 Python 3.12 标准库；**不调用真实模型/外部 API/云缓存/向量库、不联网、不需要 Docker、无 API key**；CPU-only。
> **教学桩不调用真实模型**：`StubProvider` 只返回确定性构造文本，不调用真实模型或网络。
> **路由目标只写逻辑档位** `small`/`standard`/`strong`，不写死模型名与价格；`StubProvider` 是确定性教学桩。
> **单价占位全部为 null**：`fixtures/pricing_placeholders.json` 不给金额，只给公式与用量；填占位价后才换算，且“示例单价”不是报价。`cache_hit_per_1m_tokens` 是**节省单价**：`cache_hit` 行是节省行，单列、不计入成本合计；成本只统计 `input_tokens`/`output_tokens`。
> **所有夹具为构造示例**：请求日志、token 用量、缓存条目、语义相似问对、批任务、延迟样本均为合成值，不是平台真实账单、真实政策或数据集；不改案例圣经，不新增数据事实。
> **不改 A1–A9**：只读对照 A2 的 `cost_placeholders`/`bench.py` 口径、A3 的 `estimate_tokens`、A5 的错误信封与租户/限流口径；不修改它们。A2 的分位数下标是 `round(pct/100 × (n−1))`，本章按基础册第 51 章用真正最近秩 `ceil(pct/100 × n) − 1`，不称两者同口径。
> **安装工程门依赖（pytest/ruff）需联网一次，装好后运行时离线**；装不上或离线时，`python main.py check` 与 6 个 demo 只用标准库仍可跑，pytest 按“未运行”如实记录。

## 文件

```text
a10/
├── router.py            # 路由规则与最小 Provider 接口：逻辑档位、StubProvider、失败回退一次/降级
├── token_budget.py      # estimate_tokens、prompt_budget = 窗口 - 输出预留、fit_messages 裁剪、over_budget
├── cache.py             # 精确缓存：make_cache_key、TTL、作用域/no_store、淘汰、统计、safe_get fail-open
├── semantic_cache.py    # 语义缓存：字符 n-gram 余弦、三类误命中、validate_hit、不确定按未命中
├── batch.py             # 批处理：可批/不可批、批大小/等待窗、部分失败隔离、有限重试、用量汇总
├── ledger.py            # 成本核算表：单价占位 null、估算/实测、共享/额外、缓存节省、P50/P95
├── main.py              # CLI：check / demo-route / demo-budget / demo-cache / demo-semantic / demo-batch / demo-ledger
├── check_cost_latency.py  # 离线检查（文本/结构 + 小段行为；不是模型评测、不连真实服务）
├── tests/
│   ├── test_a10.py      # pytest：检查脚本正反例
│   └── test_cost_latency.py  # pytest：路由/预算/缓存/语义/批处理/账本与延迟
├── fixtures/
│   ├── route_table.json          # 路由规则表（逻辑档位、回退、default）
│   ├── requests.json             # 构造请求样本；tokens_est 与 usage_* 分字段
│   ├── cache_cases.json          # 精确缓存用例（命中/参数不同/TTL/作用域/no_store）
│   ├── semantic_cache_cases.json # 语义缓存用例（true_hit + 三类误命中 + uncertain）
│   ├── batch_jobs.json           # 可批/交互请求/坏项样本
│   ├── pricing_placeholders.json # 单价占位：全 null，per_1m_tokens
│   ├── usage_log.json            # 构造用量日志（tenant_a/tenant_b 为合成标识）
│   └── latency_samples.json      # 构造延迟样本（用于 P50/P95）
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt / pyproject.toml / .gitignore
```

## 安装与运行（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/track-a/a10
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

工程门与离线检查：

```powershell
python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py check` 逐项打印 `[PASS]`/`[FAIL]`，最后打印 `check 汇总：<通过数>/<总数> 通过` 与说明：`A10 check_cost_latency：离线文本/结构 + 小段行为检查（路由/预算/缓存/语义校验/批处理/账本）；不是真实模型评测，不连接真实网关/云缓存/向量库；读数均为构造示例，详见 RUNS.md。`

### 命令契约（输出结构见各节；实跑记录见 `RUNS.md`）

```powershell
python main.py check            # 离线检查（9 项）
python main.py demo-route       # 路由选择、主路由成功、失败回退一次、双失败 degraded、非法规则表被拒
python main.py demo-budget      # 预算公式、输出预留给 0 被拒、估算 vs usage、裁剪与 over_budget
python main.py demo-cache       # 精确缓存：命中/参数不同/TTL 过期/作用域/no_store
python main.py demo-semantic    # 语义缓存：真重复命中、三类误命中被拒、uncertain、跨租户不命中与 TTL 过期
python main.py demo-batch       # 批处理：交互请求不进批、部分失败隔离、重试上限、用量与延迟
python main.py demo-ledger      # 成本核算表（null 占位不编金额）、示例单价演示（成本 0.004944，节省额 0.000026 单列）、P50/P95 与对比
```

> `check_cost_latency.py` 做文本/结构检查 + 小段行为调用（路由选择/回退、预算裁剪、精确缓存与 fail-open、语义校验、批处理、账本公式与分位数）；**不是真实模型评测，不连接真实网关/缓存/向量库/账单**。

## 与 A1–A9、A11–A16 的关系

- **A2**：延迟口径（P50/P95、本机读数，A2 用 `round(pct/100 × (n−1))` 下标，与本章最近秩不同）、`cost_placeholders` null 占位与成本公式（A2 为 per 1k，本章 per 1M 并写换算）；字符 n-gram 余弦风格。不重讲 RAG 切分/检索/评测，不改 A2。
- **A3**：`estimate_tokens` 口径、执行预算 `max_tokens_estimate`、有限重试；只回链，不重讲 Agent 状态机/检查点。
- **A4**：PII、提示注入、内容安全与护栏；本章只讲缓存隔离（`no_store`/作用域/租户），不重做护栏。
- **A5**：错误信封、429/`Retry-After`、Request ID/日志字段、租户与鉴权；作为回退信号与日志口径引用，不重讲实现。
- **A6–A9**：前端请求—响应/流式体验、错误信封、联调与质量门；本章只在“交互请求不排队等批”与承接 A9 章末问题处回链。
- **A11《数据管道与标注》**：下一章；本章的请求日志、token 用量、缓存命中/拒绝与回退记录是 A11 的输入，本章不展开清洗与标注。
- **A12/A13/A14/A15/A16**：评测体系、Docker/Linux 部署、推理优化、监控与 MLOps、合规与风险；本章只给 L3 地图与官方入口并标未验证。

## 工具与官方入口（写作时主流做法，请查最新官方文档；只作地图，不安装、不绑版本）

- 模型网关/多供应商路由（写作时常见开源入口）：LiteLLM <https://docs.litellm.ai/>
- 键值缓存与 TTL：Redis <https://redis.io/docs/latest/>
- 语义缓存框架：GPTCache <https://gptcache.readthedocs.io/>
- 延迟与成本口径：基础册第 51 章、第 58 章；监控告警与成本看板归 A15

## 离线检查查什么

`check_cost_latency.py` 逐项检查（文本/结构 + 小段行为）：

1. 文件齐全（模块、夹具、测试、清单与文档）；
2. 无真实模型名 / 写死价格 / 网络与外部服务调用（扫描源码与三个夹具）；
3. 路由规则与回退：规则表校验、每条规则有 `fallback_tier` 且为逻辑档位、样本覆盖 `strong`、`tenant-premium`（租户条件）与 `default`；**行为**：主路由失败回退一次且顺序正确、双失败返回 `degraded`、不无限重试；
4. token 预算与裁剪：`output_reserve=0` 被拒、`prompt_budget = 窗口 − 输出预留`、`pinned_tokens` 与夹具期望一致、裁剪保留 system 与当前 user 并标 `truncated`、连 system + 当前 user 都超预算返回 `over_budget`、估算与 `usage` 分字段；
5. 精确缓存：6 个夹具用例期望一致、键字段齐全、缺字段报错、`ttl_seconds=0` 被拒、跨租户 `scope_mismatch`、缓存不可用时 `safe_get` 按 fail-open 返回 `cache_error`；
6. 语义缓存：标签齐全（`true_hit` / 三类误命中 / `uncertain`）、每个夹具期望一致（命中、拒绝原因）、`no_store` 不写入、歧义按 `uncertain` 拒绝、**顺序**：同一 query 含时间词与“或者”时先报 `time_sensitive`；
7. 批处理：交互请求不进批、批大小不超限、首批含失败项时部分失败隔离、失败项重试次数受限、用量汇总、总延迟 = 等待 + 处理、`batch_status` 为 `ok`/`failed`/`empty`、非法配置被拒；
8. 成本核算表与延迟：单价占位全为 null 且口径为 `per_1m_tokens`、null 时不算金额且合计标待填、含缓存节省行与额外成本行、`usage_by_stage` 不含 `cache_hit`、`cache_saved_tokens=52`、填示例单价后成本为 `0.004944` 且节省额为 `0.000026`、只填计费单价时成本仍能算出且节省额为 `None`、P50 ≤ P95、`percentile([1,2,3,4], 50) == 2.0`、`latency_comparison` 含命中/批处理/回退对比、非法口径被拒；
9. 清单与文档口径：README/DATA_CARD 标构造示例与不调用真实模型、RUNS 与 review-record 如实写运行/未运行状态与构造口径。

## 明确不做什么

真实模型调用、供应商 SDK/网关接入、多供应商接入教程；真实云缓存/向量缓存/向量库/批处理 API；写死单价与模型名；真实账单/平台真实用量；护栏与内容安全实现（A4）；评测体系与 LLM-as-judge（A12）；Docker/Linux/部署/CI-CD（A13）；推理引擎/GPU 成本/部署选型（A14）；监控告警/Trace 平台/成本看板（A15）；合规法规（A16）；修改 A1–A9；新增数据事实；平台产品教程与就业承诺。
