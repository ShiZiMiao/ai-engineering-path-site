# C11 AI 生成代码审查记录（review-record）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数**。`comm`/`commopt`/`efficiency` 是 `estimated` 纸面估算；`checkpoint`/`schedule` 是 toy 模拟器；全部不是 NCCL、真实存储、真实调度系统或集群实测。

- 日期：2026-12-28
- 范围：方向 C 第 11 章 C11《分布式训练进阶》参考实现 `code/shiguang/track-c/c11/`
- 意图：用纯 Python 3.12 标准库、CPU-only、离线演示通信量/暴露通信、通信优化代价对照、checkpoint 频率与故障恢复、gang 调度与抢占、迭代时间拆解/MFU/扩展效率；所有数字来自显式配置与 toy 模拟。
- 产出：`comm_cost.py`、`comm_opt.py`、`fault_sim.py`、`schedule_sim.py`、`efficiency.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`（11 个夹具文件）、`tests/test_c11.py`、README/RUNS/CHECKLIST/review-record/requirements/pyproject/.gitignore。

## 我查了什么

- 正确性：Ring All-Reduce 公式 `2(N−1)/N·S` 与 Reduce-Scatter/All-Gather `(N−1)/N·S`；DP/ZeRO/TP/PP 通信分类；`commopt` 按同一窗口 `g = grad_accum` 对齐、梯度压缩只缩梯度字节、优化后不增暴露时间；checkpoint 保存点、故障注入丢步与异步 finish 判定（按故障时刻）；调度器 gang、机架优先、抢占与 checkpoint 联动、不可抢占作业进度清零、`wait_time`/`preempt_wait_time`/`makespan` 口径；效率拆解求和校验、strong/weak 扩展公式、MFU 界限。
- 边界：所有非法/缺失参数走 `ValueError` → CLI 退 2 并打 `error:`；配置缺陷（并行维乘积不符、缺状态项、超集群需求、时间拆解不一致）按夹具判 `fail` 并写 `failed` / `gang_violations`。
- 安全与数据：无网络、无真实调度器/存储调用，无密钥；夹具全部构造、ID 泛化、无真实主机名/账号/价格；本目录运行命令不调用 GPU/NCCL；2026-12-29 调度方另跑同机 2 卡 NCCL allreduce 探针（见 `RUNS.md`），不是多机训练或集群实测。
- 测试：`tests/test_c11.py` 覆盖各子命令正常/缺陷/退出码/确定性/公式，练习 TODO 未实现时 skip；`main.py check` 6 组断言覆盖通信公式与单调、优化方向与缺陷、checkpoint 丢步/扫描/缺陷（含异步故障时刻语义）、调度抢占与缺陷、效率拆解/扩展/MFU、weak 与 strong 口径差异。

## 第 1 轮审核修改（2026-12-28）

1. 通信占比统一定义为“暴露通信 / 迭代时间”：`comm` 未计重叠时 `comm_ratio == exposed_ratio`；`comm_cost.py` 显式分别计算 `exposed_comm_ms` 与 `exposed_ratio`。
2. `tp_allreduce_per_layer` 四个夹具统一为 4（与假设“每层前后向各 2 次、共 4 次”一致）；断言 `tp_allreduce_per_layer × layers`。
3. `fault_sim.py`：先记录 `fault_time = t`（故障发生、停机之前），再累加停机与恢复；`latest_complete(step, fault_time)` 只接受故障时刻已写完的存档。新增断言：保存 20s、故障步 55 时恢复到 step 20、`lost_steps=35`。
4. `efficiency.py` 明确 `peak_flops` 是整集群聚合峰值（= 单卡峰值 × 卡数），输出新增 `peak_flops_scope: "cluster_total"`。
5. §9 新增“论文与来源入口”，正文 §2/§7 给出处指引，未核实项标“卷期待核实/出处待核实”。
6. 正文 §4 把 RNG 展开为随机数生成器，§6 给 `makespan`、§2 给“拓扑（Topology）”，GLOSSARY 补条目。
7. 正文 §7 改写“加卡值不值”：看总吞吐（= 每卡吞吐 × 卡数），不看 `E(K)` 单项。

## 第 2 轮审核修改（2026-12-28）

