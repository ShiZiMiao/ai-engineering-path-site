# C12 自查清单（CHECKLIST）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。

## 范围与概念

- [x] 方向 C 第 12 章 C12；独立章，不走公共源；H1 `# 推理引擎与量化`，不写章号。
- [x] 3 个概念簇：C-C12-1 推理引擎的调度与 KV 显存管理（§2–§3）；C-C12-2 量化原理与解码/并行加速（§4–§5）；C-C12-3 推理指标与调优顺序（§6–§7）；§1 与 §9 L3 不计簇；统一验收只看 L1/L2。
- [x] 术语（连续批处理、分块预填充、前缀复用、分页 KV、块表、内部/外部碎片、weight-only 量化、对称/非对称、per-channel/group、校准数据、离群值、GPTQ、AWQ、FP8、质量门、Speculative Decoding、接受率、草稿成本比、盈亏平衡、推理 TP、TTFT/TPOT、吞吐/并发、分位数、成功率/超时率、GPU 利用率、调优顺序等）在术语与正文首次出现处给定义与类比，不拆簇。
- [x] 不重讲基础册第 51/44/48/50 章同层、C4 生产配置与选型、C7/C11 训练侧；不展开 C13、E2、E5 题单。
- [x] 不写方向名、裸章号、内部案例编号、手写图表号、内部主机名/账号/资源表名。

## 数据与边界

- [x] 全部使用构造测试夹具；不读取、不生成、不修改任何已登记的继续预训练与对齐实验包清单；正文只按名称提“已登记的继续预训练与对齐实验包”，不写未复跑计数、不写 `§6.35` 或内部案例编号。
- [x] `RUNS.md`/`README.md`/`CHECKLIST.md` 开头统一夹具声明；不新增 `§6.x`。
- [x] 所有数据子命令输出 `estimated: true`、`model_kind`、`not_real_engine: true`、`assumptions`、`unverified`。
- [x] 所有参数显式传入、无默认；缺参/非法退 2 并打 `error:`。
- [x] 不写“引擎跑通/真机实测/真实模型提升/集群实测”；统一写“toy 模拟/纸面模型/构造”。
- [x] 不设价格/榜单字段；不写价格、云厂商、GPU 型号峰值或榜单。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云账号；不访问服务器、不占 GPU、不改 GPU 资源表；不导入 PyTorch/NumPy/matplotlib/Transformers/vLLM/SGLang。
- [x] 子命令：`kvpool`/`engine`/`quant`/`spec`/`tp`/`metrics`/`check`/`figures`；退出码 `ok`→0，`fail`→1，错误→2（stderr `error:`）。
- [x] 运行命令与工程门：已备齐命令链、夹具与测试；**本机无执行环境，`python main.py`、`pytest`、`ruff`、`compileall`、`quarto render` 待调度方实跑**（见 `RUNS.md` 与 `review-record.md`）；不写成“已通过”。
- [x] 正文只贴 ≤30 行关键片段并给文件路径与预期输出；长代码回仓库路径。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c12/fig-c12-1-engine-kv-{light,dark}.svg`、`fig-c12-2-quant-spec-{light,dark}.svg`；正文写 `assets/images/c12/...`，`{.only-light}`/`{.only-dark}` 各引一次；`make_figures.py` 可按同模板重生成 2 对 SVG；不做动画。
- [x] Mermaid 2 张（§2 调度流程、§8 c12 命令链与 C13 交接）；不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。
- [x] §9 L3 表含“验证状态”列（逐行“未验证”），表题与正文说法一致。

## 结构门与文件

- [x] 正文 `book/track-c/12-inference-engine-quantization.qmd`；代码 `code/shiguang/track-c/c12/`；图片 `book/track-c/assets/images/c12/`。
- [x] 不改主 `book/_quarto.yml`、不改其他章、不改案例与定稿文档、不改 GPU 资源表、不发布、不写 `published.txt`。
- [x] `book/track-c/_quarto.yml` 的 `chapters` 已追加本章做本地预览（按既有先例）；`book/track-c/index.qmd` 入口已追加。
- [x] `GLOSSARY.md` 补 C12 条目与口径注记（第 2 轮同步推理 TP 切分口径）。

## 第 1–2 轮修订记录

- [x] 第 1 轮：正文压缩到 8,300 CJK 上限内；删冗重复、压缩表内长句与 §9/章末铺陈；结构与三簇不动。
- [x] 第 2 轮：§4 表 GPTQ / group-wise 行按实跑口径改写（GPTQ-toy 可能高于 per-channel RTN；group4 的 `weight_rel_error` 略高于 per-channel 但 `output_cosine`/`max_abs_error` 更好）；§5 TP 改为“权重按矩阵行/列、KV 按头切，按层属于 PP”并同步 GLOSSARY；§2/§5/必做 2/必做 4 补 `out/` 副本规则与改配置命令；`metrics.py` 计数改为互斥 `n_success/n_timeout/n_fail/n_invalid`、fail 分支不输出分位数与率（消除负 `n_fail`）；§6 未知 SLO 键退 2、GPU 利用率 > 100 判 fail；`quant_bad.json` 描述统一为 `group`（非 `per_channel`）；§8 预期结果与默认夹具对齐；§4 `output_cosine` 定义、离群列 0 起索引、`unknown_fp8_format` 仅 `method=fp8` 时；§6 补 SLO 定义；§8 措辞改“引擎性能结论”；§9 论文入口补标题/作者/年份；章首重复 C11 与编辑指令式措辞已清理。
