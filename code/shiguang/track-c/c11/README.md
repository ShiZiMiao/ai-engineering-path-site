# C11 分布式训练进阶：通信量/优化纸面模型、toy checkpoint 容错、toy 调度与训练效率拆解

> **数据声明**：本目录 `fixtures/` 中的通信配置、优化配置、checkpoint 配置、故障计划、调度作业与效率配置全部是**测试夹具，不是数据集；不用于业务读数**。`comm`/`commopt`/`efficiency` 输出 `estimated: true` 的纸面估算（不是任何模型、网络或 GPU 的实测）；`checkpoint` 与 `schedule` 输出 toy 模拟器（`model_kind` 与 `not_real_cluster: true`）；全部只做机制演示，不是 NCCL、真实存储、真实调度系统或集群实测。本目录不联网、不调用 GPU、不调用 NCCL、不调用真实调度器、不需要 API key；不提供可提交到集群的真实多卡训练脚本或配置。

本目录是方向 C 第 11 章（C11）《分布式训练进阶》的参考实现：纯 Python 3.12 标准库，CPU-only、离线，开发依赖 `pytest`、`ruff`。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c11
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。运行命令（`comm`/`commopt`/`checkpoint`/`schedule`/`efficiency`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试、`ruff`、只跑运行命令并标“未运行”。

## 2. 命令链与预期输出

