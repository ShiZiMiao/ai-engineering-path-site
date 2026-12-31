# C12 AI 生成代码审查记录（review-record）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数**。`kvpool`/`engine`/`quant`/`spec`/`tp`/`metrics` 是 toy 模拟器或纸面模型（`estimated: true`、`not_real_engine: true`）；全部不是真实推理引擎、真实模型或真机实测。

- 日期：2026-12-28
- 范围：方向 C 第 12 章 C12《推理引擎与量化》参考实现 `code/shiguang/track-c/c12/`
- 意图：用纯 Python 3.12 标准库、CPU-only、离线演示分页 KV 块分配与碎片、toy 引擎调度（连续批/分块预填充/前缀复用）、toy 量化误差（RTN/GPTQ-toy/AWQ-toy/FP8）、纸面 Speculative Decoding、纸面推理 TP、benchmark 指标汇总与 SLO 判定；所有数字来自显式配置与 toy/纸面模型。
- 产出：`stats_util.py`、`kv_pool.py`、`engine_sim.py`、`quant_err.py`、`spec_decode.py`、`tp_scale.py`、`metrics.py`、`main.py`、`make_figures.py`、`practice.py`、`fixtures/`（13 个夹具文件）、`tests/test_c12.py`、README/RUNS/CHECKLIST/review-record/requirements/pyproject/.gitignore。

## 我查了什么

- 正确性：`kv_pool.blocks_needed` 的 `ceil(tokens/block_size)` 与内部碎片；分页并发上限 ≥ 连续预留；`engine_sim` 的每步流程（继续在途 prefill → 按模式准入 → decode 与输出计数 → 释放）、静态批队头阻塞、分块预填充 `prefill_steps > 1`、前缀命中与 `saved_prefill_tokens`、TTFT/TPOT 口径（`output_len=1` 时 TPOT=0）；`quant_err` 的对称/非对称公式、per-tensor/per-channel/group 分块、GPTQ-toy 相邻列反馈、AWQ-toy 通道缩放、FP8 E4M3/E5M2 nearest 取整与饱和计数、`bytes_per_param`/`effective_bytes_per_param`/`weight_rel_error`/`output_cosine`（截断到 [−1,1]）；`spec_decode` 的 `(1−θ^(γ+1))/(1−θ)`、加速、二分盈亏平衡；`tp_scale` 的权重/KV 均分、`ring_factor=2(N−1)/N`、`throughput = tokens_per_step/(step_ms/1000)` 与扩展/通信占比；`metrics` 的最近秩分位数（升序第 `ceil(p/100×n)` 个）、失败/超时不进分位数、三类计数、SLO 判定。
- 边界：缺参/类型错误/非法枚举走 `ValueError` → CLI 退 2 并打 `error:`；配置缺陷（块数不足、请求长度非法、重复 ID、超预算、group_size 不整除、GPTQ-toy 非 per_channel、accept_rate=0、TP 非 2 的幂/KV 头不整除、样本 success+timeout 同真等）按夹具判 `fail`（退 1）并写 `failed` / `slo_violations`。
- 安全与数据：无网络、无 GPU、无真实引擎/模型调用，无密钥；夹具全部构造、ID 泛化（`RQ`/`RQB`/`EQ`/`EQB`/`MQ`/`MQB`），无真实主机名/账号/模型名/价格；未读取、未生成、未修改 `§6.35` `manifest.json`。
- 已知实现简化：`engine_sim` 未建模显存容量上限、抢占、优先级、输出长度随机性与网络传输，前缀复用以 `prefix_id` 命中计省掉 token、不建模块共享引用计数；`quant_err` 的 GPTQ-toy 只做相邻列误差反馈（非二阶 Hessian）、AWQ-toy 用校准输入平均绝对值作通道重要度（非原始网格搜索）；`tp_scale` 的理想均分与 α-β 简化忽略重叠、负载不均与调度。

## 我跑了什么

本机无执行环境：**待调度方实跑** `python main.py ...`（`kvpool`/`engine`/`quant`/`spec`/`tp`/`metrics`/`check`/`figures`）、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`quarto render`，详见 `RUNS.md`；这些项目不写成“已通过”。未访问服务器、未使用 GPU。代码经人工逐行静态审查（对照任务书 §6.1 CLI 与输出契约、夹具字段与断言逻辑），实际运行结果待调度方补跑后回填。

## 发现与残余风险

