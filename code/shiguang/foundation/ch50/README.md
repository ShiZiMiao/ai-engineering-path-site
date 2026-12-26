# 第 50 章 评测大模型：评测协议与可信度实验

本章代码在 CPU 上用纯 Python + NumPy 演示六件事：

1. `evaldata.py`：生成 240 条合成商品文案评测题、480 条构造输出、240 条偏好与 40 条双标。
2. `checks.py`：格式合规、事实一致、长度、要点覆盖四项检查，以及固定权重的 overall。
3. `judge.py`：一个只看格式/长度/卖点数的 `stub_judge`，用来演示位置/长度/格式偏差；**不是真实模型**。
4. `contamination.py`：向合成训练池注入评测题，用精确子串 + 字符 5-gram 检测，比较去污染前后分数。
5. `metrics.py`：Wilson 区间、配对差值区间、Cohen's kappa。
6. `regression.py`：v1/v2 的模型能力回归评测与护栏否决。

没有 GPU、没有 API key、不下载模型、不联网。真实 judge/benchmark 实验在 L3 挑战里可选；本章 L1/L2 不依赖它们。

## 文件

```text
ch14/
├── evaldata.py          # 240 条评测题 + 480 条构造输出 + 240 条偏好 + 40 条双标
├── systems.py           # v1/v2 确定性生成器 + memorizer 桩
├── checks.py            # format/fact/length/coverage + pass_all + overall
├── metrics.py           # 通过率、Wilson、配对差值、Cohen's kappa
├── judge.py             # stub judge、一致性、顺序翻转
├── contamination.py     # 训练池注入、检测、分数对比
├── regression.py        # v1/v2 回归与护栏决策
├── main.py              # CLI
├── make_figures.py      # 可选 CI 宽度图；正文用表 14.8，不引用此图
├── configs/eval.json
├── tests/
├── requirements.txt
├── pyproject.toml
├── .env.example         # 仅 L3 使用
├── DATA_CARD.md
├── EVAL.md
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch50
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 运行

```powershell
python main.py data
python main.py eval
python main.py judge
python main.py contaminate
python main.py ci
python main.py regress
```

一次跑完：

```powershell
python main.py all
```

CI/快速检查：

```powershell
python main.py all --smoke
```

## 预期输出

`data` 打印 `summary.json` 的计数（设计值 240/480/240/40；以实际输出为准）。其余命令打印表头与读数：

```text
system  n    format  fact   length  coverage  overall  pass_all
v1      ...  ...     ...    ...     ...       ...      ...
v2      ...  ...     ...    ...     ...       ...      ...
```

正文表 14.3/14.8 是生成器设计值，表 14.7 是主编复算值（命令记录待补），表 14.5/14.9 是 6 条构造示例；全量读数按 `python main.py all` 复跑核对，不写猜测值。

## 说明

- 所有数据是合成教学数据；480 条 outputs 是模板生成器的构造输出，不是任何真实模型的推理结果。
- `judge.py` 是构造桩，偏差是设计出来的，不是实测某个真实 judge。
- 不用于平台真实数据、P1/P3/P4、客服、生产文案或对外跑分。
- L3 挑战 1 用真实 API 时，复制 `.env.example` 为 `.env`，填入你自己的 key；不要把 `.env` 提交到仓库。