在本目录（`code/shiguang/track-c/c11`）执行。**所有参数必须显式传入，没有默认值**：`comm` 配置要 `world_size`、`parallel`（`dp`/`tp`/`pp`/`zero_stage`）、`model`（层数/隐藏维/头数/序列长/微批/参数量与字节系数）、`micro_batches`、`tp_allreduce_per_layer`、`network`（带宽/延迟/协议系数）、`compute.compute_time_ms`；`commopt` 还要 `optimizations`（`overlap_fraction`/`grad_accum`/`compression_ratio`/`bucket_bytes`）；`checkpoint` 要 `total_steps`/`step_time_s`/`checkpoint_interval_steps`/`checkpoint_save_time_s`/`async_checkpoint`/`resume_time_s`/`retain_count`/`seed`/`state_items` 与故障计划文件；`schedule` 要 `nodes`/`gpus_per_node`/`nodes_per_rack`/`time_unit`/`checkpoint_overhead_time`/`jobs`；`efficiency` 要 `components_ms` 六项、`tokens_per_step`、`gpus`、`scaling_mode`、`baseline_single_time_ms`、`model_params`、`flops_per_token_factor`、`peak_flops`（`t_iter_ms` 可选，给则校验与六项之和一致）；缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py comm --config fixtures/comm_ok.json
python main.py comm --config fixtures/comm_bad.json
python main.py commopt --config fixtures/commopt_ok.json
python main.py commopt --config fixtures/commopt_bad.json
python main.py checkpoint --config fixtures/checkpoint_ok.json --faults fixtures/faults_ok.json
python main.py checkpoint --config fixtures/checkpoint_ok.json --faults fixtures/faults_ok.json --scan-intervals 10,20,40,80
python main.py checkpoint --config fixtures/checkpoint_bad.json --faults fixtures/faults_ok.json
python main.py schedule --config fixtures/schedule_ok.json
python main.py schedule --config fixtures/schedule_bad.json
python main.py efficiency --config fixtures/efficiency_ok.json
python main.py efficiency --config fixtures/efficiency_bad.json
python main.py check
python -m pytest -q
```

预期行为（数值以本机实际输出为准，正文不预填）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `comm --config fixtures/comm_ok.json` | `comm_ok.json`（dp=4/tp=2/pp=1/zero=2，8 卡） | `ok` | 0 | `estimated=true`、`bytes_by_category` 按 dp/zero/tp/pp 分解、`comm_time_ms`/`comm_ratio`/`exposed_comm_ms`、`assumptions`/`unverified` |
| `comm --config fixtures/comm_bad.json` | `comm_bad.json`（dp=1/tp=2/pp=1 但 world_size=4，且 zero_stage=3） | `fail` | 1 | `failed` 含 `world_size_mismatch` 与 `zero_without_dp` |
| `commopt --config fixtures/commopt_ok.json` | `commopt_ok.json`（overlap 0.6、grad_accum 4、compression 0.5） | `ok` | 0 | `baseline`/`optimized` 同窗口 4 个 micro-batch；`optimized.exposed_time_ms <= baseline`；`costs`/`limits` |
| `commopt --config fixtures/commopt_bad.json` | `commopt_bad.json`（overlap 1.5、bucket 0） | — | 2 | stderr `error:` |
| `checkpoint --config fixtures/checkpoint_ok.json --faults fixtures/faults_ok.json` | 200 步、间隔 20、保存 3s、故障步 55、停机 10s、恢复 5s | `ok` | 0 | `model_kind="toy_checkpoint_simulator"`、`not_real_cluster=true`、`lost_steps=15`、`recompute_steps=15`、`resume_events=1`、`total_time_s` |
| 同上加 `--scan-intervals 10,20,40,80` | 同上 | `ok` | 0 | `scan` 4 行，每行 `interval`/`total_time_s`/`save_overhead_s`/`lost_steps`（10/20/40/80 对应总时间 277/257/242/276、丢步 5/15/15/55，以本机输出为准） |
| `checkpoint --config fixtures/checkpoint_bad.json --faults fixtures/faults_ok.json` | 缺 `rng` | `fail` | 1 | `failed` 含 `missing_state_item:rng` |
| `schedule --config fixtures/schedule_ok.json` | 4 节点/每机架 2 节点、J1/J2/J3 | `ok` | 0 | `model_kind="toy_gang_scheduler"`、`preemptions>=1`、`resumes>=1`、`gang_violations=[]`、`makespan` |
| `schedule --config fixtures/schedule_bad.json` | B1 要 3 节点>集群 2、B2 nodes>1 但 `requires_gang=false` | `fail` | 1 | `failed` 含 `job_exceeds_cluster:B1`、`gang_violations` 含 `non_gang_multinode_job:B2` |
| `efficiency --config fixtures/efficiency_ok.json` | 六项和 1000ms、tokens/step 16384、8 卡、strong、`6P` 粗估、集群总峰值 1e15（= 8 × 1.25e14） | `ok` | 0 | `T_iter_ms=1000`、`throughput_global_tokens_per_s=16384`、`throughput_per_gpu_tokens_per_s=2048`、`scaling_efficiency=0.125`、`mfu≈0.6881`、`diagnosis` 最大分量 `compute` |
| `efficiency --config fixtures/efficiency_bad.json` | 六项和 1000 但 `t_iter_ms=900` | `fail` | 1 | `failed` 含 `time_breakdown_sum_mismatch` |
| `check` | 内置断言 | — | 0 | `check: ok（6 组断言通过）` |

**统一状态与退出码**：`comm`/`commopt`/`checkpoint`/`schedule`/`efficiency` 输出 JSON 到 stdout，子命令 `status` 取 `ok` / `fail`（本章无 `skip` 分支，不使用 `ok_with_skip`/`skip`）；`check` 只打印纯文本 `check: ok（6 组断言通过）`（不输出 JSON）。子检查为 `failed` 列表与 `warnings` 列表。退出码：`ok` → 0；`fail` → 1；参数/输入/夹具结构错误 → 2（stderr 打印 `error:`）。**`fail` 不是通过**；报告里不得把 `fail` 项写成 `pass`。

**关键字段口径**：

- `comm`：`ring_allreduce_bytes(N,S) = 2(N−1)/N·S`，`reduce_scatter_bytes(N,S) = (N−1)/N·S`；消息时间 `latency_ms + bytes × protocol_factor / (bandwidth_gb_s × 10^9) × 1000`；DP 梯度按每层一条消息；ZeRO stage 0/1/2 字节同 DP 的 `2Ψ`（stage 1/2 消息数加倍），stage 3 为 `3×(N−1)/N·S`（梯度 reduce-scatter + all-gather 与参数 all-gather，消息数 `3×layers`）；TP 激活 All-Reduce = `tp_allreduce_per_layer × layers` 条（标准口径每层前后向各 2 次，共 4 次，夹具取 `tp_allreduce_per_layer=4`），每条 `ring_allreduce_bytes(tp, micro_batch×seq_len×hidden×activation_bytes)`；PP 为 `2 × micro_batches` 条激活点对点（`pp=1` 为 0）；通信占比 = 暴露通信 / 迭代时间；本子命令未计重叠，故 `exposed_comm_ms = comm_time_ms`、`exposed_ratio = comm_ratio = comm_time_ms / (compute_time_ms + comm_time_ms)`。配置缺陷（`world_size_mismatch`、`zero_without_dp`、`tp_not_divisible_heads`）写 `failed` 并判 `fail`。
- `commopt`：窗口按 `g = grad_accum` 个 micro-batch 对齐；**梯度压缩只缩梯度通信字节**：优化后梯度字节 = `dp+zero` 原始字节 × `compression_ratio`、梯度消息数 = `max(1, ceil(压缩后梯度字节 / bucket_bytes))`；激活字节 = `g × (tp+pp 原始字节)`（不压缩）、激活消息数 = `g × 原激活消息数`；`exposed_time_ms = max(0, comm_time_ms − overlap_fraction × compute_opt)`；`effective_step_time_ms = total_window_ms / g`；`baseline`/`optimized` 均输出 `exposed_time_ms`、`exposed_ratio`（= `exposed_time_ms / total_window_ms`）、`total_window_ms`。
- `checkpoint`：模型权重/优化器状态/调度器/RNG/数据位置/步数/配置版本/分片元数据为必存项，缺任一项 → `missing_state_item:<name>`；同步 checkpoint 阻塞训练并计入 `save_overhead_s`，异步在后台完成并计入 `background_io_s`；故障后恢复只选 `step <= 当前步` 且 `finish_raw <= 故障时刻`（故障发生、停机开始之前）的最近存档；`lost_steps = step − restored_step`；`recovery_time_s = downtime_s + resume_time_s`；最后一步不保存。
- `schedule`：节点按 `node // nodes_per_rack` 分机架，优先整组同机架；抢占只针对优先级严格更低且 `preemptible=true` 的运行作业；被抢占且 `supports_checkpoint=true` 保留剩余时长、恢复时额外付出 `checkpoint_overhead_time` 并计 `resumes`；否则进度清零按完整时长重排并计 `lost_progress_jobs`；需求超过集群记 `failed`，多节点作业 `requires_gang=false` 记 `gang_violations`。`wait_time` 是首次启动等待（`first_start − submit_time`，不含被抢占后的等待）；`preempt_wait_time` 累计被抢占到恢复的等待；`total_wait_time = wait_time + preempt_wait_time`；`makespan = 最晚完成时刻 − 最早提交时刻`（runnable 作业集合）。
- `efficiency`：`T_iter = 六项之和`；给 `t_iter_ms` 且和不一致 → `time_breakdown_sum_mismatch`；`throughput_global = tokens_per_step / (T_iter/1000)`；strong：`S = baseline/T_iter`、`E = S/gpus`；weak：`S = gpus × baseline/T_iter`、`E = baseline/T_iter`；`flops_per_token = flops_per_token_factor × model_params`；`mfu = throughput_global × flops_per_token / peak_flops`，其中 `peak_flops` 是**整集群聚合峰值**（= 单卡峰值 × 卡数），不是单卡峰值；`diagnosis` 取最大分量与次大项给候选方向，不替读者下唯一结论。

