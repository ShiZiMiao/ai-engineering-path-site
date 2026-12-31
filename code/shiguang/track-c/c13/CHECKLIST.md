# C13 自查清单（CHECKLIST）

> 测试夹具，不是数据集；不用于业务读数；不进入案例圣经。

## 范围与概念

- [x] 方向 C 第 13 章 C13；独立章，不走公共源；H1 `# 蒸馏、小模型与论文复现`，不写章号。
- [x] 3 个概念簇：C-C13-1 蒸馏与剪枝（§2–§3）；C-C13-2 模型合并（§4）；C-C13-3 论文复现方法（§5–§6）；§1 与 §8 L3 不计簇；§7 工具验证；统一验收只看 L1/L2。
- [x] 术语（知识蒸馏、软标签、温度、KD 损失、logit/特征/序列/推理蒸馏、离线/在线蒸馏、剪枝、非结构化/结构化剪枝、稀疏度、剪后微调、任务向量、同源前提、model soup、SLERP、TIES、符号冲突、主张-证据对照、复现清单、逐位/统计/趋势复现、仅结论对照、缩小复现、消融、基线公平等）首次出现给定义与类比，不拆簇。
- [x] 不重讲基础册第 52/48/47/46/36/50/31 章同层、C2 评测协议与区间、C10 微调/对齐实现、C11/C7 分布式、C12 量化与引擎、C8 数据工程；不展开 C14、E2、E5 题单。
- [x] 不写方向名、裸章号、内部案例编号、手写图表号、内部主机名/账号/资源表名。

## 数据与边界

- [x] C13 不新增数据事实、不生成派生清单；不新增 `§6.x`、不追加 `§6.36.x`；不读取、不生成、不修改 §6.35 的内容、`manifest.json` 或派生包；正文只按名称提“已登记的继续预训练与对齐实验包”，不写内部案例编号或 `§6.35`、不写派生计数。
- [x] `RUNS.md`/`README.md`/`CHECKLIST.md`/`fixtures/` 开头统一夹具声明。
- [x] 所有数据子命令输出 `estimated: true`、`model_kind`、`not_real_model: true`、`assumptions`、`unverified`。
- [x] 所有参数显式传入、无默认；缺参/非法退 2 并打 `error:`。
- [x] 不写“真实模型提升/剪枝加速/复现成功/真机实测”；统一写“toy/构造”；不设价格/榜单字段；不写论文数值结论。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云账号；不访问服务器、本目录运行命令不占 GPU、不改 GPU 资源表也不回填（2026-12-29 调度方 GPU 玩具探针见 `RUNS.md`，不是真实模型实验）；不导入 PyTorch/NumPy/matplotlib/Transformers/TRL/PEFT/Accelerate/DeepSpeed/mergekit。
- [x] 子命令：`kdistill`/`prune`/`merge`/`repro`/`check`/`figures`；退出码 `ok`→0，`fail`→1，错误→2（stderr `error:`）；`repro` 有效但只达统计复现/未复现时 `status=ok`。
- [x] 合并只做同源：`merge_toy.py` 只实现同源 toy 合并与同源校验；`merge_bad.json` 保留 tokenizer/架构/基座不一致的拦截用例；异源与置换对齐只在正文边界和 L3 地图一句话；不新增对齐子命令。
- [x] 运行命令与工程门：已备齐命令链、夹具与测试；第 3–5 轮读者试读/复核已实跑运行命令与 `check`（见 `pipeline/rounds/c13/` 与 `RUNS.md`）；**本环境收尾轮未执行 `pytest`、`ruff`、`compileall`、`figures`、`quarto render`，待调度方实跑**（见 `RUNS.md` 与 `review-record.md`）；不写成“已通过”。
- [x] 正文只贴 ≤30 行关键片段并给文件路径与预期输出；长代码回仓库路径。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c13/fig-c13-1-distill-prune-{light,dark}.svg`、`fig-c13-2-merge-repro-{light,dark}.svg`；正文写 `assets/images/c13/...`，`{.only-light}`/`{.only-dark}` 各引一次；`make_figures.py` 可按同模板重生成 2 对 SVG；不做动画。
- [x] Mermaid 2 张（§4 同源合并流程、§7 c13 命令链与 C14 交接）；不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。
- [x] §8 L3 表含“验证状态”列（逐行“未验证”），表题与正文说法一致；不写“待实跑”“若资源允许可跑”。

## 结构门与文件

- [x] 正文 `book/track-c/13-distillation-small-models.qmd`；代码 `code/shiguang/track-c/c13/`；图片 `book/track-c/assets/images/c13/`。
- [x] 不改主 `book/_quarto.yml`、不改其他章、不改案例与定稿文档、不改 GPU 资源表、不发布、不写 `published.txt`。
- [x] `book/track-c/_quarto.yml` 的 `chapters` 已追加本章做本地预览（按既有先例）。
- [x] `GLOSSARY.md` 补 C13 条目与口径注记。
