# C2 评测体系：训练 smoke test、回归门禁薄封装与复现清单

> **数据声明**：本目录 `fixtures/` 的配置、复现清单是**构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；公共模块 `fixtures/` 同样是测试夹具。所有数值都不是任何真实模型训练/评测的结果，也不作为验收标准答案。本目录不调用真实模型/API、不联网、无 GPU、无 API key。

本目录是方向 C 第 2 章（C2）《评测体系》的 C 册专属薄壳与练习。通用指标、一致率/kappa、区间、校准、构造桩 judge 与回归门禁都在公共模块 `code/shiguang/common/evaluation/`（唯一真源）；公共包**没有**泄漏/污染检查命令，本目录另提供最小污染检查与 judge 偏差演示。本目录做五件 C 侧的事：

1. **训练 smoke test**：确定性小循环验证数据契约、配置、日志、seed 复现与 loss 有限（`smoke_and_regression.py smoke`）；
2. **能力回归门禁薄封装**：只读调用公共模块 `gate`，把基线 vs 候选的退化判定跑成一条命令（`smoke_and_regression.py gate`）；
3. **复现清单核对**：检查一次评测的代码版本、数据版本、模型卡、配置与 seed、运行环境、复跑命令、结果记录是否齐全、`skip` 是否有原因（`repro_check.py`）；
4. **judge 偏差演示**：公共包 `judge` 默认不开启偏差模式，`judge_bias.py` 显式打开 `position_bias` / `length_bias` 两组对照；
5. **污染/泄漏最小检查**：`contamination_check.py` 用字符 5-gram 包含率或精确子串判断评测题是否进入训练文本，缺训练文本时输出 `skip` 并写原因。

以及 C2 练习起点 `practice.py`（4 个 TODO）与对应 `pytest`。

## 0. 数据来源与只读边界

- §1 只读引用**基础册第 50 章登记的合成商品文案评测集**（240 题、v1/v2 构造输出、40 条双标；构造输出不是真实模型推理）；本目录不复制其生成器、不调用其代码、不落盘为数据集、不新增 ID/字段/seed/切分。
- 公共模块 `code/shiguang/common/evaluation/` 的 `fixtures/` 是**测试夹具，不是数据集**；本目录 `gate` 子命令默认读它，可跑通即验收，不要求修改公共包。
- 本目录不提前使用后续继续预训练与对齐实验包，不引用 SFT 指令数据/偏好数据的具体行或读数。
- 不出现平台真实商品文本、真实用户信息；构造样例不代表平台分布，不用于平台结论。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c02
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库。

## 2. 命令链与预期输出

在本目录（`code/shiguang/track-c/c02`）执行：

