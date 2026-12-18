# 第 33 章：AI 伦理、隐私与安全基础

本目录是《AI 工程之路》基础·上第 33 章的示例代码。它用一份运行时生成的
600 行合成复核决策表，演示分组公平性审计、阈值扫描与代理变量检查。
数据不是平台真实审核数据；生成口径见 `docs/case-shiguang.md` §6.13。

## 文件

- `data.py`：600 行生成器、甲乙两组、教学标签；
- `split.py`：固定 60/20/20 切分；
- `checks.py`：数据不变量 + 固定 test 上的模型检查；
- `metrics.py`：选择率/TPR/FPR/PPV/准确率、Wilson 区间、分组表；
- `audit.py`：逻辑回归打分、val 阈值扫描、代理变量对照；
- `main.py`：命令行入口；
- `make_figures.py`：实测分组柱状图（另存 `fig-33-1-measured-*.svg`，不覆盖静态示意图）；
- `practice.py`：3 个必做 TODO（选择率/TPR/FPR）；
- `tests/`：数据/指标/审计/练习；
- `RISK_CHECKLIST.md`：1 页风险清单模板；
- `AUDIT_TEMPLATE.md`：1 页公平性审计记录模板；
- `CHECKLIST.md`、`review-record.md`：工程门与审查记录。

## 安装

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## L1：先看数据，再读固定阈值

```powershell
python main.py data
python main.py fairness
python main.py check
```

`data` 打印 `(600, 7)`、甲乙 360/240、基率 72/360=0.200 与 84/240=0.350、
360/120/120 切分；`fairness` 打印整体、分组 `selection_rate`/`tpr`/`fpr`/`ppv`/
`accuracy` 与 TPR/FPR 的 95% 区间，并单列 `tp/fp/tn/fn`；`check` 在固定 test
上跑实际审计模型，断言基率不同、代理字段与分组有可测关联、分组指标差异可见。

## L2：阈值与代理变量

```powershell
python main.py threshold
python main.py proxy
```

`threshold` 在 **val** 上扫 0.3–0.7（阈值选择只看 val，test 不参与调参；`fairness`/`proxy`/`check` 会读 test，用途不同），展示同一模型换个阈值后两组的指标如何变化；
`proxy` 对照“含 `seller_group`”与“去 `seller_group` 但保留
`seller_tenure_days`”两版。含分组只作审计对照，不推荐上线。

## L3（可跳过）

本章 L3 是分析题（公平性指标冲突、去标识化/重识别、能耗/碳足迹），不新增代码；
见正文 §2.1、§3.1、§5.1 与章末挑战。

## 测试与图

```powershell
pytest
ruff check .
ruff format --check .
python -m compileall -q .
python make_figures.py
```

## 数据口径

- 600 行，`R0001`–`R0600`，`seed=2033`；`seller_group` 甲/乙 = 360/240；
- 模型特征只取 `desc_score`/`price_gap`/`title_len`/`seller_tenure_days` 4 列；
- 基率：甲 72/360=20%，乙 84/240=35%；按组内教学风险分取 top n，不是平台规则；

| 字段 | 含义 | 取值/来源 |
|---|---|---|
| `case_id` | 行 ID，只作索引 | `R0001`–`R0600` |
| `seller_group` | 教学分组，不对应真实人群/平台字段 | 甲 360、乙 240 |
| `desc_score` | 描述完整度评分 | 0–100，教学分布 |
| `price_gap` | 挂牌价与品类中位价之差 | 元，约 −100–150 |
| `title_len` | 标题长度 | 字符，5–60 |
| `seller_tenure_days` | 卖家在平台天数；教学代理字段 | 天，0–900 |
| `needs_review` | 教学复核标签，不是平台审核结论 | 0/1 |
- `seller_tenure_days` 是教学代理字段，与分组有可测关联，不是平台真实字段；
- `needs_review` 是教学标签，不是平台审核结论/违禁品规则；
- 固定 60/20/20：train 360、val 120、test 120；`split_seed=2034`；
- 合成教学数据，不是平台真实审核/规模；不用于 P1；无 PII；
- 代码许可：MIT，见本目录 `LICENSE`；数据无第三方许可。

## 边界

- 不做真实审核、风控、处置、封号；不做红队/越狱攻击链；
- 不写模型名/版本，不写厂商排名/精确碳排；
- 公平性审计只给证据与读法，不替代法律/合规意见；
- 含 `seller_group` 的模型只作对照，不推荐上线。
