# A10 数据与边界说明（DATA_CARD）

## 1. 数据来源（全部为构造示例，不新增）

- **本章不新增任何案例事实**，不改 `docs/case-shiguang.md`；不新增商品、订单、用户、政策字段。
- `fixtures/route_table.json`：构造路由规则表（逻辑档位 `small`/`standard`/`strong`、`fallback_tier`、`default`）；不含真实模型名与价格。
- `fixtures/requests.json`：构造请求样本；`tokens_est` 是本地估算（CJK 字符 + ASCII 词），`usage_input_tokens`/`usage_output_tokens` 是构造的账单口径值；多轮对话样本用于裁剪演示。
- `fixtures/cache_cases.json`：精确缓存用例；`at_ms` 是毫秒构造时间戳，不是真实时钟；答案文本为构造值。
- `fixtures/semantic_cache_cases.json`：语义相似问对、标签与期望；答案均为合成构造文本，不是平台政策或真实数据。
- `fixtures/batch_jobs.json`：可批任务、交互请求与坏项样本；`fail: true` 用于演示部分失败隔离。
- `fixtures/pricing_placeholders.json`：单价占位全部为 `null`，仅口径 `per_1m_tokens`；不含任何真实价格。
- `fixtures/usage_log.json`：构造用量日志；`tenant_a`/`tenant_b` 为合成租户标识；每条用 `input_tokens`/`output_tokens` 记计费用量（构造值，不是真实账单）；缓存命中行用 `avoided_input_tokens`/`avoided_output_tokens` 记被挡掉的用量（节省行，单列、不计入成本）；`latency_ms` 是单条请求的构造值，不进入账本与 P50/P95。
- `fixtures/latency_samples.json`：构造延迟样本（`cache_hit_total_ms`、`cache_miss_total_ms`、`fallback_total_ms`、`semantic_check_ms`、`route_ms`、`batch_total_ms`），用于 P50/P95 与对比演示；不是平台监控数据，不可跨机器比较。
- 所有夹具**不是数据集**，不计数、不当 gold、不进入案例圣经。

## 2. 构造示例、口令与口径

- 正文与夹具里出现的问题、答案、请求日志、缓存条目、延迟样本、任务失败原因均为**构造示例**；`StubProvider` 与批处理桩只返回确定性构造文本，不调用任何真实模型。
- 不含真实 PII、账号、密钥、token 或价格；`scope` 里的 `tenant:tenant_a` 等只是合成作用域标识。
- **口径区分**：
  - 估算 token（`tokens_est`）只用于预算；`usage_tokens` 才是账单口径（本章为构造值，落在夹具的 `input_tokens`/`output_tokens`）。
  - 软件测试（pytest）≠ 模型评测；本章读数不是模型能力评测，也不是真实账单。
  - 单价占位为 null 时不编造金额；填示例单价后的金额只是公式演示，不是报价。`cache_hit_per_1m_tokens` 是节省单价，`cache_hit` 行是节省行（单列、不计入成本合计）；成本合计只统计 `input_tokens`/`output_tokens`。
  - P50/P95 为真正最近秩分位数（`ceil(pct/100 × n) − 1` 下标，与基础册第 51 章同定义；A2 下标不同，不改 A2），不写成生产容量。

## 3. 离线检查与工具链边界

| 项 | 口径 |
|---|---|
| `check_cost_latency.py` / `main.py check` | Python 标准库离线检查：文本/结构 + 小段行为调用（路由选择/回退/降级、预算裁剪、精确缓存与 fail-open、语义校验、批处理部分失败、账本公式与分位数）；**不是真实模型评测，不连接真实模型/网关/云缓存/向量库/账单** |
| `tests/test_a10.py` / `tests/test_cost_latency.py` | 离线可运行（pytest）；只用构造夹具 |
| 真实模型/网关/云缓存/向量库/批处理 API | 只给 L3 地图与官方入口并标未验证；不安装、不接入 |
| 成本监控/告警/看板 | 归 A15；本章只做本地成本表与延迟统计 |
| 模型评测/LLM-as-judge | 归 A12；本章只做软件测试 |

## 4. 测试与口径

- `test_a10.py` 用 `tmp_path` 复制项目做正反例（删回退、写真实模型名、网络导入、输出预留为 0、裁剪丢 system、缓存键缺 tier、关闭 TTL、写入 `no_store`、跳过实体/否定校验、不确定变命中、部分失败拖垮整批、交互请求进批、单价占位写数字、缺数据卡口径等应失败）。
- `test_cost_latency.py` 覆盖路由选择/回退/超时/降级（含 `tenant-premium`）、预算与裁剪/超预算、精确缓存命中/过期/租户隔离/no_store/淘汰/fail-open、语义缓存真命中/三类误命中/不确定/校验顺序/TTL/跨租户、批处理分组/部分失败/全失败/重试上限/缓存命中/空批、账本 null 占位与示例单价、只填计费单价、成本与节省分离、共享/额外、真正最近秩分位数、延迟对比与参数校验。
- 所有读数是本机合成读数/教学样例读数，不是生产结论，不是模型评测。
- 未运行项（真实网关、云缓存、向量库、批处理 API、监控平台）记录在 `RUNS.md` 与 `CHECKLIST.md`，不写成已接入或已实测。
