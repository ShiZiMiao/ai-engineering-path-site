# B12 部署与推理优化：评审编排、过载演练、B2 回归门禁接入与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/inference-deploy/fixtures/`、`code/shiguang/common/evaluation/fixtures/` 的基线、成本、容量、配置、降级、选型与指标报告都是**测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；成本与容量参数另标“示例参数，不是报价、不是实测”。不联网、不调用推理引擎、不使用 GPU、不需要 API key。

本目录是方向 B 第 12 章（B12）《部署与推理优化》的 B 册专属薄封装与练习。性能基线、成本、容量、配置契约、降级阶梯、选型对照的唯一实现在公共模块 `code/shiguang/common/inference-deploy/`；模型能力回归评测门禁的唯一实现在公共模块 `code/shiguang/common/evaluation/`。本目录只做四件 B 侧的事：

1. **推理部署评审编排**（`serving_review.py`）：只读调用公共模块六个子命令（`baseline`、`cost`、`capacity`、`config`、`degrade`、`select`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **过载演练**（`serving_review.py --mode overload`）：把容量、配置、降级、成本夹具复制到 `out/overload/` 副本并做预定改动，观察容量判定、配置校验与降级档位变化，演示 `ok_with_skip` 与 `fail` 都退 1；不改公共夹具源。**副本与子命令一一对应，改一个副本只影响对应子命令**：

   | 副本文件 | 给哪个子命令 | 预置改动 | 改动后影响 | 预期 |
   |---|---|---|---|---|
   | `capacity_overload.json` | `capacity` | `tokens_per_second` 800→400、`max_concurrency` 8→1 | 吞吐影响所需实例数；并发上限只影响在途并发判定（聚合并发上限） | `fail`（`failed` 含 `concurrency`），退出码 1 |
   | `config_overload.json` | `config` | `max_output_tokens` 512→256、`max_concurrency` 8→4 | 组合约束与并发项 | 约束仍自洽，`ok`，退出码 0（再改成 `max_output_tokens > max_model_len` 才会 `fail`） |
   | `degrade_overload.json` | `degrade` | `observation` 改为 `queue_ratio=0.6`、`p95_total_s=4.0`、`error_rate=0.02` | 触发档位 | 只触发 `queue_wait`，`ok`，退出码 0（把 `p95_total_s` 调到 ≥5.0 可触发第二档） |
   | `cost_no_sensitivity.json` | `cost` | 删去 `sensitivity` 段 | 敏感性对照 | `ok_with_skip`（`skipped` 含 `sensitivity`），退出码 1 |

   > 手工改完副本后要用单阶段命令重跑，**不要重跑 `--mode overload`**（它会重新生成副本、覆盖你的改动）：`python serving_review.py --mode run --stages capacity --capacity out/overload/capacity_overload.json`（`config`/`degrade` 类推，`cost` 用 `--cost out/overload/cost_no_sensitivity.json`）。若想继续用 `--mode overload` 且保留手工改动，另跑 `python serving_review.py --mode overload --keep-overload`（只读已有副本、不重新生成；`--keep-overload` 只在 `--mode overload` 下生效，不要与 `--mode run` 混用）。
3. **接入 B2 回归门禁**（`serving_review.py --gate`）：调用公共 `evaluation` 的 `gate`，把 gate 的 `status` 与命令/夹具引用写入 `out/degrade_gated.json` 的 `degraded_version.evaluation_evidence`（非空字符串，不写指标数值；`quality_gate` 保持 `required`），再交给公共 `degrade` 检查。正常候选回绿、退化候选先红；`--gate` 必须包含 `degrade` 阶段，否则按参数错误退出 2；仅 gate `status="pass"` 放行，`fail`/`skip`/`error` 在 b12 编排层判为阻断。**与 B11 发布门分工**：B12 接降级/量化版本质量门，不进发布清单；
4. **练习起点**（`practice.py` + `tests/test_practice.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不新建 `b12/fixtures/`，运行副本写 `out/`（已在 `.gitignore` 中忽略，不提交仓库、不发布）。
- 成本与容量是示例参数，不是报价、不是实测；基线是软件统计汇总，不衡量模型质量。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；不改公共 `fixtures/` 与 `contract.json`。
- L1/L2 不调用真实模型 API/GPU、不访问外网、不要求 Docker；真实引擎/GPU/量化/云端推理属 L3 地图，未实现、未验证。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-b/b12
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库；首次装 `pytest`/`ruff` 要联网一次，装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-b/b12` 目录执行（默认参数指向公共模块 `../../common/inference-deploy/fixtures/` 的测试夹具）：

