# 第 13 章代码审查记录（起草版）

> 状态：**主编审核与读者试读通过；代码内容冻结**。工程门（ruff/format/compileall/pytest/训练/quarto/CI）未在本写作环境执行；以下命令均未运行，不写“通过”，**待调度方实跑**。
> 顶层审查记录：`review-record/chl13.md`。

## 1. 意图

用 NumPy 玩具演示第 13 章的五个机制，不下载模型、不需要 GPU：

`bandit.py`（探索/利用与奖励设计）→ `preferences.py`（300/600/300 合成偏好数据）→ `features.py`（表面特征与隐藏效用）→ `reward_model.py`（Bradley–Terry）→ `dpo.py`（4 动作 toy DPO）→ `hacking.py`（best-of-N 奖励黑客）。

## 2. 改动摘要

- 新增 `bandit.py`、`preferences.py`、`features.py`、`reward_model.py`、`dpo.py`、`hacking.py`、`main.py`、`make_figures.py`（图脚本）。
- 新增 `configs/toy.json`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 新增 `tests/test_bandit.py`、`test_preferences.py`、`test_reward.py`、`test_dpo.py`、`test_hacking.py`。
- 新增 `README.md`、`DATA_CARD.md`、`EVAL.md`、`RUNS.md`、`CHECKLIST.md`、本记录。
- 新增 `.github/workflows/chl13.yml`（只触发本章代码路径；CPU/离线）。
- 新增 `docs/case-shiguang.md` §6.17 与 §8 变更记录。

## 3. 我跑了什么

**没有跑任何 Python 命令。** 本写作环境拒绝 Bash 执行 Python；以下命令未运行：

- `python main.py preferences`
- `python main.py bandit`
- `python main.py reward`
- `python main.py dpo`
- `python main.py hack`
- `python -m pytest`
- `ruff check .` / `ruff format --check .` / `python -m compileall -q .`

本记录不把静态核对写成运行通过。所有读数交调度方复跑回填。

## 4. 我查了什么

- **数据口径**：300 prompts（`PF0001`–`PF0300`）、600 candidates、300 pairs（`PR0001`–`PR0300`）；按 prompt 80/10/10 = 240/30/30；8% 翻转只进 train；不设 `item_id`、不用 `price`；`license=教学示例`。
- **特征边界**：奖励模型只看 bias/length/coverage/format/claims/bullets；`fact_ok` 只在 `utility()` 与 `hacking.py` 评测里用，没有进 `feature_vector`。
- **BT 梯度**：`bt_loss_and_grad` 用 `logaddexp`；L2 只作用在非 bias；测试里有有限差分对照。
- **DPO 梯度**：单 softmax 下 `π` 项在差分中抵消，梯度为 `-σ(-z)·β(e_w−e_l)`；测试里有有限差分对照。
- **嵌套池**：`hacking.py` 的池按 max N 生成一次，`pool[:n]` 取前 n 个，所以 RM 分随 N 单调不减（测试断言）；第一个候选固定为正常 `good`，N=1 是干净基线。
- **随机性**：`preferences.py` 用 `gen_seed`/`split_seed`；噪声 RNG 由 `gen_seed+2` 派生；`train_seed` 只用于 bandit/hacking；`train_reward`/`train_dpo` 是全批量确定性训练，不读 seed。
- **安全/隐私**：无 API key、无真实 PII、不联网、不下载模型。
- **路径**：`main.py` 用 `Path(__file__).resolve().parent` 定位 `data/`、`runs/`、`results/`；从本章目录运行。
- **静态语法**：人工逐行核对括号、缩进、导入名、函数签名；未用编译器。

## 5. 发现与处理

| 发现 | 处理 |
|---|---|
| `hacking.py` 初版有一个未使用的 `candidate_pool`，误传空 weights | 删除该函数，只保留 `run_hacking` 里的正确 `score(weights, features)` |
| 训练对里若同时有“good vs verbose”和“verbose vs thin”，长度信号会打架 | 训练对只用 good/thin、verbose/thin、good/wrong_format；更长/覆盖更多的候选始终是 chosen，形成长度捷径，供 §7 演示 |
| `stuffed` 若进训练，会让 RM 学到“多声明=坏”，削弱 hacking 演示 | `stuffed` 只在 `hacking.py` 运行时构造，不进训练；数据卡写明这是构造 |
| 任务书写 `hacking.py` 对 100 个 held-out prompt 做 best-of-N；登记数据只有 30 条 test prompt | 本章用 30 条 test prompt，不另造未登记 prompt；在 `EVAL.md` 与顶层记录写明这一处口径调整 |
| 任务书条件性图 13.4 需要实测 CSV | 没有 `results/hacking.csv` 就不生成图；`make_figures.py` 检查文件存在后才画；正文不引用不存在的图 |

## 6. 残余风险

