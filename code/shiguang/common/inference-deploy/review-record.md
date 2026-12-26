# review record（公共源 inference-deploy）

- 日期：2026-12-24
- 范围：`code/shiguang/common/inference-deploy/`（`main.py`、`common.py`、`baseline.py`、`cost.py`、`capacity.py`、`config_check.py`、`degrade.py`、`selection.py`、`fixtures/`、`tests/`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`run_checks.sh`）与 `book/common/inference-deploy/body.qmd`
- 依赖：Python 3.12 标准库；开发依赖 `pytest`、`ruff`（见 `requirements.txt`）
- 数据边界：`fixtures/` 全部是测试夹具，不是数据集；不新增数据事实、ID、schema、seed 或 gold；不写 `summary.json`；不进入 `docs/case-shiguang.md`；成本/容量夹具为示例参数，不是报价、不是实测；ID 用泛化前缀 `FX`
- AI 生成说明：代码、夹具与正文由 AI 代理起草；**本会话无法执行 `pytest`/`ruff`/`compileall`/`main.py` 子命令**（环境权限拦截），所有运行时结论均为按代码推演，未验证项如实列在下方

## 设计要点（对照同批公共源先例）

- `common.py`：`CheckError`（退出码 2）、`load_json`/`load_csv_rows`/`load_contract`、`report()` 四值状态（`ok`/`ok_with_skip`/`skip`/`fail`）与 `blocking_skips`、`exit_code_for()` 仅 `status="ok"` 返回 0、`scan_patterns`/`find_placeholders`/`get_path`。与 `docker-linux/common.py` 语义一致（`skip` 不算通过）。
- `baseline.py`：校验列与状态；`timeout_rate` 超过契约 `max_timeout_rate` → `fail`；`n < min_samples` → `min_samples`/`percentiles`/`tpot_formula` 显式 `skip`；`tpot_s` 按 `(total_s - ttft_s)/(output_tokens - 1)` 校验，不一致 → `fail`，`output_tokens <= 1` 的边界行跳过公式校验；分位仅支持 `nearest_rank`。
- `cost.py`：参数缺失或越界（含利用率 0）→ `CheckError` 退出 2；计算 `cost_per_unit`、`total_cost_example`、`total_tokens`、`input_terms`；`sensitivity` 缺失 → `skip`；敏感性变体越界 → `sensitivity_variant` `skip`。
- `capacity.py`：余量必须 > 0 由场景显式给出（不设默认）；`p95_output_tokens < avg_output_tokens` → `fail`；缺可选 `avg_latency_s` → `concurrency` `skip`；在途并发超过聚合并发上限 → `concurrency` `fail`。
- `config_check.py`：必填字段（含 `endpoints.*` 点号路径）、占位值、范围（上下文/输出/并发/排队上限/监听端口/超时/重试/退避/就绪等待/加载时间）、组合约束（最大输出 ≤ 上下文、重试退避预算 < 整体超时、就绪等待 ≥ 加载时间）、密钥只写引用名与环境变量名正则、明文密钥扫描、健康/就绪端点区分、日志字段；`metric_fields` 缺省显式 `skip`。
- `degrade.py`：阈值、阶梯顺序、触发条件定义、恢复规则、回滚字段、质量门全部来自契约 + 夹具，契约不内置阈值；缺阈值/缺阶梯步骤/顺序不符/引用了未定义阈值 → `CheckError` 退出 2；缺 `observation` 或观测不全 → `skip`；`not_triggered_is_not_verified: true`；量化/切小模型版本未标 `quality_gate: required` 或无 `evaluation_evidence` → `fail`。
- `select.py`：按 `decision_order`（契约顺序）与 `selection_rules`/`form_fallback_order` 选形态；按运维能力（`ops_levels` 序）、数据敏感度与 `form_compliance_rule` 过滤；显存预算按 `model_params_b × weight_bytes_per_param` 粗算并给量化选项；量化选项命中 `quality_gate_required_for` → `quality_gate: required` 并附 `quality_gate_ref`；托管 API 不选量化（`not_applicable`）；场景字段不全或允许形态均不满足 → 该场景 `skip` 写原因；`allowed_forms` 为空 → 退出 2。
- `main.py`：6 个子命令（`baseline`/`cost`/`capacity`/`config`/`degrade`/`select`），`--contract` 默认 `fixtures/contract.json`，输入/参数/场景路径必须显式给出，支持 `--out`。

