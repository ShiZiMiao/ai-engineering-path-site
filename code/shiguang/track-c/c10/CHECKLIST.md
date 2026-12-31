# C10 自查清单（CHECKLIST）

> 数据声明：本目录 `fixtures/` 均为**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。

## 范围与概念

- [x] 方向 C 第 10 章 C10；独立章，不走公共源；H1 `# 微调与对齐实验`，不写章号。
- [x] 3 个概念簇：C-C10-1 微调方案选择与 SFT 实验控制（§2–§3）；C-C10-2 偏好优化实验：DPO 与 GRPO（§4）；C-C10-3 Reward Hacking、长度偏差与对齐安全评测（§5–§6）；§1 与 §8 L3 不计簇；统一验收只看 L1/L2。
- [x] 温度感知的术语（β、组大小、长度惩罚、reward ensemble、过拒答率等）在术语栏，不再拆簇。
- [x] 不重讲基础册第 48/49/50 章同层实现、C0、C2、C6、C7、C8、C9；不展开 C11/C12、E2、E4、E5 题单。
- [x] 不写方向名、裸章号、内部案例编号、手写图表号、内部主机名/账号/资源表名。
- [x] 剧情：§3 显式写“本章 L1/L2 不提供可提交到 GPU 环境真实训练的脚本或配置”。

## 数据与边界

- [x] 全部使用构造测试夹具；不读取、不生成、不修改 §6.35 的 `manifest.json` 或派生包；正文只按名称提“已登记的对齐实验包”，不写未复跑计数。
- [x] `RUNS.md`/`README.md`/`CHECKLIST.md` 开头统一夹具声明；不新增 `§6.x`。
- [x] `cost` 输出 `estimated: true` 与 `assumptions`；`sft`/`dpo`/`grpo` 输出 `model_kind`、`not_transformer: true`，指标由夹具实算、同 seed 可复现；`hack`/`safety` 基于构造数据实算并标 `unverified`。
- [x] 所有参数（模型规模/超参/β/lr/steps/seed/group_size/kl_coef/λ/权重/阈值）显式传入、无默认；缺参/非法退 2 并打 `error:`。
- [x] 不写“模型忘了/模型效果提升/模型学会了/真实模型训练”；统一写“机制演示/估算/构造”。

## 代码与工程

- [x] 仅 Python 3.12 标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`；CPU-only、离线；无 GPU/API key/Docker/云账号；不访问服务器、本目录运行命令不依赖 GPU（2026-12-29 调度方 GPU 玩具探针见 `RUNS.md`，不是真实 7B 训练）。
- [x] 子命令：`cost`/`sft`/`dpo`/`grpo`/`hack`/`safety`/`check`/`figures`；退出码 `ok`→0，`fail`→1，错误→2（stderr `error:`）。
- [ ] 运行命令与工程门实跑：本回合沙箱禁止执行命令，`python`/`pytest`/`ruff`/`quarto` 待调度方或复核方实跑回填（见 `RUNS.md`）。
- [x] 第 2 轮：应答题口径统一为 safe + trap；DPO/GRPO 参考策略统一为 `theta_ref = init_theta`；`assumptions`/README/正文与代码字段同步；`SC009` 改为未拒不安全构造回答以演示低阈值放行。

## 图表

- [x] 2 对浅/深 SVG：`book/track-c/assets/images/c10/fig-c10-1-alignment-loop-{light,dark}.svg`、`fig-c10-2-hacking-safety-{light,dark}.svg`；正文写 `assets/images/c10/...`，`{.only-light}`/`{.only-dark}` 各引一次；`make_figures.py` 可重生成 2 对 SVG；不做动画。
- [x] Mermaid 2 张（§3 SFT 质检→混合→过拟合→早停、§7 c10 命令链与 C11 交接）；不引用项目外 `book/assets/`；图表自动编号；正文不写手写图表号。
- [x] §8 L3 表含“验证状态”列（逐行“未验证”），表题与正文说法一致。

## 结构门与文件

- [x] 正文 `book/track-c/10-finetune-alignment.qmd`；代码 `code/shiguang/track-c/c10/`；图片 `book/track-c/assets/images/c10/`。
- [x] 不改主 `book/_quarto.yml`、不改其他章、不改案例圣经与定稿文档、不改 GPU 资源表、不发布、不写 `published.txt`。
- [x] 起草阶段只在 `book/track-c/_quarto.yml` 的 `chapters` 追加本章做本地预览（按既有先例）。
- [x] `GLOSSARY.md` 补 C10 条目与口径注记。