```powershell
python smoke_and_regression.py smoke --config fixtures/smoke_config.json --out out/smoke.json
python smoke_and_regression.py gate
python smoke_and_regression.py gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json
python judge_bias.py
python contamination_check.py --eval fixtures/constructed_eval_texts.json --train fixtures/constructed_train_clean.json
python contamination_check.py --eval fixtures/constructed_eval_texts.json --train fixtures/constructed_train_overlap.json
python contamination_check.py --eval fixtures/constructed_eval_texts.json
python repro_check.py --manifest fixtures/constructed_repro_complete.json --out out/repro_complete.json
python repro_check.py --manifest fixtures/constructed_repro_missing.json --out out/repro_missing.json
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 退化候选路径是 `../../common/evaluation/fixtures/fixture_candidate_degraded.json`（从 `c02` 目录出发的两级上级再进 `common`）；注意不要写成 `../common/...`，它会解析到 `track-c/common/...`，运行会报 `input_error`、退出码 2。

预期（复跑以实际输出为准；本机复跑读数不预填）：

- `smoke` 正常配置：退出码 0，`status="pass"`，`checks` 五项（`data_contract`/`config`/`log`/`seed_repro`/`finite_loss`）均 `pass`，`loss_decreased=true`，输出 `state_sha256`；同一配置跑两次哈希相同。
- `smoke --config fixtures/smoke_config_broken.json`：退出码 1，`status="fail"`，`reasons` 含缺少 `seed`、`steps` 非正、`data_contract` 缺列。
- `gate`（默认候选）：退出码 0，`status="pass"`；`gate` 指向退化候选（`../../common/...` 路径）：退出码 1，`status="fail"`，`degraded` 含 `f1`。
- `judge_bias.py`：退出码 0，`position_bias_first_ab`/`position_bias_first_ba` 计入位置偏差对照组；`length_bias_longer_ab` 计入长度偏差对照组；输出说明“构造桩不是真实 LLM”。
- `contamination_check.py`：clean 训练文本退出码 0、`status="pass"`；overlap 训练文本退出码 1、`status="fail"`、`hits` 含 `FXE01`；不给 `--train` 时退出码 0、`status="skip"`、`reason` 写明跳过原因（不是 pass）。
- `repro_check.py` 完整清单：退出码 0，`status="pass"`、`missing_fields=[]`；缺失清单：退出码 1，`status="fail"`，`missing_fields` 含 `model_card`、`seed`、`environment`、`command`、`result_record.metric_summary` 及 `skip_checks[0].reason`。
- 退出码约定：0 通过（含 skip）；1 检查或门禁 fail；2 参数/输入/依赖错误（文件不存在、非法 JSON、找不到公共模块 `gate.py` 等），错误打印到 stderr 并带 `input_error:` 前缀。
- `pytest`：smoke、复现核对、gate 薄封装、judge 偏差、污染检查等测试通过；`practice` 4 个 TODO 默认 skipped（未实现不是环境问题）。
- `out/` 是运行产物，已在 `.gitignore` 中忽略，不提交仓库、不发布。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 指标 | `common/evaluation/metrics.py` | 不重复实现 |
| 一致率/kappa | `common/evaluation/agreement.py` | 不重复实现 |
| Wilson/配对差值区间 | `common/evaluation/intervals.py` | 不重复实现 |
| 校准/可靠性图/Brier（回链基础册第 29 章 L3）、ECE（本节定义） | `common/evaluation/calibration.py` | 不重复实现，不验收 |
| 构造桩 judge（含偏差模式） | `common/evaluation/judge_stub.py` | 偏差模式对照组演示（`judge_bias.py`） |
| 回归门禁 | `common/evaluation/gate.py` | 只读调用（`smoke_and_regression.py gate`） |
| 训练 smoke test | 本目录 `smoke_and_regression.py smoke` | C 侧示例 |
| 复现清单核对 | 本目录 `repro_check.py` | C 侧示例 |
| 污染/泄漏检查 | 公共包未提供命令 | 本目录 `contamination_check.py` 最小演示 |

公共包没有生成评测检查器、`pass_all`/`overall` 固定汇总或污染检查命令；报告里若出现这两个词，必须写清自定义的判分与权重规则，不能指向公共包 CLI。公共模块命令链见 `code/shiguang/common/evaluation/README.md`。

## 4. 练习

`practice.py` 有 4 个 TODO，输入输出约定写在 docstring 里：

1. `pick_checks(kind)`：给软件测试/数据测试/模型评测/模型能力回归评测返回“验证什么 / 失败时回到哪里”；未知 kind 抛 `ValueError`。
2. `eta_supports_decision(diff_point, ci_low, ci_high, guardrail_degraded)`：护栏退化 → `"rollback"`；否则差值区间下界 > 0 → `"ship"`；其余 → `"hold"`；区间倒挂抛 `ValueError`。
3. `polluted_items(eval_texts, train_texts, threshold=0.7)`：找出与训练文本 5-gram 包含率 ≥ 阈值或有精确子串命中的评测题 ID；空输入返回 `[]`；阈值越界抛 `ValueError`。与 `contamination_check.py` 同口径。
4. `repro_missing(manifest)`：返回复现清单缺失的 8 个顶层字段与缺 `reason` 的 `skip_checks` 条目；空字典返回全部 8 个字段名（`code_version`/`data_version`/`model_card`/`hyperparams`/`seed`/`environment`/`command`/`result_record`）。

`tests/test_c02.py` 的 `test_practice_assertions` 在未实现时自动 skip，实现后自动按断言校验，不需要手动“去掉 skip”。

## 5. 边界与未验证项

- 本目录是 C2 的薄封装与练习，不是新数据集；不新增数据登记，不改基础册第 50 章源设定与公共模块定义。
- 本目录不重讲基础册第 50 章同层协议与 Wilson 推导；不展开 C10 对齐实验、C12 推理性能、C8 大规模数据工程、B9 的 A/B 实验设计。
- 术语统一：正文用“模型能力回归评测/退化评测”，不用“模型回归评测”；区分“测试集/评测集”“软件测试/模型评测”。
- L1/L2 全程离线、CPU-only；真实 judge/API/GPU 只在 L3，标“未验证”，不进 CI/验收。
- 本机未验证项（以实际为准）：macOS/Linux/CI、浏览器渲染；本轮工程门复跑结果见 `RUNS.md` 与 `review-record.md`。
- 写作时主流做法：用 Python 标准库脚本做确定性 smoke test、用公共指标包与门禁脚本做离线回归、用复现清单核对可追溯性；工具与 API 2–3 年一变，请查最新文档：pytest <https://docs.pytest.org/>；scikit-learn 模型评估 <https://scikit-learn.org/stable/modules/model_evaluation.html>。
