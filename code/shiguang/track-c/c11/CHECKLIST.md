# C11 自查清单（CHECKLIST）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数**。

## 范围与概念

- [x] 方向 C 第 11 章 C11；独立章，不走公共源；H1 `# 分布式训练进阶`，不写章号。
- [x] 3 个概念簇：C-C11-1 通信开销与通信优化（§2–§3）；C-C11-2 容错恢复与检查点管理（§4–§5）；C-C11-3 多机多卡调度与训练效率分析（§6–§7）；§1 与 §9 L3 不计簇；统一验收只看 L1/L2。
- [x] 术语（集合通信细节、暴露通信、gang scheduling、MFU、扩展效率口径、makespan、RNG 状态、拓扑、强/弱扩展等）在术语栏，不拆簇。
- [x] 第 1 轮修改：通信占比统一为“暴露通信 / 迭代时间”，`comm` 未计重叠时 `comm_ratio == exposed_ratio` 并注明；`tp_allreduce_per_layer` 夹具统一为 4；异步 checkpoint 以故障发生时刻判定已完成存档；`peak_flops` 明确为整集群聚合峰值（= 单卡峰值 × 卡数，新增 `peak_flops_scope: "cluster_total"`）；补 §9 论文来源入口；`makespan`/`RNG`/`拓扑`/强弱扩展进正文与 GLOSSARY；加卡结论改为看总吞吐、不以 `E(K)` 单项决定。
- [x] 不重讲 C7 显存账/切分推导、C8、C9、C10 同层；不展开 C12、E2、E5 题单。
- [x] 不写方向名、裸章号、内部案例编号、手写图表号、内部主机名/账号/资源表名。

## 数据与边界

- [x] 全部使用构造测试夹具；不读取、不生成、不修改任何已登记的继续预训练与对齐实验包清单；正文只按名称提“已登记的继续预训练与对齐实验包”，不写未复跑计数。
- [x] `RUNS.md`/`README.md`/`CHECKLIST.md` 开头统一夹具声明；不新增 `§6.x`。
- [x] 所有数据子命令输出 `estimated: true`、`model_kind`、`not_real_cluster: true`、`assumptions`、`unverified`。
- [x] 所有参数（并行维/带宽/延迟/协议系数/桶大小/压缩率/间隔/故障计划/seed/作业列表/时间分量/峰值 FLOPs/基线）显式传入、无默认；缺参/非法退 2 并打 `error:`。
- [x] 不写“集群跑通/多卡实测/真实调度器结果”；统一写“纸面估算/toy 模拟/构造”。
- [x] 不设 `price`/`cost_per_hour` 类字段；不写价格、云厂商；租卡成本估算留给附录五/P5-C。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云账号；不访问服务器、本目录运行命令不占 GPU、不改资源表（2026-12-29 调度方同机 2 卡 NCCL 探针见 `RUNS.md`，不是多机训练或集群实测）。
- [x] 子命令：`comm`/`commopt`/`checkpoint`/`schedule`/`efficiency`/`check`/`figures`；退出码 `ok`→0，`fail`→1，错误→2（stderr `error:`）。
- [x] 运行命令与工程门：`comm`/`commopt`/`checkpoint`/`schedule`/`efficiency`/`check` 正常与缺陷夹具通过、`ruff check .` 与 `ruff format --check .` 通过；`pytest`（离线未安装）、`compileall`（只读环境）、`figures`、`quarto render` 待补跑（见 `RUNS.md`）。
- [x] 第 2 轮修改：梯度压缩只缩梯度字节（正文/表格/README/comm_opt.py 统一）；FLOPs 与 `6P`/`6PD` 定义、扩展效率不线性原因补入 §7；扫描扩为 `10,20,40,80` 并说明故障步伪影；§8 目标改为“L1 命令 + L2 工程门”；必做 7 写“先红后绿”四步演练；`wait_time`/`preempt_wait_time`/`makespan` 口径与调度代码统一；删除正文与代码文档里的内部流程字样；正文压缩到 8,164 CJK（≤ 8,300）。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c11/fig-c11-1-comm-overlap-{light,dark}.svg`、`fig-c11-2-fault-efficiency-{light,dark}.svg`；正文写 `assets/images/c11/...`，`{.only-light}`/`{.only-dark}` 各引一次；`make_figures.py` 可重生成 2 对 SVG；不做动画。
- [x] Mermaid 2 张（§4 恢复流程、§8 c11 命令链与 C12 交接）；不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。
- [x] §9 L3 表含“验证状态”列（逐行“未验证”），表题与正文说法一致。

## 结构门与文件

- [x] 正文 `book/track-c/11-advanced-distributed-training.qmd`；代码 `code/shiguang/track-c/c11/`；图片 `book/track-c/assets/images/c11/`。
- [x] 不改主 `book/_quarto.yml`、不改其他章、不改案例与定稿文档、不改 GPU 资源表、不发布、不写 `published.txt`。
- [x] `book/track-c/_quarto.yml` 的 `chapters` 已追加本章做本地预览（按既有先例）。
- [x] `GLOSSARY.md` 补 C11 条目与口径注记。
