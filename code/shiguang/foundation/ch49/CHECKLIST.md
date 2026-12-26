# 第 49 章代码检查清单

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：文件已落地；工程门未在本写作环境执行。`[x]` 表示静态核对/文件存在，`[ ]` 表示待复跑或未验证。

## 1. 路径与结构

- [x] 代码目录 `code/shiguang/foundation/ch49/`，没有写到别的册。
- [x] 正文路径 `book/foundation-lower/13-rl-alignment.qmd`。
- [x] H1 `# 第 13 章 强化学习与对齐 {.unnumbered}`。
- [x] 图片路径 `book/assets/images/ch49/`，正文用 `../assets/images/ch49/...`。
- [x] 依赖只列 numpy/pytest/ruff；未引入 torch/transformers/trl。
- [x] `configs/toy.json` 含三个 seed 与全部实验参数。
- [x] `.gitignore` 覆盖 `data/`、`runs/`、`results/`、缓存与 venv。

## 2. 数据

- [x] `preferences.py` 生成 300 prompts / 600 candidates / 300 pairs（设计值）。
- [x] `PF0001`–`PF0300`、`PR0001`–`PR0300`；不设 `item_id`、不用 `price`。
- [x] 按 prompt 80/10/10 = 240/30/30；同一 prompt 不跨 split。
- [x] 8% 标签翻转只进 train；`noise_flipped` 只对 train 可能为 true。
- [x] `license=教学示例`；无真实 PII；不复用 §6.15/§6.16 文件与 ID。
- [x] `DATA_CARD.md` 写“教学示例（合成数据，非真实用户）”，不写“待确认”。
- [x] `docs/case-shiguang.md` §6.17 已登记，§8 变更记录已加一行。

## 3. 奖励模型

- [x] 特征只含 bias/length/coverage/format/claims/bullets；不含 `fact_ok`。
- [x] BT loss 用 `logaddexp`，避免 `exp` 溢出。
- [x] 全批量梯度下降；L2 只作用在非 bias 权重。
- [x] 输出 train/val/test accuracy、mean margin、权重。
- [ ] `train/val/test` 读数已复跑回填（未验证）。

## 4. DPO

- [x] 4 动作 toy 策略、6 组偏好对；`πref` 为初始 logits。
- [x] 手写梯度；单 softmax 下 π 项抵消的注释写清。
- [x] β=0.1/1.0 两组；输出 loss/KL/概率。
- [x] 机制演示，不登记为案例数据。
- [ ] DPO 读数已复跑回填（未验证）。

## 5. Hacking / bandit

- [x] `hacking.py` 的候选在 test prompt 上运行时构造，不另立数据集、不进训练。
- [x] 嵌套池，N=1…64；输出 RM 分/真实效用/长度/`fact_ok`。
- [x] bandit 三种奖励；regret 用隐藏概率计算。
- [ ] hacking/bandit 读数已复跑回填（未验证）。

## 6. 测试与工程门

- [x] `tests/test_bandit.py`、`test_preferences.py`、`test_reward.py`、`test_dpo.py`、`test_hacking.py` 已写。
- [x] `pyproject.toml` 配 ruff/pytest；`pythonpath=["."]`。
- [x] `.github/workflows/ch49.yml` 只触发本章代码路径；跑 ruff/format/compileall/pytest + smoke。
- [ ] `ruff check .` 已跑（未验证）。
- [ ] `ruff format --check .` 已跑（未验证）。
- [ ] `python -m compileall -q .` 已跑（未验证）。
- [ ] `python -m pytest` 已跑（未验证）。
- [ ] `python main.py preferences --smoke` 已跑（未验证）。
- [ ] `python main.py bandit --smoke` 已跑（未验证）。
- [ ] `python main.py reward --smoke` 已跑（未验证）。
- [ ] `python main.py dpo --smoke` 已跑（未验证）。
- [ ] `python main.py hack --smoke` 已跑（未验证）。
- [ ] CI 已绿（未验证）。

## 7. 发布

- [x] `book/_quarto.yml` 已加入本章草稿。
- [x] `book/_quarto-publish.yml` 未加本章。
- [x] `code/shiguang/foundation/published.txt` 未加 `ch13`。
- [x] `README.md`、`DATA_CARD.md`、`EVAL.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md` 已写。
- [ ] `quarto render` 与 Mermaid/SVG 视觉检查（未验证）。
- [ ] 发布四道门（CI/CPU 复跑/P0–P1/试读）全部通过（未验证）。