## 3. 夹具声明

`fixtures/` 是**测试夹具，不是数据集；不用于业务读数**：

- `comm_ok.json`：8 卡 dp=4/tp=2/pp=1/zero=2，7B 构造配置（32 层、hidden 4096、heads 32、seq 2048、micro_batch 1），带宽 50 GB/s、延迟 0.02 ms、compute 250 ms；`comm_bad.json`：dp=1/tp=2/pp=1 但 `world_size=4` 且 `zero_stage=3`；
- `commopt_ok.json`：在 `comm_ok` 基础上 overlap 0.6、grad_accum 4、compression 0.5、bucket 1e10 字节；`commopt_bad.json`：overlap 1.5、bucket 0；
- `checkpoint_ok.json`：200 步、每步 1s、间隔 20 步、保存 3s、同步、恢复 5s、保留 3 份、seed 7、8 项状态齐全；`checkpoint_bad.json` 缺 `rng`；`faults_ok.json`：故障步 55、停机 10s；
- `schedule_ok.json`：4 节点、每节点 8 卡、每机架 2 节点、`time_unit=hour`、抢占额外耗时 0.5；J1（2 节点、4h、优先级 2、可抢占、支持 checkpoint）、J2（2 节点、6h、优先级 2、不可抢占）、J3（2 节点、3h、优先级 5、2h 提交）；`schedule_bad.json`：B1 要 3 节点但集群 2 节点、B2 多节点但 `requires_gang=false`；
- `efficiency_ok.json`：六项 600/200/50/30/80/40 ms、`t_iter_ms=1000`、tokens/step 16384、8 卡、`strong`、单卡基线 1000ms、参数 7e9、`flops_per_token_factor=6.0`、`peak_flops=1e15`（整集群聚合峰值 = 8 卡 × 1.25e14 单卡构造假设）；`efficiency_bad.json`：六项和 1000 但 `t_iter_ms=900`。

