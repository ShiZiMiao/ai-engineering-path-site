# C9 自查清单（CHECKLIST）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。

## 范围与概念

- [x] 方向 C 第 9 章 C9；独立章，不走公共源；H1 `# 数据配比与继续预训练`，不写章号。
- [x] 3 个概念簇：C-C9-1 数据配比与课程学习（§2–§3）；C-C9-2 继续预训练与灾难性遗忘（§4–§5）；C-C9-3 长上下文训练（§6）；§1 与 §8 L3 不计簇；统一验收只看 L1/L2。
- [x] 温度采样、过采样、有效轮次、回放、位置插值、RoPE scaling、长度分桶等在术语栏，不再拆簇。
- [x] 不重讲基础册第 44/46/47/48 章、C7、C8 同层；不展开 C10–C12、E2、E5 题单；不写 SFT/DPO/GRPO/Reward Hacking/安全评测正文。
- [x] 不写方向名、裸章号、内部案例编号、手写图表号。

## 数据与边界

- [x] 不新增案例事实、ID、字段、seed、切分、读数；不改 §6.15–§6.19 读数。
- [x] 未读取、未生成、未修改 §6.35 的 `manifest.json`；不做 §6.15 语料的只读派生；全部用构造测试夹具；正文只按名称提“已登记的继续预训练与对齐实验包”。
- [x] 所有参数（`--tokens`、`--temperature`、`--max-epochs`、`--seed`；`replay_ratio`/`steps`/`decay`/`seed`；`longctx` 配置字段）全部显式传入、无默认；缺参/非法退 2 并在 stderr 打 `error:`。
- [x] `cpt` 输出必含 `model_kind: "toy_counting_model"`、`not_transformer: true`，README/正文/图表/验收统一写“不是 transformer、不是真实模型效果”“机制演示”；`before`/`after`/`delta`/`forgetting_delta` 由夹具文本实算，无预置结果数字。
- [x] `longctx` 输出含 `estimated: true` 与 `assumptions` 系数；全部为纸面估算，非实测显存/训练时间。
- [x] 不写“模型忘了/模型效果提升”，统一写“机制演示”；不编造真实模型效果、真实语料规模、许可结论或法律意见；不写价格/榜单/厂商评测。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云账号；不访问服务器、不依赖 GPU。
- [x] 子命令：`mix`/`cpt`/`longctx`/`check`/`figures`；退出码 `ok`→0，`fail`→1，错误→2（stderr `error:`）。
- [x] 夹具声明与 `RUNS.md`/`CHECKLIST.md` 开头一致。
- [x] `check` 已由试读实跑通过；`pytest`/`ruff`/`compileall`/`quarto render` 待调度方实跑，见 `RUNS.md`。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c09/fig-c09-1-cpt-loop-{light,dark}.svg`、`fig-c09-2-longctx-{light,dark}.svg`；正文写 `assets/images/c09/...`，`{.only-light}`/`{.only-dark}` 各引一次。
- [x] Mermaid 2 张（§3 配比→阶段→代理实验流程、§7 c09 命令链与 C10 交接）；`make_figures.py` 可重生成 2 对 SVG；不做动画。
- [x] 不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。

## 结构门与文件

- [x] 正文 `book/track-c/09-data-mix-continued-pretraining.qmd`；代码 `code/shiguang/track-c/c09/`；图片 `book/track-c/assets/images/c09/`。
- [x] 不改主 `book/_quarto.yml`、不改其他章、不改案例圣经与定稿文档、不发布、不写 `published.txt`。
- [x] 起草阶段只在 `book/track-c/_quarto.yml` 的 `chapters` 追加本章做本地预览（按既有先例）。
