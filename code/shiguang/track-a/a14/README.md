# A14 部署与推理优化：编排、过载演练、A12 回归门禁接入与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/inference-deploy/fixtures/`、`code/shiguang/common/evaluation/fixtures/` 的基线、成本、容量、配置、降级、选型与指标报告都是**测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；成本与容量参数另标“示例参数，不是报价、不是实测”。本目录不联网、不调用推理引擎、不使用 GPU、不需要 API key；不改公共夹具源与 `contract.json`。

本目录是方向 A 第 14 章（A14）《部署与推理优化》的 A 册专属薄封装与练习。性能基线、成本、容量、配置契约、降级阶梯、选型对照的唯一实现在公共模块 `code/shiguang/common/inference-deploy/`；模型能力回归门禁的唯一实现在公共模块 `code/shiguang/common/evaluation/`。本目录只做四件 A 侧的事：

1. **六阶段编排**（`serving_check.py --mode run`）：只读调用公共模块六个子命令（`baseline`、`cost`、`capacity`、`config`、`degrade`、`select`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **过载演练**（`serving_check.py --mode overload`）：把容量、配置、降级、成本夹具复制到 `out/overload/` 副本并做预定改动，观察容量判定、配置校验与降级档位变化，演示 `ok_with_skip` 与 `fail` 都退 1；不改公共夹具源。**副本与子命令一一对应，改一个副本只影响对应子命令**：

   | 副本文件 | 给哪个子命令 | 预置改动 | 改动后影响 | 预期 |
   |---|---|---|---|---|
   | `capacity_overload.json` | `capacity` | `tokens_per_second` 800→400、`max_concurrency` 8→1 | 吞吐影响所需实例数；并发上限只影响在途并发判定（聚合并发上限） | `fail`（`failed` 含 `concurrency`），退出码 1 |
   | `config_overload.json` | `config` | `max_output_tokens` 512→256、`max_concurrency` 8→4 | 组合约束与并发项 | 约束仍自洽，`ok`，退出码 0（再改成 `max_output_tokens > max_model_len` 才会 `fail`） |
   | `degrade_overload.json` | `degrade` | `observation` 改为 `queue_ratio=0.6`、`p95_total_s=4.0`、`error_rate=0.02` | 触发档位 | 只触发 `queue_wait`，`ok`，退出码 0（把 `p95_total_s` 调到 ≥5.0 可触发第二档） |
   | `cost_no_sensitivity.json` | `cost` | 删去 `sensitivity` 段 | 敏感性对照 | `ok_with_skip`（`skipped` 含 `sensitivity`），退出码 1 |

   > 手工改完副本后要用单阶段命令重跑，**不要重跑 `--mode overload`**（它会重新生成副本、覆盖你的改动）：`python serving_check.py --mode run --stages capacity --capacity out/overload/capacity_overload.json`（`config`/`degrade` 类推，`cost` 用 `--cost out/overload/cost_no_sensitivity.json`）。若想继续用 `--mode overload` 且保留手工改动，另跑 `python serving_check.py --mode overload --keep-overload`（只读已有副本、不重新生成；`--keep-overload` 只在 `--mode overload` 下生效，不要与 `--mode run` 混用）。
3. **接入 A12 回归门禁**（`serving_check.py --gate`）：调用公共 `evaluation` 的 `gate`，把 gate 的 `status` 与命令/夹具引用写入 `out/degrade_gated.json` 的 `degraded_version.evaluation_evidence`（非空字符串，不写指标数值；`quality_gate` 保持 `required`），再交给公共 `degrade` 检查。`--gate` 必须包含 `degrade` 阶段，否则按参数错误退出 2；仅 gate `status="pass"` 放行，`fail`/`skip`/`error` 在 a14 编排层判为阻断（公共 `gate` 对 `skip` 退 0，a14 按 `status` 字段判定）。**与 A12/A13 的分工**：A14 接 A12 回归门禁；降级/量化版本先过 A12 回归门禁，再走 A13 发布门禁与回滚清单。a14 不调用 A13 的 `deploy_pipeline.py --gate`，本册薄封装之间不互相调用，也不改 A13 发布清单；
4. **练习起点**（`practice.py` + `tests/test_practice.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不新建 `a14/fixtures/`，运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交仓库、不发布）。
- 成本与容量是示例参数，不是报价、不是实测；基线是软件统计汇总，不衡量模型质量。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；不改公共 `fixtures/` 与 `contract.json`。
- L1/L2 不调用真实模型 API/GPU、不访问外网、不要求 Docker；真实引擎/GPU/量化/云端推理属 L3 地图，未实现、未验证。
- 只按名称回链 A2 的 RAG 工程化与检索索引、A5 的 `/healthz` 与 Request ID 日志、A10 的成本与 P50/P95、A12 的评测协议/回归门禁、A13 的发布门禁与回滚清单；不重跑 A2 评测、不改 A1–A13 读数。A5 `/healthz` 是应用层健康检查，不是推理就绪端点；A5/A13 请求日志字段与 `inference-deploy` 配置契约日志字段是两套口径。A2 交付的是 RAG 工程化流水线、检索索引与评测，不是 FastAPI 服务（服务化在 A5）。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-a/a14
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-a/a14` 目录执行（默认参数指向公共模块 `../../common/inference-deploy/fixtures/` 的测试夹具）：

