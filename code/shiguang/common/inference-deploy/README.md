# 公共 inference-deploy 最小实现（公共源）

> **测试夹具声明**：本目录 `fixtures/` 下的 `fixture_*` 与 `contract.json` 全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。`fixture_cost_params.json` 与 `fixture_capacity_scenario.json` 另标**示例参数，不是报价、不是实测；不进案例圣经、不作为业务读数/验收读数**。文件头 `_notice`/`_example_notice`、README 与正文首次出现处均标注；夹具用泛化前缀 `FX`，不使用 `SP`/`O`/`KB`/`E`/`EV`/`PV`/`IP` 等已登记前缀。

本目录是方向册公共章《部署与推理优化》的最小共享代码：推理性能基线汇总、每百万 token 成本估算、容量与余量估算、部署配置契约校验、降级阶梯决策、部署形态与量化选型对照。Python 3.12；核心只用标准库，开发依赖 `pytest`、`ruff`；CPU-only、离线、无 API key；**不联网、不调用推理引擎、不启动真实模型服务、不使用 GPU、不访问任何云服务**；输入只读，不改源夹具。

## 1. 目录

```text
code/shiguang/common/inference-deploy/
├── README.md
├── requirements.txt
├── pyproject.toml
├── main.py            # CLI: baseline / cost / capacity / config / degrade / select
├── common.py          # 错误类型、JSON/CSV 读取、契约校验、报告格式、正则扫描
├── baseline.py        # 基线字段/状态校验，成功率/超时率，TTFT/TPOT/端到端分位
├── cost.py            # 每百万 token 成本与利用率/吞吐敏感性（参数全部来自夹具）
├── capacity.py        # 实例数、余量、并发上限使用情况
├── config_check.py    # 部署配置契约校验（必需、范围、组合约束、密钥引用、健康/就绪、日志/指标）
├── degrade.py         # 降级阶梯决策、恢复与回滚条件、质量门
├── selection.py       # 部署形态与量化选型对照（避免与标准库 select 同名）
├── fixtures/          # 测试夹具（不是数据集）
├── tests/             # pytest 软件测试
├── run_checks.sh      # 可选：本地一键跑工程门与六个子命令（bash）
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 安装与运行（Windows PowerShell 与 bash）

在仓库根执行。PowerShell：

```powershell
cd code/shiguang/common/inference-deploy
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/common/inference-deploy
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`requirements.txt` 只锁 `pytest`、`ruff`；跑 `main.py` 本身不需要第三方包。以下命令都在 `code/shiguang/common/inference-deploy/` 下执行，路径按 cwd 写清。

## 3. 命令链与预期输出

`--contract` 默认指向 `fixtures/contract.json`；**输入/参数/场景夹具必须由命令显式给出**（不提供默认场景，不内置价格、阈值或 seed）：

