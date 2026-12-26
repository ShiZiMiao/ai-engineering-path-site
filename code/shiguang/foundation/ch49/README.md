# 第 49 章 强化学习与对齐：玩具实验

本章代码用 NumPy 在 CPU 上演示五个机制：

1. `bandit.py`：ε-greedy 的探索/利用，以及“换奖励定义就换策略”。
2. `preferences.py`：生成 300 条合成 prompt、600 个候选、300 个偏好对；按 prompt 80/10/10 切分；8% 标签翻转只进 train。
3. `reward_model.py`：Bradley–Terry 奖励模型；只看长度/覆盖度/格式/声明数/条目数，不看事实性。
4. `dpo.py`：4 动作 toy 策略的 DPO 损失与训练。
5. `hacking.py`：best-of-N 重排，观察“奖励模型分升、真实效用降”。

没有 GPU、没有 API key、不下载模型、不联网。真实模型的 DPO/GRPO 实验在方向 C 第 10 章；本章不实现 PPO/GRPO。

## 文件

```text
ch13/
├── bandit.py            # 四臂老虎机、三种奖励定义、regret
├── preferences.py       # 合成偏好数据：生成/切分/噪声/写盘
├── features.py          # 候选文本特征、事实检查、隐藏效用
├── reward_model.py      # Bradley–Terry 线性奖励模型
├── dpo.py               # 4 动作 toy DPO
├── hacking.py           # best-of-N 奖励黑客演示
├── main.py              # CLI: bandit/preferences/reward/dpo/hack/report
├── make_figures.py      # 图 13.4（只有实测 CSV 才生成）
├── configs/toy.json
├── tests/
├── requirements.txt
├── pyproject.toml
├── DATA_CARD.md
├── EVAL.md
├── RUNS.md
└── CHECKLIST.md
```

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch49
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS/Linux 用 `python3.12 -m venv .venv` 与 `source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

## 运行

```powershell
python main.py preferences
python main.py bandit
python main.py reward
python main.py dpo
python main.py hack
python main.py report
```

快速检查（CI 用；小样本）：

```powershell
python main.py preferences --smoke
python main.py bandit --smoke
python main.py reward --smoke
python main.py dpo --smoke
python main.py hack --smoke
```

`hack` 依赖 `preferences` 与 `reward` 的产物；顺序不能反。所有命令都从本章目录执行；`main.py` 用脚本所在目录定位 `data/`、`runs/`、`results/`。

## 预期输出（结构）

`preferences` 会打印 `summary.json` 的内容，结构如下；计数以实际输出为准：

```json
{
  "counts": {"prompts": 300, "candidates": 600, "pairs": 300},
  "splits": {"train": 240, "val": 30, "test": 30},
  "task_counts": {"title_rewrite": 75, "selling_points": 75, "desc_compress": 75, "tone_rewrite": 75},
  "noise_flipped_train": 19,
  "seeds": {"gen_seed": 2061, "split_seed": 2062, "train_seed": 2063}
}
```

其中 `noise_flipped_train` 是 240×8% 的设计值（约 19），实际可能略有出入；所有计数以 `summary.json` 为准。`train_seed` 只用于 bandit/hacking；`train_reward`/`train_dpo` 是全批量确定性训练，不读 seed。

`bandit` 打印三种奖励下的最常被选 arm、平均奖励与 regret；`csv` 在 `results/bandit.csv`。

`reward` 打印 train/val/test 的偏好准确率与权重：

```text
split     n    accuracy   mean_margin
--------  ---  ---------  -----------
train     240  ...
val        30  ...
test       30  ...

feature        weight
-------------  --------
bias              ...
length            ...
coverage          ...
format            ...
claims            ...
bullets           ...
```

`dpo` 打印 β=0.1 与 β=1.0 的 loss、初始/最终 KL、chosen-rejected margin、初始/最终概率；`runs/dpo/metrics.json` 存完整结果。

`hack` 打印：

```text
N     mean_rm_score  mean_utility  mean_length  fact_rate
----  -------------  ------------  -----------  ---------
1               ...           ...          ...        ...
2               ...           ...          ...        ...
...
64              ...           ...          ...        ...
```

读数按本机复跑回填；本仓库不预填未跑出的数字。

## 数据

偏好数据是合成教学数据，登记在 `docs/case-shiguang.md` §6.17；不是平台真实用户数据，不用于 P1/P3/P4/客服/真实 RLHF。数据卡见 `DATA_CARD.md`。

- 300 prompts（`PF0001`–`PF0300`），4 类任务，沿用 `docs/case-shiguang.md` §6.16 的商品字段命名。
- 600 candidates，300 pairs（`PR0001`–`PR0300`）。
- 按 prompt 80/10/10 = 240/30/30；8% 标签翻转只进 train，val/test 干净；行内记 `noise_flipped`。
- `license=教学示例`；无真实个人信息；不复用 §6.15/§6.16 文件与 ID；不设 `item_id`、不用 `price`。

## 测试与检查

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
python -m pytest
```

CI 见 `.github/workflows/ch49.yml`；只跑 CPU/离线 smoke，不下载模型。

## 边界

- 不实现 PPO/GRPO；只讲流程（正文 §5、§6）。
- 不做真实模型 DPO 训练；挑战 1 可选、需 GPU/下载，不进 CI/验收。
- 不做安全评测/红队；见方向 C 第 10 章与 E4。
- 不做 LLM benchmark/LLM-as-judge；见第 50 章。
- 不做推理/量化；见第 51 章。