## 正文静态门（已核对，grep/awk 口径）

| 项 | 状态 | 说明 |
|---|---|---|
| 无 YAML、无 H1 | 通过 | 文件以 `## ` 开头 |
| 无“真实一天” | 通过 | grep 无命中 |
| 无方向名（方向 A/B/C） | 通过 | grep 无命中 |
| 无裸章号（仅“基础册第 51 章”） | 通过 | grep 正则 `(^|[^基础册])第 N 章` 无命中 |
| 无手写图表号 | 通过 | grep `[图表] N.M` 无命中 |
| 无方向内 ID（C4/C12/A14/B12 等）与内部案例编号 | 通过 | grep 无命中 |
| 首个 H2 | 通过 | `## 部署与推理优化：从推理请求链路到性能基线` |
| H2 数量与顺序 | 通过 | 9 个 H2：请求链路→成本与容量→部署形态与选型→配置契约与就绪→容量/限流/超时/降级→共享代码与测试→常见失败→下一章接口→L3 地图 |
| 图表自动编号 | 通过 | 1 个 `#fig-inf-1-chain`（Mermaid `flowchart LR` 横向）+ 10 个 `#tbl-inf-*`；引用全部 `@fig-`/`@tbl-` |
| 每节 `> **本节目标（L…）**` | 通过 | 9 节均有 |
| 禁用词（显然/易得/众所周知/就业承诺） | 通过 | grep 无命中 |
| 去代码块 CJK | 6,190（在 5,800–6,300 内） | `grep -oP '[\x{4e00}-\x{9fff}]'` 口径，排除 ``` 围栏块；按 `scripts/count_cjk.py` 口径复核待调度方实跑 |

## 工程门

| 项 | 状态 | 说明 |
|---|---|---|
| `python -m pytest -q` | 未运行（环境权限拦截） | 测试文件与用例已写，按代码推演预期通过；**不预填“通过”** |
| `python -m ruff check .` | 未运行（环境权限拦截） | 已手工清理超 120 字符长行（4 处）并按先例排序 import；E501 已在 pyproject 忽略 |
| `python -m ruff format --check .` | 未运行（环境权限拦截） | 未执行格式化；如报差异请实跑 `ruff format .` 后复跑 |
| `python -m compileall -q .` | 未运行（环境权限拦截） | 未验证 |
| `main.py` 六个子命令 | 未运行（环境权限拦截） | 预期输出字段与退出码见 `RUNS.md` |
| 夹具 JSON 合法性 | 未运行 | 已逐文件人工核对结构；调度方可用 `python -m json.tool fixtures/<file>.json` 复核 |

## 未验证项

- `pytest`、`ruff check`、`ruff format --check`、`compileall` 与 `main.py` 六个子命令：**本会话被环境权限拦截，未运行**；请调度方实跑并回填 `RUNS.md`。
- `book/common/modules.json` 未登记 `inference-deploy`（按本任务范围约束“不改 modules.json”）；`wrapper-c.qmd` 与 `book/track-c/04-inference-optimization.qmd` 未写（由 C4 任务负责）；组装门（`build_track_common.py`）本批不适用。
- `quarto render` 与 Mermaid 视觉验证：未运行（body 与 wrapper 齐备后由 C4 任务做）。
- macOS/Linux 实机、远端 CI：未验证。
- 真实 vLLM/SGLang、GPU、量化、云端推理与真实压测：L3 地图范围，未实现、未验证。