```powershell
python serving_check.py
python serving_check.py --mode overload
python serving_check.py --mode overload --keep-overload
python serving_check.py --mode run --stages capacity --capacity out/overload/capacity_overload.json
python serving_check.py --gate
python serving_check.py --gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

公共包（`code/shiguang/common/inference-deploy`）的六个子命令见公共 `README.md`；相对路径是 `../../common/inference-deploy/fixtures/...`（从 `a14` 出发：`track-a/a14` → `shiguang` → `common`，不要写成 `../common/...`，它会解析到 `track-a/common/...`）。`serving_check.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共脚本。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python serving_check.py`：退出码 0，`status="ok"`，`summary` 为 6 阶段、`ok=6`、`fail=0`、`skip=0`、`error=0`；`baseline` 阶段 `n=12`，`degrade` 阶段四级全触发、`effective_step="async_or_cache"`。
- `python serving_check.py --mode overload`：先把四个副本写入 `out/overload/`，再跑六阶段；预期 `cost` 为 `ok_with_skip`（`skipped` 含 `sensitivity`，退出码 1）、`capacity` 为 `fail`（`failed` 含 `concurrency`，退出码 1）、`config` 为 `ok`、`degrade` 为 `ok` 且 `triggered_steps=["queue_wait"]`、`baseline` 与 `select` 为 `ok`；总体 `status="fail"`、退出码 1。
- `--mode overload --keep-overload`：不重写 `out/overload/`，直接复用已有副本（包含手工改动）；副本缺任何一个时退出码 2 并提示先跑一次 `--mode overload`。
- `python serving_check.py --gate`：先跑公共 `evaluation gate`（默认 `fixture_baseline.json` vs `fixture_candidate.json`），`gate.status="pass"`（`returncode=0`），写出 `out/degrade_gated.json`（`quality_gate="required"`，`evaluation_evidence` 写 `status=pass` 与命令/夹具引用，不写指标数值），该副本交给公共 `degrade` 检查通过，整体退出码 0。
- `--gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json`（等价写法 `--gate-candidate`）：`gate.status="fail"`（`returncode=1`，`f1` 退化超容差），写出副本 `evaluation_evidence` 含 `status=fail`，`degrade` 阶段本身为 `ok`，但整体 `status="fail"`、退出码 1（先红）；去掉 `--candidate` 恢复后回绿。
- `--gate --stages baseline`（未包含 `degrade`）：业务参数错误，stderr 输出 `input_error:`，退出码 2；**此时不输出汇总 JSON**（不要去找 `status` 字段）。argparse 解析错误（如 `python serving_check.py --mode nope`）由 argparse 打印 usage 并退出 2，同样没有汇总 JSON。
- 公共 `evaluation gate` 的 `skip`：公共层 `gate_exit_code` 对 `skip` 返回 0；a14 **按 `status` 字段自行映射**为阻断（整体退出 1），不改公共源。
- 退出码两层口径：
  - 公共 `main.py`：正常/失败输出 JSON `status`（`ok`/`ok_with_skip`/`skip`/`fail`）并返回 0/1；参数、输入、契约错误走 stderr `error:` + 退出 2（**没有** JSON `status="error"`）。
  - `serving_check.py`：正常跑完时输出汇总 JSON——`status` 为 `ok`（全通过且 gate 如启用为 `pass`，退出 0）、`ok_with_skip`/`skip`/`fail`（退出 1）；若某个子阶段 `returncode=2` 或 gate 返回 `status="error"`，汇总 JSON 写 `status="error"` 并退出 2。但**业务参数错误、缺副本或公共模块缺失**在进入汇总前就向 stderr 打印 `input_error:` 并返回 2，**不输出汇总 JSON**（例如 `--gate` 不含 `degrade`、未知阶段、`--keep-overload` 时 `out/overload/` 缺副本）；argparse 解析错误（如 `--mode nope`）由 argparse 打印 usage 并退出 2，同样没有汇总 JSON；这类错误以退出码 2 判定。
- `pytest`：编排六阶段、缺陷配置退出 1、缺失输入退出 2、相对路径按调用者 cwd 解析、`--gate` 先红后绿、`--candidate` 与 `--gate-candidate` 等价、`gate` 的 `skip` 判为阻断、`--gate` 不含 `degrade` 退出 2、过载副本不改公共源、薄封装不调用 A13；`tests/test_practice.py` 的 4 个练习用例未实现时自动 skipped（未实现不是环境问题）。
- 读者复跑在本机看到的结果请记在自己的一份运行记录里（例如把本文件同目录的 `RUNS.md` 复制到 `out/my-runs.md`，填本机实跑结果与未验证的 L3 项），不要修改仓库里的 `RUNS.md` 与 `review-record.md`（它们是作者写作时的记录）。

## 3. 与公共模块及 A13/A12 的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 性能基线、成本、容量 | `common/inference-deploy/{baseline,cost,capacity}.py` | 只读调用，不重复实现 |
| 配置契约、降级阶梯、选型对照 | `common/inference-deploy/{config_check,degrade,selection}.py` | 只读调用，不重复实现 |
| 模型能力回归门禁 | `common/evaluation/gate.py`（`main.py gate`） | `--gate` 调用并把结果写入降级夹具副本的 `evaluation_evidence` |
| 六阶段编排、过载副本、汇总与退出码 | — | `serving_check.py` |
| 发布门禁与回滚清单（A13） | `common/docker-linux/release_check.py` 与 `a13/deploy_pipeline.py` | 不调用、不修改；只写“先过 A12 回归门禁、再走 A13 发布门禁”的分工 |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习

`practice.py` 有 4 个 TODO，输入输出约定写在 docstring 里：

1. `triage_symptom(symptom)`：按症状返回先查的段（`vram_and_concurrency`/`queue_and_prefill`/`tail_requests`/`timeouts_and_retries`/`health_vs_readiness`/`config_loaded`）；未知症状抛 `ValueError`。
2. `cost_per_million_tokens(params)`：按示例参数算每百万 token 成本，与公共 `cost` 同公式；缺键或 `utilization` 不在 `(0, 1]` 抛 `ValueError`；返回保留 6 位小数的浮点数。
3. `required_instances(scenario)`：按容量场景算 `(常态档实例数, P95 档实例数)`，向上取整；缺键、非正数或 `p95_output_tokens < avg_output_tokens` 抛 `ValueError`。
4. `pick_form(scenario)`：按 SLA、负载形状、运维能力、数据敏感度与允许形态返回 `(建议形态, quality_gate)`；无合格形态返回 `(None, ...)`；`quality_gate` 只有 `required` 与 `not_required_by_quantization_choice` 两种取值。

`tests/test_practice.py` 的四个用例在未实现时自动 skip，实现后自动按断言校验，不需要手动“去掉 skip”。

## 5. 边界与未验证项

- 本目录是 A14 的薄封装与练习，不是新数据集；不新增数据登记，不改公共模块定义、公共夹具源、A2 数据/读数与其他章。
- 不重讲基础册第 51/39 章同层；引擎内部机制与量化算法细节见 C12《推理引擎与量化》（跨册，可选，不在本章验收）；不展开 A15 监控/MLOps、A16 合规与风险。
- 不把静态配置校验或示例参数算例说成真实引擎/GPU/实测结果；L3 真实 vLLM/SGLang/GPU/量化/云端推理只给地图并标“未验证”。
- 本机未验证项（以实际为准）：macOS/Linux、CI、浏览器渲染、真实引擎/GPU/量化/云端推理、干净环境重装依赖；工程门（`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`）与 `scripts/build_track_common.py --check` 的运行记录见 `RUNS.md`。`RUNS.md` 与 `review-record.md` 是作者的运行与审查记录，读者复跑后把结果记到自己的副本（如 `out/my-runs.md`）。
- 已知限制：公共 `config` 校验只核对重试退避的线性下界 `max_retries × backoff_s < timeouts.total_s`；若实际用指数退避，需人工按 `backoff_s × (2^max_retries − 1) < timeouts.total_s` 核对（`config_check.py` 未实现指数下界检查）。
- 写作时主流做法：用推理引擎提供在线服务、离线任务走批处理、以 TTFT/TPOT/吞吐/P95 与每百万 token 成本做基线、用量化与限流/降级控制成本与过载、配置外置并用健康/就绪与发布门禁把关；工具 2–3 年一变，请查最新官方文档：vLLM <https://docs.vllm.ai/>；SGLang <https://docs.sglang.ai/>；llama.cpp <https://github.com/ggml-org/llama.cpp/>；Ollama <https://ollama.com/>；Hugging Face Quantization <https://huggingface.co/docs/transformers/main/en/quantization/overview>。
