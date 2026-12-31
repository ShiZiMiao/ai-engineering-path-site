# C4 部署与推理优化：串场演练、过载演练与练习

> **数据声明**：本目录与公共模块 `code/shiguang/common/inference-deploy/fixtures/` 的基线、配置、成本、容量、降级、选型夹具都是**测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；成本与容量参数另标“示例参数，不是报价、不是实测”。本目录不联网、不调用推理引擎、不使用 GPU、不需要 API key。

本目录是方向 C 第 4 章（C4）《部署与推理优化》的 C 册专属薄封装与练习。六个检查/计算能力的唯一实现在公共模块 `code/shiguang/common/inference-deploy/`；本目录只做三件 C 侧的事：

1. **串场演练**（`serving_drill.py --mode run`）：只读调用公共模块六个子命令（`baseline`、`cost`、`capacity`、`config`、`degrade`、`select`），汇总每个阶段的 `status` 与退出码，不重造检查逻辑；
2. **过载演练**（`serving_drill.py --mode overload`）：把容量/配置/降级/成本夹具复制到 `out/overload/` 副本并改小参数，观察容量判定、配置校验与降级档位如何变化，并演示 `ok_with_skip` 与 `fail` 都退 1；不改公共夹具源。**副本与子命令一一对应，改一个副本只影响对应子命令**：

   | 副本文件 | 给哪个子命令 | 预置改动 | 改动后影响 | 预期 |
   |---|---|---|---|---|
   | `capacity_overload.json` | `capacity` | `tokens_per_second` 800→400、`max_concurrency` 8→1 | 吞吐影响所需实例数；并发上限只影响在途并发判定（聚合并发上限） | `fail`（`failed` 含 `concurrency`），退出码 1 |
   | `config_overload.json` | `config` | `max_output_tokens` 512→256、`max_concurrency` 8→4 | 组合约束与并发项 | 约束仍自洽，`ok`，退出码 0（再改成 `max_output_tokens > max_model_len` 才会 `fail`） |
   | `degrade_overload.json` | `degrade` | `observation` 改为 `queue_ratio=0.6`、`p95_total_s=4.0`、`error_rate=0.02` | 触发档位 | 只触发 `queue_wait`，`ok`，退出码 0（把 `p95_total_s` 调到 ≥5.0 可触发第二档） |
   | `cost_no_sensitivity.json` | `cost` | 删去 `sensitivity` 段 | 敏感性对照 | `ok_with_skip`（`skipped` 含 `sensitivity`），退出码 1 |

   > 手工改完副本后要用单阶段命令重跑，**不要重跑 `--mode overload`**（它会重新生成副本、覆盖你的改动）：`python serving_drill.py --mode run --stages capacity --capacity out/overload/capacity_overload.json`（`config`/`degrade` 类推，`cost` 用 `--cost out/overload/cost_no_sensitivity.json`）。若想继续用 `--mode overload` 且保留手工改动，另跑 `python serving_drill.py --mode overload --keep-overload`（只读已有副本、不重新生成；`--keep-overload` 只在 `--mode overload` 下生效，不要与 `--mode run` 混用）。
3. **练习起点**（`practice.py` + `tests/test_c04.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；不引用基础册第 51 章读数。
- 成本与容量是示例参数，不是报价、不是实测；基线是软件统计汇总，不衡量模型质量。
- 公共夹具只读；需要改参数时复制到 `out/` 副本；`out/` 已在 `.gitignore` 中忽略，不提交仓库、不发布。
- L1/L2 不调用真实模型 API/GPU、不访问外网、不要求 Docker；真实引擎/GPU/量化/云端推理属 L3 地图，未实现、未验证。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c04
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库。

## 2. 命令链与预期输出

在 `code/shiguang/track-c/c04` 目录执行（默认参数指向公共模块 `../../common/inference-deploy/fixtures/` 的测试夹具）：

```powershell
python serving_drill.py --mode run
python serving_drill.py --mode run --stages config --config ../../common/inference-deploy/fixtures/fixture_config_bad.json
python serving_drill.py --mode run --stages config --config out/does_not_exist.json
python serving_drill.py --mode overload
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/inference-deploy/fixtures/...`（从 `c04` 出发：`track-c/c04` → `shiguang` → `common`）。`serving_drill.py` 先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共 `main.py`；不要写成 `../common/...`，它会解析到 `track-c/common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python serving_drill.py --mode run`：退出码 0，`status="ok"`，`summary` 为 6 阶段、`ok=6`、`fail=0`、`skip=0`、`error=0`；`baseline` 阶段 `n=12`，`degrade` 阶段 `triggered_steps` 为四级、`effective_step="async_or_cache"`。
- `--stages config --config .../fixture_config_bad.json`：退出码 1，`status="fail"`，该阶段 `returncode=1`、`failed` 含 `max_output_within_context`、`max_concurrency`、`timeouts`、`endpoints`、`secret_refs`、`plaintext_secret_scan` 等。
- `--stages config --config out/does_not_exist.json`：退出码 2，`status="error"`，该阶段 `returncode=2`，`error` 含文件不存在提示。
- `python serving_drill.py --mode overload`：先把四个副本写入 `out/overload/`（容量场景 `tokens_per_second=400`、`max_concurrency=1`；配置 `max_output_tokens=256`、`max_concurrency=4`；降级观测只超队列阈值；成本参数删去 `sensitivity`），再跑六阶段；预期 `cost` 为 `ok_with_skip`（`skipped` 含 `sensitivity`，**退出码 1**）、`capacity` 为 `fail`（`failed` 含 `concurrency`，**退出码 1**）、`config` 为 `ok`、`degrade` 为 `ok` 且 `triggered_steps=["queue_wait"]`、`baseline` 与 `select` 为 `ok`；总体 `status="fail"`、退出码 1。
- `python serving_drill.py --mode overload --keep-overload`：不重写 `out/overload/`，直接复用已有副本（包含手工改动）；副本缺任何一个时退出码 2 并提示先跑一次 `--mode overload`。
- 退出码约定：0 仅当所有阶段 `status="ok"`；1 任一阶段 `fail` 或 `ok_with_skip`/`skip`（跳过不算通过）；2 参数/输入/公共模块缺失（`error`）。`status` 四值：`ok`、`ok_with_skip`、`skip`、`fail`。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 性能基线、成本、容量 | `common/inference-deploy/{baseline,cost,capacity}.py` | 只读调用 |
| 配置契约、降级阶梯、选型对照 | `common/inference-deploy/{config_check,degrade,select}.py` | 只读调用 |
| 过载副本构造 | — | `serving_drill.py prepare_overload` 写 `out/overload/` |
| 练习起点 | — | `practice.py`（4 个 TODO，默认 skip） |

## 4. 练习 TODO

`practice.py` 四个函数：`triage_symptom`（症状 → 首查段）、`can_degrade`（降级版本质量门与回滚字段）、`cost_per_million_tokens`（与公共 `cost` 同公式）、`fired_steps`（按阶梯顺序返回触发档位）。输入输出约定见 docstring；实现后 `pytest` 断言自动生效。