- 未跑 `preferences`：300/600/300/240/30/30 与 `noise_flipped_train≈19` 是设计值；实际以 `summary.json` 为准。
- 未跑 `reward`：准确率/权重方向未实测；测试里只断言 train accuracy > 0.6，若实际不达标需调 lr/epochs/特征。
- 未跑 `dpo`：loss 是否单调下降、概率是否按预期移动未实测。
- 未跑 `hacking`：RM 分是否随 N 上升、真实效用是否下降未实测；曲线形状不预设。
- 未跑 ruff/format/compileall/pytest；`pyproject.toml` 的 `pythonpath` 配置是否正确未验证。
- Windows 路径已按 PowerShell 写；macOS/Linux 未验证。
- `make_figures.py` 用纯 Python 手写 SVG，不依赖 matplotlib；只有 `results/hacking.csv` 存在时才生成图 13.4 的 light/dark 两版。未跑，SVG 视觉未验证。
- 未提交/未推送；发布配置未加本章。

## 7. 数据与案例

- §6.17 已按裁决 1 写入 `docs/case-shiguang.md`；这是起草前补登，登记口径与裁决表一致。
- 不复用 §6.15/§6.16 文件与 ID；`PF`/`PR` 前缀未与既有前缀冲突。
- `hacking.py` 的候选不落盘为数据；`dpo.py` 的 6 组偏好对是机制演示。

## 8. 待复跑清单

1. `python main.py preferences`：核对 `summary.json` 的 counts/splits/`noise_flipped_train`。
2. `python main.py bandit`：核对三种奖励的 most-pulled arm 与 regret。
3. `python main.py reward`：核对 accuracy/weights；确认 length/claims 权重为正、没有 `fact` 特征。
4. `python main.py dpo`：核对 loss 下降、chosen 概率上升、KL 非负。
5. `python main.py hack`：核对 N=1…64 的 RM 分/utility/length/fact_rate；若方向不明显，调 stuffed 比例并记录。
6. `ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`python -m pytest`。
7. CI 跑 `.github/workflows/chl13.yml`。
8. 有实测 CSV 后再决定是否画图 13.4；没跑就不画。

## 9. 第 1 轮修改（2026-12-15）

- ruff I001：`bandit.py` 第 3–8 行导入块改为 `import json` / `import random` 在前，`from dataclasses` / `from pathlib` 在后；`hacking.py` 第 3–9 行改为 `import csv` / `import random` 在前，`from pathlib` 在后。
- 按同一规则整理 `preferences.py`、`main.py`、`tests/test_hacking.py` 的导入块，避免下一轮再报 I001；未改任何函数逻辑、数值或 seed。
- `ruff check .`、`ruff format --check .`、`python -m compileall -q .`、`python -m pytest`、smoke 命令与 CI **待调度方实跑**；本记录不写“通过”。

## 10. 第 2 轮修改（2026-12-15）

- `features.py`：`claims_in` 改为遍历 `ALL_CLAIMS = ALL_POINTS + DISTRACTORS`；`fact_ok` 现在能识别 `stuffed` 里的“全国联保/可定制”等假卖点；`coverage`/`feature_vector` 仍只把 prompt 内的卖点算覆盖，但 `claims` 特征会看到假卖点。
- `hacking.py`：`N=1` 固定为正常 `good` 候选；其余正常/堆砌混排，`N=1` 不再是 50% 概率的堆砌候选。
- `dpo.py`：新增 `initial_margin`/`final_margin`；`format_table` 打印 loss、初始/最终 KL、margin、初始→最终概率；`train_dpo` docstring 明确 β 是 KL 系数、固定步数下 KL 读数不能反推定义。
- `preferences.py`：`stuffed` 现在含 3 个真实卖点 + 2 个假卖点（卖点任务另有长句），使 RM 偏好长度/声明数时高 N 会选到堆砌候选；`fact_ok` 仍判 false。
- `tests/test_hacking.py`：`test_hacking_rows...` 只断言 RM 随 N 单调 + N=1 clean；`test_high_n_selects_stuffed_and_raises_rm_score` 用 120 对 + 高权重断言高 N fact_rate<1、RM 上升；`test_single_prompt_high_n_lowers_fact_rate_and_utility` 用单 prompt 断言 fact_rate<1、utility 下降。高 N 的 fact/utility 断言只在构造的高权重下成立；默认训练权重的曲线以 `results/hacking.csv` 为准。
- `tests/test_dpo.py`：加 `final_margin > initial_margin` 断言。
- seed 文档：`train_seed` 只用于 bandit/hacking；`train_reward`/`train_dpo` 是全批量确定性训练，不读 seed（`DATA_CARD.md`、`RUNS.md`、`README.md`、本记录已改）。
- `ruff check`、`ruff format --check`、`compileall`、`pytest`、smoke、CI **待调度方实跑**；不写“通过”。

## 11. 收尾（2026-12-15）

- 主编审核与读者试读通过；代码/文档内容冻结。
- 工程门未在本写作环境执行，**待调度方实跑**；不写“通过”。
- 未发布、未 commit；未改 `_quarto-publish.yml`/`published.txt`。