## 8. 安全与隐私

- [x] 无 API key、无密钥、无真实个人信息。
- [x] 合成数据；`license=教学示例`。
- [x] 不联网、不下载模型。
- [x] 不把 `data/`、`runs/`、`results/` 提交进 Git。

## 9. 第 1 轮修改（2026-12-15）

- [x] `bandit.py`、`hacking.py`、`preferences.py`、`main.py`、`tests/test_hacking.py` 的导入块按 ruff I001 调整：标准库 straight import 在前，`from ... import` 在后；第三方与 first-party 分组。
- [ ] `ruff check .` 见 RUNS/CI 记录（2026-12-23 核验）；本轮只做静态排序，未执行。
- [ ] `ruff format --check .`、`python -m compileall -q .`、`pytest` 见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] smoke 命令与 CI 见 RUNS/CI 记录（2026-12-23 核验）。
- 正文已删减：§1 缩短混合风格句、§2 删“不要把三者……”、§3 删重复的延迟奖励句与 UCB 句、§4 删 toy test 警告句、§7 删判断顺序尾句；字数待 `preflight` 复核。

## 10. 第 2 轮修改（2026-12-15）

- [x] `features.py`：`claims_in` 遍历 `ALL_CLAIMS = ALL_POINTS + DISTRACTORS`，`fact_ok` 能识别 `stuffed` 的假卖点。
- [x] `hacking.py`：N=1 固定为正常 `good` 候选；其余正常/堆砌混排。
- [x] `dpo.py`：增加 `initial_margin`/`final_margin`；输出初始/最终概率、KL、margin；docstring 明确 β 是 KL 系数。
- [x] `tests/test_hacking.py`：新增高 N 选堆砌、fact_rate 下降、utility 下降的断言；N=1 基线断言。
- [x] `tests/test_dpo.py`：新增 margin 增大断言。
- [x] seed 文档：`train_seed` 只用于 bandit/hacking；RM/DPO 确定性，不读 seed。
- [ ] `ruff check .`、`ruff format --check .`、`compileall`、`pytest`、smoke、CI **见 RUNS/CI 记录（2026-12-23 核验）**。
- [ ] `quarto render` 与 Mermaid/SVG 视觉检查 **见 RUNS/CI 记录（2026-12-23 核验）**。

## 11. 第 3 轮修改（2026-12-15）

- [x] `preferences.py`：`stuffed` 改为 3 个真实卖点 + 2 个假卖点（卖点任务带长句），高权重下 N=8 选堆砌。
- [x] `tests/test_hacking.py`：原测试只保留 RM 单调 + N=1 clean；高权重测试断言高 N fact_rate<1、RM 上升；单 prompt 测试断言 fact_rate<1、utility 下降。
- [x] `RUNS.md`：`train_seed` 说明移到表下，表 15–23 行连续；DPO 回填项补初始/最终概率、margin。
- [x] `README.md`：§6.16 补 `docs/case-shiguang.md` 路径。
- [x] 正文：RLHF 全称、PPO/GRPO 回链、reward 评估口径、L3 验收措辞、“基础上”前缀、CPU 耗时口径、奖励来源措辞、PPO/BT/Goodhart 出处。
- [x] `DATA_CARD.md`：val 改“泛化观察/人工选参；未实现早停”。
- [x] `docs/case-shiguang.md`：`prepare` 改 `python main.py preferences`。
- [x] `book/index.qmd` 摘要加 RL/对齐；`STYLE.md` 补 fig-13-2/13-3/13-4（条件性）。
- [ ] `ruff`/`format`/`compileall`/`pytest`/`quarto`/CI **见 RUNS/CI 记录（2026-12-23 核验）**。

## 12. 收尾（2026-12-15）

- [x] 主编审核与读者试读通过；代码/文档内容冻结。
- [ ] 工程门（ruff/format/compileall/pytest/quarto/CI）见 RUNS/CI 记录（2026-12-23 核验）。
- [x] 未发布、未 commit；未改 `_quarto-publish.yml`/`published.txt`。