ID 用泛化前缀，无真实主机名、账号、真实集群配置或价格。改夹具做演练请先建 `out/` 目录（PowerShell：`New-Item -ItemType Directory -Force out`；bash：`mkdir -p out`；`out/` 已在 `.gitignore` 忽略），把夹具文件复制到 `out/` 改副本，不要改 `fixtures/` 源。

## 4. 模块分工

| 文件 | 作用 |
|---|---|
| `comm_cost.py` | 集合通信字节（Ring All-Reduce、Reduce-Scatter/All-Gather）、α-β 消息时间、DP/ZeRO/TP/PP 每步通信量、通信占比与暴露通信 |
| `comm_opt.py` | 同窗口对比：重叠、梯度分桶、梯度累积摊薄、压缩与代价/边界 |
| `fault_sim.py` | toy checkpoint / 故障注入模拟：保存点、故障注入、丢失步、重算、恢复时间、总时间与间隔扫描 |
| `schedule_sim.py` | toy 多机多卡调度：队列、gang、机架优先、优先级抢占与 checkpoint 联动 |
| `efficiency.py` | 迭代时间拆解、吞吐、扩展效率（strong/weak）、MFU（`6P`/`6PD` 粗估）、瓶颈诊断 |
| `main.py` | CLI 与统一退出码（`ok`→0，`fail`→1，参数/结构错误→2 且 stderr 打 `error:`） |
| `make_figures.py` | 生成 `book/track-c/assets/images/c11/` 下 2 对浅/深 SVG（纯字符串模板，不依赖 matplotlib） |
| `practice.py` | 4 个 TODO 练习入口；未实现时测试自动 skip |
| `tests/test_c11.py` | 软件测试：各子命令正常/缺陷分支、确定性、公式与字段、退出码 0/1/2、练习 skip |

## 5. 未验证

真实集群 NCCL 通信与拓扑表现、真实 checkpoint 存储/异步一致性、真实调度系统（Slurm/Kubernetes/Ray）与真实训练效率曲线（L3 地图，均标未验证）；工程门 `pytest`/`ruff`/`compileall`/`quarto render` 的实际运行（离线环境 `pytest`/`ruff` 需联网安装一次，未运行就写“未运行”）；macOS/Linux 与远端 CI。2026-12-29 调度方在 GPU 平台跑过同机 2 卡 NCCL allreduce 探针（见 `RUNS.md`），不是多机训练或集群实测，本目录运行命令仍不调用 GPU/NCCL。
