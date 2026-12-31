# C9 数据配比与继续预训练：配比、课程计划、toy CPT 机制演示与长上下文算账

> **数据声明**：本目录 `fixtures/` 中的配比规格、语料文本、CPT 配置与长上下文配置全部是**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**。`mix` 的 token/有效轮次、`cpt` 的 before/after/forgetting_delta 均由夹具文本实算，不是真实语料或真实模型读数；`longctx` 全部为**纸面估算**（`estimated: true`），系数写在 `assumptions`，不是任何模型的实测显存或训练时间。`cpt` 是 **toy 计数模型**（`model_kind: "toy_counting_model"`、`not_transformer: true`），只做机制演示，不是 transformer，不是真实模型效果。本目录不联网、不调用 GPU、不调用外部模型、不需要 API key；**不读取、不生成、不修改任何已登记的继续预训练与对齐实验包清单**。

本目录是方向 C 第 9 章（C9）《数据配比与继续预训练》的参考实现：纯 Python 3.12 标准库，CPU-only、离线，开发依赖 `pytest`、`ruff`。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c09
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。运行命令（`mix`/`cpt`/`longctx`/`check`/`figures`）只用标准库，不需要安装开发依赖；`pytest`/`ruff` 是 L2 工程门的开发依赖，首次安装需要联网一次，离线环境可跳过测试、`ruff`、只跑运行命令并标“未运行”。

## 2. 命令链与预期输出

在本目录（`code/shiguang/track-c/c09`）执行。**所有参数必须显式传入，没有默认值**：`mix` 要 `--tokens/--temperature/--max-epochs/--seed`；`cpt` 配置要 `replay_ratio/steps/decay/seed`；缺参或非法退 2 并在 stderr 打印 `error:`。

```powershell
python main.py mix --spec fixtures/mix_ok.json --tokens 1000000 --temperature 0.5 --max-epochs 1.0 --seed 7
python main.py mix --spec fixtures/mix_bad.json --tokens 1000000 --temperature 0.5 --max-epochs 1.0 --seed 7
python main.py cpt --config fixtures/cpt_config.json --corpus fixtures/domains.jsonl
python main.py cpt --config fixtures/cpt_config_replay.json --corpus fixtures/domains.jsonl
python main.py longctx --config fixtures/longctx_ok.json
python main.py longctx --config fixtures/longctx_bad.json
python main.py check
python -m pytest -q
```

预期行为（数值以本机实际输出为准，正文不预填）：

| 命令 | 夹具 | 预期 `status` | 退出码 | 看什么 |
|---|---|---|---|---|
| `mix --spec fixtures/mix_ok.json ...` | `mix_ok.json` | `ok` | 0 | 归一化权重、`temperature_weight` 和约 1、各领域 `expected_tokens` 为各阶段按 `share` 汇总值、`effective_epochs`、两阶段 `tokens` 合计约 1,000,000、`assumptions`/`unverified` |
| `mix --spec fixtures/mix_bad.json ...` | `mix_bad.json` | `fail` | 1 | `failed` 含 `weights_not_normalized`、`stage_shares_not_normalized`、`oversampling:domain_c`；只修阶段份额仍会 fail（其余三项仍在，含新触发的 `stage_weights_align_domains`） |
| `mix` 缺 `--temperature` 等 | — | — | 2 | stderr `error:` |
| `cpt --config fixtures/cpt_config.json --corpus fixtures/domains.jsonl` | 无回放配置 | `ok` | 0 | `model_kind="toy_counting_model"`、`not_transformer=true`、`before/after/delta/forgetting_delta` 均由夹具实算；`target_improved=true`、`probe_degraded=true` |
| `cpt --config fixtures/cpt_config_replay.json --corpus fixtures/domains.jsonl` | 回放 0.5 配置 | `ok` | 0 | 同 seed 可复现；`forgetting_delta` 小于无回放配置（回放缓解机制）；具体数值按本机复读数回填 |
| `cpt --config fixtures/cpt_config_bad.json ...` | `cpt_config_bad.json` | — | 2 | 缺 `decay`、`replay_ratio=1.5` 越界，stderr `error:` |
| `longctx --config fixtures/longctx_ok.json` | `longctx_ok.json` | `ok` | 0 | `estimated=true`、`selected.method="rope_scaling"`、`compare` 的 `pi_scale`/`linear_factor`/`ntk_theta`、`attention_pairs.ratio`（32k 对 4k 约为 64 左右）、`est_kv_memory_gb`、`buckets` 守恒 |
| `longctx --config fixtures/longctx_bad.json` | `longctx_bad.json` | `fail` | 1 | `failed` 含 `target_not_longer_than_train`、`buckets_not_conserved`、`long_share_exceeds_max` |
| `longctx` 缺 `--config` | — | — | 2 | stderr `error:` |
| `check` | 内置断言 | — | 0 | `check: ok（4 组断言通过）`（含 `stage_weights_align_domains` 与重叠语料断言） |

