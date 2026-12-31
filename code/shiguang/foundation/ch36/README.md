# 第 36 章：P1 交付与复盘

本目录是《AI 工程之路》本书前半第 36 章的示例代码。它把第 35 章的
P1 实现接成可交付包：T1 模型 artifact + 参考价 CLI、T2 规则提示、
冻结与一次性 test、评测报告、复现清单、可解释性复盘。

数据不是平台真实挂牌/成交，也不是风控系统；口径见
`docs/case-shiguang.md` §6.14。

## 与第 34/35 章的关系

- `data.py`、`split.py`、`metrics.py`、`baseline.py`、`features.py`、`models.py`
  从 `code/shiguang/foundation/ch35/` 同源复制，保证本章目录可独立运行；
  同 `seed=2035`、同切分 3472/736/742。
- 第 35 章的 val 读数不改写；本章只新增 T1 的 test 一次性读数。
- `P1_CHARTER.md` 从第 34 章复制，追加冻结记录与 freeze 块；第 34 章原件不改。
- 不跨章 `import`；同源关系写在这里和正文。

## 安装

在 PowerShell 中，从本目录开始：

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`shap` 只在 L3 可选路径使用，见 `requirements-optional.txt`；未安装不影响主路径。

## L1：先交付，再看 test

```powershell
python main.py train
python main.py predict --task t1 --input examples/listing.json
python main.py freeze
python main.py test
python main.py report --check
python main.py repro
python main.py repro --check
```

- `train`：训练 T1 HistGBM，写 `artifacts/t1_hist_v1.joblib` 与 `.meta.json`；
- `predict`：加载 artifact，输出参考价 + fallback；T2 用 `--task t2` 输出规则分。T2 的价差也要读 T1 artifact 里的基线参考价，artifact 缺失时 T2 不可用。
- `freeze`：记录章程/artifact/T2 阈值/test split 指纹，写 `freeze.json`；
- `test`：只评 T1 一次，写 `reports/test_run.json` 与 `REPORT.md`；
- `repro`：生成 `manifest.json` 与 `REPRODUCIBILITY.md`；
- `report --check` / `repro --check`：校验报告七节 + §8 人工补充与 manifest（报告未跑 test 时会失败）。

## test 只跑一次

`test` 默认拒绝重跑。确有必要时：

```powershell
python main.py test --rerun "更换了数据版本，需重新报告"
```

理由必须非空；who/when/commit/reason/上次结果追加到 `TEST_RUNS.md`，
不覆盖历史。CI 不跑 `test`。

## L2：报告、复现、解释

```powershell
python main.py data
python main.py threshold
python main.py runs
python main.py explain
python main.py check
python main.py repro
python main.py deliver
pytest
ruff check .
ruff format --check .
python -m compileall -q .
```

- `threshold`：打印 T2 val 阈值（按 5% 复核容量）；test 不重算；
- `runs`：打印 `runs.jsonl`；实验追踪只追加，不引入外部工具；
- `explain`：置换重要性 + 分组 + 单条遮挡贡献，写 `EXPLAIN.md` 与图 36.2；
- `deliver`：交付门自检；缺 `freeze.json`/`reports/test_run.json` 时直接失败；不跑 test。
- 人工归因/下一轮动作写 `REPORT_NOTES.md`，`test` 重跑不会覆盖它。

## 图 36.2

`explain` 默认写到 `book/assets/images/ch36/fig-36-2-importance-light.svg` 与
`-dark.svg`；也可用 `--out` 指定目录。matplotlib 只用于这一张图。

## 数据口径

- 5,000 行 × 15 列；4,950 个唯一 `listing_id`；按 `listing_id` 计 50 行重复；
  `seed=2035`；18 个自然月 2024-07-01–2025-12-31；
- 切分 3472/736/742；test 只在第 36 章冻结后评 T1 一次；
- T1 只用已成交行，标签 `sold_price`；`listed_price` 不进 T1；
- T2 用全部行，标签 `risk_label`（“建议人工复核”的代理标签，不是欺诈真值）；
- 合成教学数据，无 PII；代码 MIT，见 `LICENSE`。

## 边界

- 不做自动改价、自动下架、封号、差别定价；不做欺诈/纠纷判定；
- T2 不开 test；报告只写 val 结论；
- SHAP 只作 L3 文字路径，不给未验证读数；
- 不做公平性结论；卖家历史是快照，不是 as-of 特征。