1. 梯度压缩口径：`comm_opt.py` 改为只缩梯度字节（`grad_bytes_opt = grad_raw × compression_ratio`，激活字节 `g × act_raw` 不缩；分桶消息数用压缩后梯度字节）；`ASSUMPTIONS_EXTRA`/`LIMITS`/`costs`/docstring 同步；`exports optimized.gradient_bytes`/`activation_bytes`；正文 §3、表 `tbl-c11-2-methods`、README 字段口径统一为“只缩梯度字节、激活字节不变”。
2. FLOPs 与 `6P`/`6PD`：正文 §7 定义 FLOPs、参数量 `P`、token 数 `D`，区分每 token `6P` 与总 `6PD`，并把扩展效率记号从 `N` 改为 `K`（`S(K)=T_1/T_K`、`E(K)=S(K)/K`，避开 `6P` 的参数量记号与卡数撞名）；补“扩展效率不线性”的原因（暴露通信/同步/气泡/IO 不随卡数同比缩小）；GLOSSARY、README、make_figures 同步记号。
3. 扫描示例：正文 §4/§8 命令改为 `--scan-intervals 10,20,40,80`，正文给出 277/257/242/276 秒与丢步 5/15/15/55 的对照与故障步 55 的离散伪影说明；图注保留“示意”。
4. §8 层级：章首 L1 写“§8 命令（L1 命令）”，§8 目标改为“L1 命令 + L2 工程门”，与 L1 验收一致。
5. 必做 7 加“先红后绿”四步演练（复制 `comm_ok.json` 到 `out/`、改 `dp` 4→3 看 `ok→fail`、改回看 `fail→ok`、不改源）；验收 L2 解释红=失败、绿=通过。
6. 清理内部流程字样：RUNS/CHECKLIST/README/review-record 与夹具/代码注释去掉草稿阶段与内部清单相关的表述，正文 §1 与 §8 去掉读者看不懂的内部称谓；RUNS 如实记录运行结果，未写成“已通过”。
7. 调度字段：`schedule_sim.py` 新增 `preempt_wait_time` 与 `total_wait_time`；`makespan = 最晚完成时刻 − 最早提交时刻`；正文 §6 说明 `wait_time` 是首次启动等待（J1 `wait_time=0.0`、`preempt_wait_time=3.0`、`makespan=7.5`）。
8. §1 开头加导读（术语在 §2–§7 逐个展开）。
9. `comm_opt.py` 的 `baseline`/`optimized` 新增 `exposed_ratio`（= `exposed_time_ms / total_window_ms`），正文 §2/§3 与 README 同步。
10. `fault_sim.py` 模块 docstring 改为“先记录故障时刻 `fault_time`，再停机；恢复按 `fault_time` 时已完成的存档选择”。

## 第 2 轮字数压缩（2026-12-28）

正文 CJK 从 8,715 压到 8,164（全文 8,889 − 章首 562 − 代码块 163；`grep -o '[一-龥]'` 口径，≤ 8,300 上限）：压缩 §1/§2/§3/§4/§5/§6/§7/§8 铺陈与重复解释、精简 §9 论文入口与章末参考思路/验收/必做措辞；保留三簇、必做 1–8、选做、挑战、自检题与验收要点，未删图与表；代码与夹具未改。

## 第 3 轮审核修改（2026-12-28）

1. 必做 7 第①步与 README 第 77 行补“先建 `out/` 目录”（PowerShell `New-Item -ItemType Directory -Force out`、bash `mkdir -p out`）。
2. 图 2 浅/深 SVG 同步正文 §7 记号：`E(K)=(T_1/T_K)/K`、`MFU = 有效 FLOPs/s ÷ 整集群峰值 FLOPs/s，6P/6PD 是粗估`。
3. `RUNS.md` 改为读者可读的单一份实跑记录（去掉内部流程字样），按实测回填 `comm`/`commopt`/`checkpoint`/`schedule`/`efficiency`/`check` 与 `ruff` 通过结果，`pytest`/`compileall`/`figures`/`quarto render` 如实写未运行；`review-record.md` 与 `CHECKLIST.md` 同步。

## 我跑了什么

本机 Windows Python 3.12、离线 CPU-only：`comm`/`commopt`/`checkpoint`/`schedule`/`efficiency`/`check` 正常与缺陷夹具均按预期跑通，`ruff check .` 与 `ruff format --check .` 通过；`pytest`（离线未安装）、`compileall`（只读环境无法写缓存）、`figures` 与 `quarto render` 未运行，详见 `RUNS.md`。未访问服务器；本目录代码不调用 GPU/NCCL；调度方 2026-12-29 的 NCCL 探针见 `RUNS.md`。

## 发现与残余风险

- `schedule_sim.py` 抢占时的 `remaining` 基于 `finish_time − now` 计算，若同一时刻多次抢占，被抢占作业 `finish_time` 在首次被抢占时已清空；当前保镖（priority 严格更低 + 同时刻至多一次抢占目标）下未触发，但如需支持级联抢占需补测。
- 4 个 SVG 按 `make_figures.py` 同模板落盘，`figures` 重生成未运行；图 2 记号已与正文 §7 同步（`E(K)`、`6P`/`6PD`）。
- 真实 NCCL/DeepSpeed/FSDP/Megatron-LM/Slurm/K8s/Ray 与真实集群效率均未验证（L3 地图）。
