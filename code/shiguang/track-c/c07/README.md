# C7 分布式训练基础参考实现

## 1. 这是什么

`code/shiguang/track-c/c07/` 是方向 C 第 7 章（C7）《分布式训练基础》的参考实现：用纯 Python 标准库做纸面显存账（参数 + 梯度 + 优化器状态 + 激活粗估 + 余量）、并行切分结构校验（DP/TP/PP/ZeRO 的乘积、整除、全局批与流水线气泡）与策略计划夹具检查。

- `model_config.py`：模型配置数据类与校验（`trainable_ratio` 必须显式给出，代码不设隐含默认值；含 `intermediate` 中间维度供 TP 整除检查）。
- `ledger.py`：训练显存账：16 B/参数拆解（参数 2 + 梯度 2 + 主权重 4 + m 4 + v 4）、ZeRO-1/2/3 分片、7B 算例、LoRA 纸面账（基座为完整 7B，按推理精度占位 14.0 GB；旁路 1% 额外计入 1.12 GB，不从基座扣减；两者分列）。
- `parallel_math.py`：`dp × tp × pp = 卡数`、层数/头数/中间维度整除、全局批、理想流水线气泡 `(p-1)/(p-1+m)`、通信方向备注。
- `plan_check.py`：策略计划夹具校验（正常/缺陷：含未知 strategy、TP 不整除中间维度、缺字段、容量超预算等）与候选策略扫描。夹具候选字段 `strategy` 的合法取值为 `dp`/`zero`/`tp`/`pp`/`3d`；`strategy_valid` 检查它是否在这个集合里。`fixtures/plan_defects.json` 中每个缺陷候选只触发一条目标检查；TP 中间维度缺陷单独放在 `fixtures/plan_defects_tp_intermediate.json`（`intermediate=101`、`tp=2`）。
- `main.py`：CLI：`ledger` / `parallel` / `compare` / `plan` / `check` / `figures`。
- `make_figures.py`：纯 Python 生成 2 对浅/深 SVG（`fig-c07-1-memory-ledger`、`fig-c07-2-parallel-split`）；仓库内写入 `book/track-c/assets/images/c07/`，离开仓库写入 `exports/`。
- `practice.py`：4 个 TODO；`tests/test_practice.py` 默认逐条 skip。

本章只用 Python 3.12 标准库；不导入 PyTorch/DeepSpeed/Accelerate/NumPy/matplotlib；不训练、不调用 GPU、不联网、不需要 API key。

## 2. 数据与口径

| 项 | 设定 |
|---|---|
| 7B 配置 | `configs/7b_bf16_adam.json`：`total_params=7e9`、`layers=32`、`hidden=4096`、`intermediate=11008`、`heads=32`、`bf16`、`adam`、`micro_batch=1`、`seq_len=2048`、`activation_factor=2.0`、`headroom_ratio=0.1`、`trainable=full`、`trainable_ratio=1.0` |
| 口径说明 | 参数量以显式 `total_params=7e9` 为准；32 层 / hidden 4096 / intermediate 11008 / heads 32 只服务 TP/PP 整除示例与激活粗估量级，结构尺寸与 7B 取整的对应是教学构造 |
| 单参数字节 | bf16/fp16 + Adam：参数 2 + 梯度 2 + 主权重 4 + m 4 + v 4 = 16 B；fp32 + Adam：4 + 4 + 0 + 4 + 4 = 16 B；bf16 + SGD momentum：12 B；bf16 + SGD：8 B（参数 2 + 梯度 2 + 主权重 4） |
| 7B 模型状态 | 7e9 × 16 B / 1e9 = 112 GB（十进制 GB；112 GB ≈ 104 GiB） |
| ZeRO 7B、8 卡 | ZeRO-1：28 + 84/8 = 38.5 GB；ZeRO-2：14 + (14+84)/8 = 26.25 GB；ZeRO-3：112/8 = 14 GB |
| 激活粗估 | `micro_batch × seq_len × hidden × layers × param_bytes × activation_factor` = 1 × 2048 × 4096 × 32 × 2 × 2 / 1e9 ≈ 1.0737 GB；不含碎片、通信缓冲、seq² 注意力项、workspace |
| 余量 | `(模型状态 + 激活粗估) × headroom_ratio`；7B 单卡合计 ≈ 112 + 1.0737 + 11.31 ≈ 124.38 GB |
| 8×24 GB 候选 | 模型状态：DP/ZeRO-0 112 GB、ZeRO-1 38.5 GB、ZeRO-2 26.25 GB、ZeRO-3 14 GB、TP=8 14 GB、PP2+ZeRO-2 19.25 GB、PP4+ZeRO-2 15.75 GB；加激活粗估 1.0737 GB 与 10% 余量后，ZeRO-3/TP=8/PP2+ZeRO-2/PP4+ZeRO-2 过线，DP/ZeRO-1/ZeRO-2 不过线 |
| LoRA 纸面账 | `configs/7b_lora.json`：`trainable_ratio=0.01`（显式示例值，是额外旁路参数相对基座的比例，不从基座扣减）；基座仍是完整 7B，7e9 × 2 B = 14.0 GB；可训练状态 70e6 × 16 B = 1.12 GB；模型状态 15.12 GB；+ 激活 1.07 + 余量 1.62 ≈ 17.81 GB（≤ 24 GB） |

