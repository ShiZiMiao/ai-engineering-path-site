# C7 review record

> 状态：**第 2 轮修改已落实**（LoRA 可训练参数状态含参数本身、优化器状态含主权重统一、列表行拆分、缺陷夹具单项化与中间维度独立夹具、strategy 合法值、review record 同源）；作者环境 Bash 被沙箱拦截，命令未运行；工程门由调度方实跑。以调度方复跑回填为准。

## 1. 意图

把基础册第 39 章的小 MLP 显存账升级为大模型训练显存账（7B 算例、混合精度确切口径、ZeRO 分片），讲清 DP/TP/PP/ZeRO 的切分对象与通信模式，落到给定卡数与显存的策略选择、代价与降级路线；L1/L2 全部为 CPU 可复算的纸面账与夹具校验。

## 2. 交付物

- 正文：`book/track-c/07-distributed-training-basics.qmd`（9 节 + 章末块；2 对浅/深 SVG + 1 张 Mermaid + 5 张表）。
- 代码：`code/shiguang/track-c/c07/`（`model_config.py`、`ledger.py`、`parallel_math.py`、`plan_check.py`、`main.py`、`make_figures.py`、`practice.py`、`configs/`、`fixtures/`、`tests/`、README/CHECKLIST/RUNS/`review-record.md`）。
- 图片：`book/track-c/assets/images/c07/fig-c07-1-memory-ledger-{light,dark}.svg`、`fig-c07-2-parallel-split-{light,dark}.svg`。
- 本地预览：`book/track-c/_quarto.yml` 的 `chapters` 加入 `07-distributed-training-basics.qmd`；不改主 `book/_quarto.yml`，不写 `published.txt`。

## 3. 已验证 / 未验证

### 作者环境

- Bash 被沙箱拦截，未运行任何命令（无 stdout/exit code）。
- 手工核对（与代码逻辑及测试断言一致）：
  - bf16 + Adam 每参数 2 + 2 + 4（主权重）+ 4（m）+ 4（v）= 16 B；fp32 + Adam 4 + 4 + 0 + 4 + 4 = 16 B；bf16 + SGD momentum 12 B；bf16 + SGD 8 B（2 + 2 + 4，代码 `bytes_per_param` 与 `tests/test_c07.py` 一致）。
  - 7B 模型状态 `7e9 × 16 B = 112 GB`（≈104.31 GiB）；激活粗估 `1×2048×4096×32×2×2 = 1.0737 GB`；余量 10%；单卡合计 124.3811 GB。
  - 8 卡模型状态：ZeRO-1 `14+14+84/8=38.5`、ZeRO-2 `14+(14+84)/8=26.25`、ZeRO-3 `112/8=14`；对应合计（+1.0737+10% 余量）：43.5311 / 30.0561 / 16.5811 GB。
  - TP=8（zero0，dp=1）模型状态 14 GB，合计 16.5811 GB；PP2+ZeRO-2（dp=4）19.25 GB，合计 22.3561 GB；PP4+ZeRO-2（dp=2）15.75 GB，合计 18.5061 GB。
  - LoRA（旁路比例 0.01）：基座仍是完整 7B `7e9×2 B=14.0 GB`；可训练参数状态 = 参数本身 0.14 + 梯度 0.14 + 主权重 0.28 + 优化器状态（m/v）0.56 = `1.12 GB`（70M×16 B）；模型状态 15.12 GB，+ 激活 1.0737 + 10% 余量 ≈ 17.81 GB（≤24 GB）；旁路不从基座扣减；`lora_note` 与正文同口径（含“参数本身”与“优化器状态（m/v）”）。
  - `parallel` 气泡：p=4,m=4 → 3/7≈0.4286；m=8 → 3/11≈0.2727；m=16 → 3/19≈0.1579；m=32 → 3/35≈0.0857。
  - 夹具：`plan_ok` 仅 `dp_zero3` 为 selected 且容量 16.58≤24，全部检查通过；`plan_defects` 有 10 个候选：`good_zero3` 正常通过，9 个缺陷候选各触发**一条**目标检查（容量、乘积、pp 整除、tp 整除 head、ZeRO 分片维度、缺字段、零阶段非法、未知 role、未知 strategy `moe`）；TP 中间维度缺陷单列在 `plan_defects_tp_intermediate`（`intermediate=101`、`tp=2`，只触发 `tp_intermediate_divisible`）。模型层数 36、heads 34、中间维度 11008 使各缺陷候选互不牵连；`tests/test_c07.py` 已断言每个缺陷候选只触发一条失败。

### 未验证

- `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`python main.py ...` 均未运行（工程门由调度方实跑）。
- `quarto render book/track-c` 未运行；书内 SVG 为手写静态文件，未与 `make_figures.py` 输出逐字节对照；双主题显隐未目检；Mermaid 未视觉检查。
- 全章 CJK 字数手工统计（含代码块注释与章首）：全文 8,300（硬上限 8,300），章首 419；需 `scripts/count_cjk.py` 复跑确认。
- 真实多卡、NCCL、DeepSpeed、FSDP、Megatron、GPU 环境未验证；macOS/Linux/CI 未验证；L3 链接可访问性未逐一打开核对（作者环境无网络访问权限）。

## 4. 自检（G1–G8）

| 门 | 结果 | 说明 |
|---|---|---|
| G1 结构 | 通过（自检） | 路径/H1/前置/下一章一致；9 节 + 章末块；跨章引用用 C 前缀与“基础册第 N 章” |
| G2 代码 | 未验证 | 待调度方实跑 pytest/ruff/format/compileall 与 CLI |
| G3 事实 | 部分 | 算术口径、图表 alt、论文标题已按第 1 轮意见修正；L3 链接可访问性未核对 |
| G4 教学 | 通过（自检） | 3 概念簇；L1→L2→L3；L3 标 🔴 可跳过；微批/在途激活/中间维度已补定义；无禁区词 |
| G5 一致 | 通过（自检） | 四笔主账口径统一为“参数、梯度、优化器状态（含主权重）、激活值 + 显存余量”，正文、表、练习、验收、参考思路、GLOSSARY 一致；代码/夹具/正文数字同源 |
| G6 工程 | 未验证 | 代码结构齐；CI 未接；GPU 资源表未触及 |
| G7 时效/算力 | 通过（自检） | 工具层只给入口与“写作时主流做法”；已修正 Accelerate+DeepSpeed 的 PP 表述；CPU-only 离线 |
| G8 AI 审查 | 待审 | 本记录即 review record；无幻觉测试声明（未跑如实写未跑）；第 2 轮已修正 LoRA 参数状态含参数本身、优化器状态含主权重统一、列表拆行、缺陷夹具单项化、strategy 合法值；测试预计 17 passed + 4 skipped |