- 待实跑确认：`main.py check` 的断言、各夹具的手算预期值（如 `metrics_ok`、`engine_ok` 的分位数与布尔关系）尚未经实跑确认；`quant_ok` 的 variants 关系（如 int4 per-channel 误差 < per-tensor）依赖构造矩阵，实跑若因边界（浮点取整）不成立需调整夹具 seed 或断言；`engine_ok` 的连续批 vs 静态批 `makespan`/TTFT P95 关系依赖请求到达与输出长度设计，实跑若相等需调整。
- 4 个 SVG 按 `make_figures.py` 同模板直接落盘，`figures` 重生成待调度方实跑；双主题目检未做。
- 真实推理引擎、量化工具与多卡推理 TP 均未验证（L3 地图）。

## 第 1 轮修订（2026-12-28）

- 正文按主编要求压缩：删冗重复（§1 重复句与过细流程、§2–§7 重复解释与表内长句、§8 重复细则、§9 论文/地图长句、章末与参考思路压缩），保留三簇、必做 1–8、选做、挑战、自检题与验收要点；未改结构、夹具与代码逻辑。字数由约 9374 压到上限内（按 `scripts/count_cjk.py` 口径）；本机无执行环境，字数复核与工程门由调度方实跑。

## 第 2 轮修订（2026-12-28）

1. **GPTQ 行与 quant 实跑口径**（§4 表与 §4 正文）：GPTQ-toy 只做相邻列反馈，实跑 `gptq_toy_int4` 误差可能高于同粒度 per-channel RTN；表 138 行改为“真实 GPTQ 通常低于同粒度 RTN；本章 toy 只做相邻列反馈，实跑可能高于 per-channel RTN”，正文补充该限定。
2. **group-wise 行**（§4 表与 §4 正文）：`int4_group4` 的 `weight_rel_error` 略高于 per-channel，但 `output_cosine`/`max_abs_error` 更好；表 136 行与正文写明按指标口径看，不笼统写“误差最低”。
3. **推理 TP 切分对象**（§5、GLOSSARY）：改为“权重按矩阵行/列、KV 按头切到多卡；按层切分属于流水线并行 PP（回链 C11）”，消掉与“每层前后向 All-Reduce”的冲突；GLOSSARY 同步。
4. **改配置的 `out/` 副本规则**（§2、§5、必做 2、必做 4）：首次出现改配置处即写“按 README 的 `out/` 副本规则复制到 `out/` 改，不改 `fixtures/` 源”；必做 4 写明复制 `tp_ok.json` 到 `out/` 分别改 `tp_size=1/2/4` 再跑。
5. **metrics 缺陷夹具计数**（§6、`metrics.py`、README、RUNS、main/tests）：计数改为互斥 `n_success/n_timeout/n_fail/n_invalid`（`success` 与 `timeout` 同真记 `n_invalid`），fail 分支只返回非负计数与 `failed`/`slo_violations`，不再输出负 `n_fail` 与误导性的 `success_rate=1.0`；`check` 与 tests 补 `n_fail >= 0`、`n_invalid >= 0` 及未知 SLO 键 `ValueError` 断言。
6. **未知 SLO 键口径**（§6、README、RUNS）：明确“未知 SLO 键按参数/结构错误退 2 并打 `error:`；GPU 利用率 > 100 记入 `failed` 判 `fail`”。
7. **`quant_bad.json` 描述统一**：正文/README/夹具 `_fixture_note` 改为“GPTQ-toy 配了 `group`（非 `per_channel`）”，与夹具实际 `scope` 一致。
8. **§8 预期结果要点与默认夹具对齐**：注明默认 `engine` 的 `prefix_cache=false` 所以 `prefix_cache_saved_prefill_tokens` 为 0（开 `prefix_cache` 后 > 0）、默认 `tp_size=2`（改 `tp_size=1` 时通信为 0）。
9. **§4 量化输出读法**：`output_cosine` 明确为原始输出向量 y 与量化后输出向量 y_hat 的余弦 cos(y, y_hat)；离群列为“索引 2 的列（0 起，即第 3 列）”；`unknown_fp8_format` 注明仅在 `method=fp8` 时触发；并提示每个 variant 重复 `assumptions`/`unverified`，对比只看三列。
10. **§8 术语**：pytest 是软件测试，与模型评测、引擎性能结论不是一回事（避免“引擎性能评测”混用）。
11. **L3 论文入口**：补齐标题、作者、年份与 arXiv 链接格式并标均未验证。
12. **SLO 首现定义**（§6）：补“SLO（Service Level Objective，服务等级目标）”，`slo_pass`/`slo_violations` 有依据；章首口径与 `out/` 副本说明同步。
