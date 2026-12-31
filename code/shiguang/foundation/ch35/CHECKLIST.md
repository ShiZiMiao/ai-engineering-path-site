# 第 35 章工程门清单

> 状态：**本地已跑通（pytest 40 passed / 3 skipped，ruff/format/compileall 通过）；CI 首跑待验证，G6 暂不签**。
> 读数见 `review-record.md` 的「已运行」一节；CI 绿色后再回填下方执行结果并签 G6。

## 静态审查

- [x] 数据字段/规模/seed 与案例圣经 §6.14 一致（5,000 × 15、`seed=2035`）；
- [x] 第 34 章同源文件已复制，未跨章 `import`；
- [x] T1 特征不含 `listed_price`/`sold_price`/`sold_at`/`risk_label`；
- [x] T2 特征不含标签/事后字段；价差用基线参考价；
- [x] 所有编码/插补只在 train 上 fit（代码结构检查）；
- [x] 无密钥、无真实个人信息、无未授权数据；
- [x] `FEATURES.md`、`EXPERIMENT_LOG.md`、`ERROR_ANALYSIS.md`、`README.md` 齐全；
- [x] `review-record.md` 记录未验证项。

## 执行门

- [x] `python main.py features`
- [x] `python main.py compare`
- [x] `python main.py ablation`
- [x] `python main.py errors`
- [x] `python main.py capacity`
- [x] `python main.py check`
- [x] `pytest`（40 passed, 3 skipped）
- [x] `ruff check .`
- [x] `ruff format --check .`（26 files = 20 个 `.py` + 6 个 `.md`）
- [x] `python -m compileall -q .`
- [x] 图 35.2：`python main.py figures`，浅/深 SVG 已生成
- [x] `.github/workflows/ch35.yml` 已添加（首次 CI 运行待 push/PR）
- [x] 类型检查：按第 34 章同样经主编批准豁免（教学 CLI，函数已有类型注解）

## 执行结果

- pytest：本地 40 passed / 3 skipped；
- `main.py check`：本地通过（`baseline_mae: 25.918`、`risk_recall_at_5pct: 0.258`、`check: ok`）；
- ruff：本地通过；
- format：本地通过；
- compileall：本地通过；
- 图 35.2：本地已生成，四段各 n=67。
- CI 首跑：待 push/PR；绿色后再签 G6。