```powershell
python serving_review.py
python serving_review.py --mode overload
python serving_review.py --mode overload --keep-overload
python serving_review.py --mode run --stages capacity --capacity out/overload/capacity_overload.json
python serving_review.py --gate
python serving_review.py --gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

公共包（`code/shiguang/common/inference-deploy`）的六个子命令见公共 `README.md`；相对路径是 `../../common/inference-deploy/fixtures/...`（从 `b12` 出发：`track-b/b12` → `shiguang` → `common`）。`serving_review.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共脚本。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python serving_review.py`：退出码 0，`status="ok"`，`summary` 为 6 阶段、`ok=6`、`fail=0`、`skip=0`、`error=0`；`baseline` 阶段 `n=12`，`degrade` 阶段四级全触发、`effective_step="async_or_cache"`。
- `python serving_review.py --mode overload`：先把四个副本写入 `out/overload/`，再跑六阶段；预期 `cost` 为 `ok_with_skip`（`skipped` 含 `sensitivity`，退出码 1）、`capacity` 为 `fail`（`failed` 含 `concurrency`，退出码 1）、`config` 为 `ok`、`degrade` 为 `ok` 且 `triggered_steps=["queue_wait"]`、`baseline` 与 `select` 为 `ok`；总体 `status="fail"`、退出码 1。
- `--mode overload --keep-overload`：不重写 `out/overload/`，直接复用已有副本（包含手工改动）；副本缺任何一个时退出码 2 并提示先跑一次 `--mode overload`。
- `python serving_review.py --gate`：先跑公共 `evaluation gate`（默认 `fixture_baseline.json` vs `fixture_candidate.json`），`gate.status="pass"`（`returncode=0`），写出 `out/degrade_gated.json`（`quality_gate="required"`，`evaluation_evidence` 写 `status=pass` 与命令/夹具引用，不写指标数值），该副本交给公共 `degrade` 检查通过，整体退出码 0。
- `--gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json`（等价写法 `--gate-candidate`）：`gate.status="fail"`（`returncode=1`，`f1` 退化超容差），写出副本 `evaluation_evidence` 含 `status=fail`，`degrade` 阶段本身为 `ok`，但整体 `status="fail"`、退出码 1（先红）；去掉 `--candidate` 恢复后回绿。
- `--gate --stages baseline`（未包含 `degrade`）：按参数错误处理，stderr 输出 `input_error:`，退出码 2。
- 公共 `evaluation gate` 的 `skip`：公共层 `gate_exit_code` 对 `skip` 返回 0；b12 **按 `status` 字段自行映射**为阻断（整体退出 1），不改公共源。
- 退出码两层口径：
  - 公共 `main.py`：正常/失败输出 JSON `status`（`ok`/`ok_with_skip`/`skip`/`fail`）并返回 0/1；参数、输入、契约错误走 stderr `error:` + 退出 2（**没有** JSON `status="error"`）。
  - `serving_review.py` 汇总 JSON：`status` 为 `ok`（全通过且 gate 如启用为 `pass`，退出 0）、`ok_with_skip`/`skip`/`fail`（退出 1）、`error`（参数/输入/公共模块缺失或 gate 为 `error`，退出 2）。
- `pytest`：编排六阶段、缺陷配置退出 1、缺失输入退出 2、相对路径按调用者 cwd 解析、`--gate` 先红后绿、`--candidate` 与 `--gate-candidate` 等价、`gate` 的 `skip` 判为阻断、`--gate` 不含 `degrade` 退出 2、过载副本不改公共源、练习 4 个 TODO；`practice` 未实现时 8 个练习断言用例自动 skipped（`test_b12.py` 4 条 + `test_practice.py` 4 条，未实现不是环境问题）。
- 读者复跑在本机看到的结果应回填到自己的运行记录副本；仓库里的 `RUNS.md` 与 `review-record.md` 是作者写作时的记录，不是让读者修改的审查文件。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 性能基线、成本、容量 | `common/inference-deploy/{baseline,cost,capacity}.py` | 不重复实现，只编排调用 |
| 配置契约、降级阶梯、选型对照 | `common/inference-deploy/{config_check,degrade,selection}.py` | 不重复实现 |
| 模型能力回归门禁 | `common/evaluation/gate.py`（`main.py gate`） | `--gate` 调用并把结果写入降级夹具副本的 `evaluation_evidence` |
| 六阶段编排、过载副本、汇总与退出码 | — | `serving_review.py` |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习

`practice.py` 有 4 个 TODO，输入输出约定写在 docstring 里：

1. `triage_symptom(symptom)`：按症状返回先查的段（`vram_and_concurrency`/`queue_and_prefill`/`tail_requests`/`timeouts_and_retries`/`health_vs_readiness`/`config_loaded`）；未知症状抛 `ValueError`。
2. `cost_per_million_tokens(params)`：按示例参数算每百万 token 成本，与公共 `cost` 同公式；缺键或 `utilization` 不在 `(0, 1]` 抛 `ValueError`；返回保留 6 位小数的浮点数。
3. `required_instances(scenario)`：按容量场景算 `(常态档实例数, P95 档实例数)`，向上取整；缺键、非正数或 `p95_output_tokens < avg_output_tokens` 抛 `ValueError`。
4. `can_degrade(record)`：检查降级版本 `quality_gate="required"`、`evaluation_evidence` 非空，以及回滚字段 `previous_version`/`trigger`/`checklist` 齐全。

`tests/test_practice.py` 的四个用例在未实现时自动 skip，实现后自动按断言校验，不需要手动“去掉 skip”。

## 5. 边界与未验证项

- 本目录是 B12 的薄封装与练习，不是新数据集；不新增数据登记，不改公共模块定义、公共夹具源与其他章。
- 不重讲基础册第 51/39 章同层；引擎内部机制与量化算法细节见 C12《推理引擎与量化》（跨册，可选，不在本章验收）；不展开 B13 监控/MLOps、B14 合规与风险。
- 术语统一：模型能力回归评测门禁（不是软件回归测试）；共享正文《共享最小代码与测试》中的 `c04` 薄封装是公共源的同源示例，本章练习与代码以 `code/shiguang/track-b/b12/` 为准，命令按 `b12/README.md` 执行。
- 术语缺项（已在本轮同步登记到 `GLOSSARY.md`）：SLA、质量门、配置契约、Liveness/Readiness、排队、重试放大、熔断、`headroom_ratio`/`used_ratio`/`usage_ratio`、部署形态（在线实时服务/离线批处理/托管 API）、每秒请求数（RPS）、`prefill`/`decode`、`token`；`GLOSSARY.md` 的 `canary / 哨兵样本`（第 46 章，评测集哨兵样本）与本章灰度发布中的 Canary 不是同一含义，已在 B12 条目注明边界。
- 不把静态配置校验或示例参数算例说成真实引擎/GPU/实测结果；L3 真实 vLLM/SGLang/GPU/量化/云端推理只给地图并标“未验证”。
- 本机未验证项（以实际为准）：macOS/Linux、CI、浏览器渲染、真实引擎/GPU/量化/云端推理、干净环境重装依赖；本轮工程门（`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`）与 `scripts/build_track_common.py --check` 结果见 `RUNS.md`。`RUNS.md` 与 `review-record.md` 是作者写作时的记录（写作环境未执行命令，全部标“未跑/未验证”），读者复跑后应在自己的副本里补运行记录，不需要改作者记录。
- 写作时主流做法：用推理引擎提供在线服务、离线任务走批处理、以 TTFT/TPOT/吞吐/P95 与每百万 token 成本做基线、用量化与限流/降级控制成本与过载、配置外置并用健康/就绪与发布门把关；工具 2–3 年一变，请查最新官方文档：vLLM <https://docs.vllm.ai/>；SGLang <https://docs.sglang.ai/>；llama.cpp <https://github.com/ggml-org/llama.cpp>；Ollama <https://ollama.com/>；Hugging Face Quantization <https://huggingface.co/docs/transformers/main/en/quantization/overview>。