口径要点：

- 所有配置、夹具与算例都是构造教学示例，不是某个真实模型/集群的实测；不引用案例圣经行数/切分/读数，不新增数据卡。
- `fixtures/` 全部标注“测试夹具，不是数据集；不用于业务读数；不进入案例圣经”。
- LoRA 只做纸面算账（基座权重按推理精度占位、不随 ZeRO 分片），不写 LoRA 实现（实现归基础册第 48 章，方法选择与成本归 C10）。

## 3. 环境要求

- Python 3.12；Windows PowerShell 为主（bash 命令同）。
- 只用标准库；开发依赖 `pytest==9.0.3`、`ruff==0.14.0`（与 C1–C6 对齐）。
- 普通 CPU 笔记本即可；无 GPU、无 API key、无网络。

## 4. 安装

```powershell
cd <练习目录>\c07
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

```bash
cd <练习目录>/c07
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## 5. 运行

```powershell
python main.py ledger --config configs/7b_bf16_adam.json
python main.py ledger --config configs/7b_bf16_adam.json --zero 1 --gpus 8
python main.py ledger --config configs/7b_bf16_adam.json --zero 2 --gpus 8
python main.py ledger --config configs/7b_bf16_adam.json --zero 3 --gpus 8
python main.py ledger --config configs/7b_lora.json --trainable lora
python main.py parallel --gpus 8 --dp 4 --pp 2 --layers 32 --heads 32
python main.py compare --config configs/7b_bf16_adam.json --gpus 8 --card-gb 24
python main.py plan --fixture fixtures/plan_ok.json
python main.py plan --fixture fixtures/plan_defects.json
python main.py plan --fixture fixtures/plan_defects_tp_intermediate.json
python main.py figures
python main.py check
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

预期关键输出（按十进制 GB 取整）：

```text
$ python main.py ledger --config configs/7b_bf16_adam.json
  "model_state_gb": 112.0
  "gib_hint": {"model_state_gib": 104.31, ...}
  "assumptions": {...}

$ python main.py compare --config configs/7b_bf16_adam.json --gpus 8 --card-gb 24
（摘要，实际输出为表格列：name/dp/tp/pp/zero/model_state/act/total/fits）
dp_zero0 112.00 False；dp_zero1 38.50 False；dp_zero2 26.25 False；
dp_zero3 14.00 True；tp8 14.00 True；pp2_zero2 19.25 True；pp4_zero2 15.75 True

$ python main.py plan --fixture fixtures/plan_ok.json
plan: plan_ok (constructed fixture, not a dataset)  status=ok

$ python main.py plan --fixture fixtures/plan_defects.json
plan: plan_defects (constructed fixture, not a dataset)  status=fail
（退出码 1；每个缺陷候选只触发一条目标检查：容量超预算、卡数乘积不符、pp 整除失败、tp 整除 head 失败、ZeRO 分片维度不是 DP 组、缺字段、零阶段非法、未知 strategy、未知 role）

$ python main.py plan --fixture fixtures/plan_defects_tp_intermediate.json
plan: plan_defects_tp_intermediate (constructed fixture, not a dataset)  status=fail
（退出码 1；只触发 c_bad_tp_intermediate:tp_intermediate_divisible，因 intermediate=101 不能被 tp=2 整除）

$ python main.py check
check ok
```

退出码约定：`plan` 0 仅当 `status=ok`；`fail` 退 1；参数/夹具结构错误退 2；`parallel` 结构约束不满足退 1，输入错误退 2；`ledger`/`compare` 输入错误退 2。

`figures` 在仓库内运行时写入 `book/track-c/assets/images/c07/`（4 个 SVG，浅/深各两对）；离开仓库运行时写入 `exports/`（不进 Git）。

## 6. 练习

`practice.py` 有 4 个 TODO：`model_state_gb`、`activation_gb`、`global_batch_size`、`bubble`。`tests/test_practice.py` 通过 `_check(fn)` 捕获 `NotImplementedError` 自动 `pytest.skip`；填完一个函数直接跑 `pytest`，对应测试会从 `s` 变成 `.`。

## 7. 边界

- 不训练模型、不写分布式训练代码（C11）、不写 LoRA 实现（C10）、不写推理引擎（C12）。
- 不调用真实 GPU/NCCL/DeepSpeed/FSDP/Megatron；这些只在 L3 地图并标“未验证”。
- 纸面显存估算不等于实测峰值；不含碎片、通信缓冲、seq² 注意力与 workspace。
- macOS/Linux/CI 未验证；无 GPU 环境；无“学完就能就业”的承诺。