**统一状态与退出码**：JSON 到 stdout；子命令 `status` 取 `ok` / `fail`（本章无 `skip` 分支，不使用 `ok_with_skip`/`skip`）。子检查为 `failed` 列表与 `warnings` 列表。退出码：`ok` → 0；`fail` → 1；参数/输入/夹具结构错误 → 2（stderr 打印 `error:`）。**`fail` 不是通过**；报告里不得把 `fail` 项写成 `pass`。

**关键字段口径**：

- `mix`：阶段行的 `temperature_weight` 是阶段内温度采样结果（归一化权重取 `temperature` 次幂后归一化，`temperature=1` 为线性权重）；`domains` 行的 `temperature_weight` 是各阶段按 `share` 汇总后的分布占比（`expected_tokens / tokens`），不等于对 `domains` 原始权重单次温度采样的结果。各领域 `expected_tokens` 由各阶段按 `share` 汇总（各阶段该领域 `token × 阶段温度权重` 相加），`effective_epochs = 汇总 expected_tokens / unique_tokens`；`oversampling:<domain>` 出现在 `failed` 表示该领域汇总有效轮次超过 `--max-epochs`；阶段 `tokens = tokens × share`，阶段 `share` 之和必须为 1；`domains` 权重是总览，必须等于各阶段按 `share` 汇总后的权重，否则 `failed` 含 `stage_weights_align_domains`（`assumptions` 里写明汇总口径）；`seeded_draw_check` 是固定 seed 的 1000 次抽样核对，不是训练结果。
- `cpt`：`model_kind: "toy_counting_model"`、`not_transformer: true`；`before`/`after` 为目标领域 held-out 与通用探针 held-out 的平均 toy loss；`forgetting_delta = after.probe_loss − before.probe_loss`（正值表示通用探针 loss 变差）。`probe_heldout` 与 `general`/`target_train` 逐字不重叠，`cpt.load_corpus` 检测到训练/回放文本与 held-out 文本重叠会直接抛 `ValueError`（CLI 退 2）；夹具 `domains_overlap.jsonl` 是重叠负例。`cpt_config.json` 只含 `replay_ratio`/`steps`/`decay`/`seed` 四项；其中 `decay` 是每步对已有计数乘的衰减系数（模拟旧知识被覆盖），不是学习率衰减。字段全部由夹具文本实算，配置里只有参数、没有预置结果数字。
- `longctx`：`estimated: true`；`attention_pairs` 是因果注意力对数 `layers × heads × T × (T+1) / 2`；`est_kv_memory_gb` 是 KV 量级估算；`selected` 给所选位置方法参数，`compare` 给 PI / linear / NTK-aware 同条件对照；`packing` 只记录开关与最大截断比例。

## 3. 夹具声明

`fixtures/` 是**测试夹具，不是数据集；不用于业务读数；不进入案例圣经**：

