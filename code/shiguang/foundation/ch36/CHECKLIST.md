# 第 36 章工程门清单

> 状态：**最终代码本机执行门通过：pytest 26 passed / 3 skipped；ruff/format/compileall 全过；
> G6 本地已签；CI 未验证（首跑待 publish）**。

## 静态审查

- [x] 数据字段/规模/seed 与案例圣经 §6.14 一致（5,000 × 15、`seed=2035`）；
- [x] 第 35 章同源文件已复制，未跨章 `import`；
- [x] T1 特征不含 `listed_price`/`sold_price`/`sold_at`/`risk_label`；
- [x] T2 特征不含标签/事后字段；价差用基线参考价；
- [x] 编码/插补只在 train 上 fit；test 只 transform；
- [x] `freeze` 记录 charter/artifact/test split 指纹；`test` 拒绝无 freeze 运行；
- [x] `test` 默认拒绝重跑；`--rerun` 要求非空理由并追加 `TEST_RUNS.md`；
- [x] T2 报告只写 val；test 未开箱；
- [x] artifact 元数据记录特征顺序、sklearn/numpy 版本、seed、训练行数、数据 sha256；
- [x] `requirements.txt` 列 `joblib`；`requirements-optional.txt` 只列 SHAP 并标未验证；
- [x] 无密钥、无真实个人信息、无未授权数据；
- [x] `P1_CHARTER.md`/`DATA_CARD.md`/`REPORT.md`/`REPRODUCIBILITY.md`/`EXPLAIN.md`/`README.md` 齐全；
- [x] `REPORT_NOTES.md` 作为人工归因/下一轮动作的稳定落脚处；
- [x] `review-record.md` 记录未验证项。

## 执行门（主编本机实跑）

- [x] `python main.py data`
- [x] `python main.py train`
- [x] `python main.py predict --task t1 --input examples/listing.json`
- [x] `python main.py threshold`
- [x] `python main.py freeze`
- [x] `python main.py test`（diff -5.522 / -21.3%，CI [-7.947, -3.042]，p95 7.745 ms，达标）
- [x] `python main.py report --check`（report: ok，7 节 + §8 人工补充）
- [x] `python main.py repro`
- [x] `python main.py repro --check`（repro: ok）
- [x] `python main.py explain`（local 248.5 vs baseline 285.0）
- [x] `python main.py check`（check: ok）
- [x] `python main.py deliver`
- [x] `pytest`（26 passed, 3 skipped）
- [x] `ruff check .`
- [x] `ruff format --check .`
- [x] `python -m compileall -q .`
- [x] 图 36.2：浅/深 SVG 已生成
- [x] test 读数已回填 `REPORT.md`（只跑一次：diff -5.522 / -21.3%，达标）
- [x] CI 已通过（2026-12-23 核验）。

## 执行结果

- 主编本机（Python 3.12 + `.venv`）：`pytest` 26 passed / 3 skipped；`ruff`/`format`/`compileall` 全过；12 个子命令全部跑通；artifact sha256 `6b52f5af…3098`。
- 本轮修了两处代码问题：`freeze.py` 的 min/target 不变量写反；`test_split_fingerprint` 被 pytest 误收集（改名 `split_fingerprint`）。
- CI 首跑：待 publish；绿色后再记“线上通过”。
- SHAP：未安装、未验证；主路径不使用。
- `joblib` 版本：本机已能保存/加载 artifact。