```powershell
python main.py baseline --input fixtures/fixture_baseline_ok.csv
python main.py baseline --input fixtures/fixture_baseline_tail.csv
python main.py cost --params fixtures/fixture_cost_params.json
python main.py capacity --scenario fixtures/fixture_capacity_scenario.json
python main.py config --config fixtures/fixture_config_ok.json
python main.py config --config fixtures/fixture_config_bad.json
python main.py degrade --thresholds fixtures/fixture_degrade_thresholds.json
python main.py select --scenarios fixtures/fixture_select_scenarios.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

每个子命令都支持 `--contract <path>` 与 `--out <path>`（把结果 JSON 写到该路径，同时打印到标准输出）。

| 命令 | 读什么 | 关键输出字段 | 正常夹具结果 |
|---|---|---|---|
| `baseline --input <csv>` | 基线请求 CSV（`request_id`、`ttft_s`、`tpot_s`、`total_s`、`output_tokens`、`status`） | `n`、`counts`、`success_rate`、`timeout_rate`、`percentile_method`、`percentiles`（`ttft_s`/`tpot_s`/`total_s` 的 `p50`/`p95`）、`means`、`checks`、`status`、`note` | `fixture_baseline_ok.csv`：`status=ok`、退出 0；`fixture_baseline_tail.csv`：P95 被尾部拉高、`timeout_rate=0.125 > 0.1`，`status=fail`、退出 1；`fixture_baseline_bad.csv`：缺列与非法状态，`required_fields`/`allowed_status` 记 `fail`，后续项 `skip` |
| `cost --params <json>` | 成本参数夹具 + `sensitivity` 段 | `unit_label`、`cost_per_unit`、`total_cost_example`、`total_tokens`、`input_terms`（变量、值、来源字段）、`sensitivity`、`example_notice` | `status=ok`、退出 0；缺参数或利用率 ≤ 0 → 退出 2；缺 `sensitivity` → `sensitivity` 为 `skip`、`ok_with_skip`、退出 1 |
| `capacity --scenario <json>` | 容量场景夹具 | `required_instances`、`p95_required_instances`、`headroom`（`base/peak/aggregate/reserved/used_ratio`）、`max_concurrency_usage`、`assumptions`、`example_notice` | `status=ok`、退出 0；余量 ≤ 0 → 退出 2；`p95_output_tokens < avg_output_tokens` → `fail`；缺可选 `avg_latency_s` → `concurrency` 为 `skip`、`ok_with_skip`、退出 1 |
| `config --config <json>` | 部署配置夹具 | `status`、`checks`（`id`/`status`/`detail`/`reason`）、`failed`、`skipped`、`blocking_skips`、`note` | `fixture_config_ok.json`：`status=ok`、退出 0；`fixture_config_bad.json`：组合约束、并发、超时、端点、日志、密钥等多项 `fail`、退出 1；缺可选 `metric_fields` → `skip`、`ok_with_skip`、退出 1 |
| `degrade --thresholds <json>` | 阈值、观测、阶梯细节、恢复观测、回滚、降级版本质量门 | `effective_step`、`triggered_steps`、`steps`（逐级 `triggered`/`not_triggered`/`skip`）、`recovery_checks`、`rollback`、`quality_gate`、`thresholds`、`not_triggered_is_not_verified` | `fixture_degrade_thresholds.json`：四级全触发，`quality_gate=required`、退出 0；缺阈值或阶梯步骤/顺序不符 → 退出 2；缺 `observation` → `skip`、`ok_with_skip`、退出 1；量化版本未标质量门 → `fail` |
| `select --scenarios <json>` | 选型场景夹具（含 `ops_levels`） | `decision_order`、`scenarios`（每个：`recommended_form`、`eligible_forms`、`rejected_forms`、`engine_categories`、`quantization`、`quality_gate`、`quality_gate_ref`、`preconditions`、`risks`）、`quality_gate_required_for` | `status=ok`、退出 0；场景字段不全或允许形态均不满足 → 该场景 `skip` 并写原因；`allowed_forms` 为空 → 退出 2 |

退出码：`0` 仅当 `status="ok"`（全部检查通过）；`1` 任一检查 `fail`，或 `status` 为 `ok_with_skip`/`skip`（**跳过不算通过**）；`2` 参数、输入文件或契约错误（文件不存在、JSON/CSV 非法、契约缺段/缺字段/正则或方法无效、参数缺失或越界、阈值缺失、阶梯与契约顺序不一致等）。`skip` 必须带 `reason`；`ok_with_skip` 与 `skip` 的退出码同样为 1。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。每个结果都带 `note: 测试夹具，不是数据集；不用于业务读数/不进入案例圣经`。实际读数以本机运行为准，README 与正文不预填读数。

## 4. 契约 `contract.json`

契约只做字段、范围、规则与示例参数配置，不提供默认阈值/价格/seed；各段缺失、缺字段或规则无效时直接报错退出 2：

| 段 | 作用 |
|---|---|
| `baseline` | `required_fields`、`allowed_status`、`percentiles`、`percentile_method`（当前仅 `nearest_rank`）、`min_samples`、`max_timeout_rate` |
| `cost` | `required_params`、`unit_label`、`range_rules`（`utilization ∈ (0,1]`、吞吐/小时/单价 > 0、实例数与每实例 GPU 数 ≥ 1）、`sensitivity_fields` |
| `capacity` | `required_scenario_fields`、`optional_scenario_fields`、`usage_rules`（余量 `> 0` 必须由场景显式给出，不得默认）、`rounding`（`ceil`） |
| `config` | `required_fields`、`required_endpoint_fields`、各字段名映射（上下文/最大输出/并发/排队上限/监听端口/超时/重试/退避/就绪等待/加载时间）、`listen_port_range`、`secret_ref_fields`、`ref_name_pattern`、`plaintext_secret_patterns`、`required_log_fields`、`placeholder_values` |
| `degrade` | `required_thresholds`、`ladder`（有序 `step`/`trigger`）、`trigger_definitions`（阈值比较定义）、`required_step_fields`、`required_observation_fields`、`recovery_rule`（`all` 条件列表）、`rollback_fields`、`quality_gate_field`、`quality_gate_required_values` |
| `select` | `required_scenario_fields`、`decision_order`、`forms`（各形态适用负载/SLA/运维能力/数据敏感度/引擎类别类别名/前提/风险）、`form_fallback_order`、`form_compliance_rule`、`selection_rules`、`quantization_options`（每参数字节数示例）、`baseline_quantization`、`quality_gate_required_for`、`quality_gate_ref`、`quality_gate_evidence_field` |

## 5. 夹具与缺陷注入

| 夹具 | 用途 |
|---|---|
| `fixture_baseline_ok.csv` | 正常基线：12 条成功样本，分位与成功率可复算 |
| `fixture_baseline_tail.csv` | 尾部退化：16 条样本，3 条首 token 慢、2 条超时；P50 仍接近常态而 P95 被拉高 |
| `fixture_baseline_bad.csv` | 缺 `tpot_s` 列且含非法 `status`；`required_fields`/`allowed_status` 失败，后续项 `skip` |
| `fixture_config_ok.json` | 最小可用部署配置：上下文/输出/并发/超时/重试/退避/就绪等待/健康就绪端点/日志指标字段/密钥引用 |
| `fixture_config_bad.json` | 缺陷配置：最大输出 > 上下文、并发 0、首 token 超时 0、重试预算超整体超时、就绪等待 < 加载时间、缺就绪端点、日志字段不全、明文密钥值 |
| `fixture_cost_params.json` | 成本示例参数（标“示例参数，不是报价、不是实测”）与 `sensitivity` 段 |
| `fixture_capacity_scenario.json` | 容量示例场景（标“示例参数，不是报价、不是实测”） |
| `fixture_degrade_thresholds.json` | 阈值、观测、四级阶梯细节、恢复观测、回滚字段、降级版本质量门 |
| `fixture_select_scenarios.json` | 三个场景：在线低延迟、离线批量、数据受限下评估托管 API；含 `ops_levels` |

改夹具副本即可观察门禁从通过变失败：如把配置 `max_output_tokens` 调到大于 `max_model_len`、把降级版本的 `quality_gate` 改成非 `required`、删掉阈值里的 `p95_slo_s`（退出 2）、把基线 CSV 的 `status` 改成非法值。**不要改 `fixtures/` 源文件**；册内演练请复制到自己的 `out/` 目录再改。

## 6. 数据边界、owner 与未验证项

- 本目录是公共源：册内示例（`code/shiguang/track-c/c04/` 及其他册后续目录）只读调用本包或读取本包夹具到自己的 `out/` 副本，**不改本包定义与夹具源**；需要改共享契约或新增子命令时走“公共源修改请求”。
- 不读 `docs/case-shiguang.md` 业务表；不新增数据事实、ID、schema、seed 或 gold；成本/容量数字全部来自夹具并标示例；不引用基础册任何读数。
- `baseline` 只做软件统计汇总，不衡量模型质量；`cost`/`capacity`/`select` 是示例粗算与规则对照，不是报价、不是实测、不是容量规划结论；`config` 是静态配置校验，不表示模型已加载或服务已启动；`degrade` 未触发降级不等于方案已验证。
- 未验证项：`pytest`/`ruff`/`compileall` 与六个子命令的本机实跑结果见 `RUNS.md`；macOS/Linux 实机未验证；真实 vLLM/SGLang、GPU、量化与云端推理属 L3 地图范围，未实现、未验证。

写作时主流做法是用推理引擎提供服务并按 TTFT/TPOT/P95/吞吐打基线、按 GPU 机时与利用率折算单位 token 成本、把部署配置写成可校验契约、用限流/超时/重试上限/降级阶梯与回滚条件应对过载；工具与产品 2–3 年一变，请查最新官方文档。