- `mix_ok.json`：4 个领域（`general` 0.55 / `domain_a` 0.246 / `domain_b` 0.116 / `domain_c` 0.088）权重和 1.0，正好等于两阶段（`main` 0.8 / `anneal` 0.2）按 `share` 汇总后的权重；阶段份额和 1.0；`unique_tokens` 为构造值；
- `mix_bad.json`：权重和 0.95、阶段份额和 0.9、`domain_c` 的唯一 token 只有 500，汇总有效轮次远超 `--max-epochs` 触发过采样；
- `domains.jsonl`：10 条构造文本，`role` 取 `general`（3 条）、`target_train`（3 条）、`target_heldout`（2 条）、`probe_heldout`（2 条）；`probe_heldout` 与 `general`/`target_train` 逐字不重叠（`cpt.load_corpus` 会检查）；ID 用泛化前缀（`G`/`T`/`TH`/`PH`），无真实文本、无真实商品/用户数据；
- `domains_overlap.jsonl`：重叠负例夹具（`probe_heldout` 与 `general` 文本相同），用于验证 `cpt.load_corpus` 抛 `ValueError`、CLI 退 2；
- `cpt_config.json`：无回放（`replay_ratio=0.0`、`steps=30`、`decay=0.9`、`seed=7`）；`cpt_config_replay.json`：回放 0.5、其余相同；`cpt_config_bad.json`：缺 `decay`、`replay_ratio=1.5`；
- `longctx_ok.json`：`train_len=4096` → `target_len=32768`、`head_dim=64`、`rope_theta=10000`、`ntk_aware`、`factor=8.0`、32 层/32 头/2 字节、分桶 0.5/0.3/0.2、长文档上限 0.3；
- `longctx_bad.json`：目标长度小于训练长度、分桶和 1.2、长文档占比 0.5 超上限。

ID 用泛化前缀，无真实个人信息、无真实许可证文本。改夹具做演练请先复制到 `out/` 副本（`out/` 已在 `.gitignore` 忽略），不要改 `fixtures/` 源。

## 4. 模块分工

| 文件 | 作用 |
|---|---|
| `mixture.py` | 权重归一化、温度采样、token 预算分配、有效轮次与过采样检查、阶段配比校验、固定 seed 抽样核对 |
| `cpt.py` | toy 计数模型（字符 bigram 计数 + 显式衰减 + 回放比例）与 before/after 评估；`model_kind`/`not_transformer` 字段 |
| `longctx.py` | PI / RoPE scaling 参数对比、O(T²) 注意力对数与 KV 量级估算、长度分桶与打包/截断检查（全部 `estimated`） |
| `main.py` | CLI 与统一退出码（`ok`→0，`fail`→1，参数/结构错误→2 且 stderr 打 `error:`） |
| `make_figures.py` | 生成 `book/track-c/assets/images/c09/` 下 2 对浅/深 SVG（纯字符串模板，不依赖 matplotlib） |
| `practice.py` | 4 个 TODO 练习，未实现时 pytest 自动 skip（不是环境问题） |
| `tests/test_c09.py` | 软件测试：子命令正常/缺陷分支、温度/有效轮次、toy 模拟可复现与回放缓解、长上下文缩放与缺陷、CLI 退出码 0/1/2、练习断言 skip |

## 5. 边界

- `cpt` 不是 transformer、不是真实模型训练；`before`/`after`/`forgetting_delta` 只反映夹具文本与 toy 计数机制，不是任何真实语料或模型的读数。
- `longctx` 全部是纸面估算，不训练模型、不实现完整 RoPE 矩阵、不跑 FlashAttention/NTK-aware/YaRN。
- 本章 C9 全程不占 GPU、不访问服务器；无 GPU/API key/Docker/云账号也能完成全部 L1/L2。
- 不读取、不生成、不修改任何已登记的继续预训练与对齐实验包清单；真实多卡 CPT 与真实长上下文训练只作 L3 地图并标“未验证”。
- 软件测试（`pytest`/`check`）验证程序行为，不是模型评测，不是真实语料或模型效果结论。
