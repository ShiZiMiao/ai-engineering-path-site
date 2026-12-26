# 第 52 章 推理模型与测试时计算：实验代码

本章代码在普通 CPU 上用标准库演示四件事：

1. `tasks.py`：48 道合成定价多步题（1/3/5 步），用于 CoT、投票与验证器实验。
2. `reasoner.py`：构造“模型”的 direct / CoT 两种答法；参数是教学设定，不是真实模型。
3. `voting.py` 与 `verifier.py`：答案归一化、自洽性投票、oracle 规则验证器、噪声验证器。
4. `budget.py`：不同策略的 token 倍数与示例成本算术（复用第 51 章公式）。

全部离线，不需要 GPU、API key 或模型下载。代码与测试只用标准库 + pytest/ruff；仅 `scripts/plot_ch16.py` 生成图 16.2 时需要 matplotlib，另装 `requirements-plot.txt`（L1/L2 不依赖）。所有读数都是**构造模拟**，不是真实模型能力证据。

## 文件

```text
ch16/
├── tasks.py          # 48 道演示题，seed=1601
├── reasoner.py       # direct / CoT 构造模拟
├── voting.py         # 归一化、majority、pass@k/maj@k
├── verifier.py       # RuleVerifier（oracle）、StepVerifier、NoisyVerifier
├── budget.py         # token 与成本算术
├── main.py           # data/cot/sc/verify/budget/sweep/all
├── configs/reason.json
├── configs/cost.example.json
├── tests/
├── requirements.txt
├── requirements-plot.txt  # 仅图脚本需要 matplotlib
├── pyproject.toml
├── TESTTIME.md       # 实验协议
├── DATA_CARD.md      # 题池数据卡
├── RUNS.md           # 运行记录（2026-12-15 退出码 0）
├── CHECKLIST.md
└── review-record.md
```

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch52
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 运行

```powershell
python main.py data
python main.py cot
python main.py sc --n 1,2,4,8,16
python main.py verify --n 8 --difficulty hard
python main.py budget
python main.py sweep
python main.py all --smoke
```

一次跑完离线部分（smoke 用小 N）：

```powershell
python main.py all --smoke
```

预期输出是 CSV 风格的表头与行，例如 `sc`：

```text
difficulty,n,pass,maj,total
all,1,0.xxx,0.xxx,48
```

表 16.4/16.5 的读数见正文；全量结果在 `results/*.csv`，`all --smoke` 在 `results/smoke/`，状态见 `RUNS.md`。

## 读法

- `direct`：一次生成给答案，token 固定 88。
- `cot`：按题面步骤逐段写，token 随步数增加。
- `sc`：同一题采样 N 条 CoT，对最终答案投票。
- `verify`：比较 pass@N、maj@N、oracle 规则验证器与噪声验证器。
- `budget`：把 token 倍数换成示例价格下的钱；不是报价。

`RuleVerifier` 是 oracle/上界：它能重算答案，直接用它就不需要模型；不要把它当可部署方案。`NoisyVerifier` 是现实玩具，参数是示例。

## 边界

- 48 道题是合成教学题，不是平台数据，不用于 P1/P3/P4/客服。
- 模拟器参数是设定的，不是拟合的；不划 train/test。
- 不写模型名、版本、价格或榜单。
- L3 真实模型观察只复用第 51 章已拉取的 tag，记录输出/token/对错，不报准确率、不作效果证据、不进 CI。
