# 第 36 章代码审查记录

- 日期：2026-12-13
- 范围：`code/shiguang/foundation/ch36/` 的交付 CLI、artifact、冻结、一次性 test、报告、复现与解释。
- 当前状态：**最终代码本机工程门通过（pytest 26 passed / 3 skipped；ruff/format/compileall 全过），G6 本地已签；CI 未验证（首跑待 publish）**。主编在本机 Python 3.12 + `.venv`（numpy 2.5.5 / pandas 3.1.2 / scikit-learn 1.10.0 / matplotlib 3.11.2 / pytest 9.2.0 / ruff 0.17.1）实跑全部子命令，结果见「已运行」一节。

## 意图

把第 35 章的 P1 实现接成可交付包：T1 模型 artifact + 参考价 CLI、T2 规则提示、
冻结与一次性 test、评测报告、复现清单、可解释性复盘；不重讲特征/模型/指标，
不碰 test 选型。

## 改动

- 从第 35 章复制 `data.py`/`split.py`/`metrics.py`/`baseline.py`/`features.py`/
  `models.py`，同 `seed=2035`、同切分 3472/736/742；不跨章 `import`。
- 新增 `artifacts.py`：T1 HistGBM 训练、artifact 保存/加载、特征顺序与版本校验、
  artifact sha256。
- 新增 `predict.py`：T1 参考价 + 越界回退；T2 规则分 + 冻结阈值。
- 新增 `freeze.py`：charter freeze 块解析、test split 指纹、git commit、
  freeze/assert 一致性。
- 新增 `final_eval.py`：T1 test 一次性评测、配对 bootstrap、三档判定、切片与
  top 5 badcase；T2 只保留 val 历史读数。
- 新增 `report.py`/`repro.py`/`runs.py`/`explain.py`/`main.py`/`practice.py`。
- 新增 `P1_CHARTER.md`/`REPORT.md`/`REPRODUCIBILITY.md`/`EXPLAIN.md`/`README.md`/
  `CHECKLIST.md`/`TEST_RUNS.md` 与测试、CI。
- 新增 `.github/workflows/ch36.yml`：lint/format/compile、train/predict/freeze/
  report/repro/explain、pytest；**不跑 test**。

## 我跑了什么

- **已由主编在本机执行**：`python main.py data/train/predict/threshold/freeze/test/report/repro/explain/runs/check/deliver`、`pytest`、`ruff check`、`ruff format --check`、`compileall` 全部跑通；读数见下节。
- 起草阶段没有在 test 上调参或看标签；test 只在冻结后由主编跑一次。

## 已运行（主编本机实跑，Python 3.12 + `.venv`）

- `python -m pytest` → **26 passed, 3 skipped**
- `ruff check .` → All checks passed；`ruff format --check .` → `36 files already formatted`（`.py` + `.md` 代码围栏）；`compileall` → 通过
- `data` → train 3472 / val 736 / test 742（test 封存）；缺失 `category 0 / model 204 / condition 256 / usage_months 151 / has_box 115 / title 119`
- `train` → `artifacts/t1_hist_v1.joblib`，artifact sha256 `6b52f5af…3098`，data sha256 `9f9808fe…9a38`
- `predict --task t1 --input examples/listing.json` → 正常返回（`fallback: false`）
- `threshold` → baseline recall 0.258；阈值只从 val 定
- `freeze` → `t2: no_model_launch`；capacity 5.00%；threshold 1.096；test sha256 `06c376c1…`
- `test` → diff **-5.522（-21.3%）**、95% CI **[-7.947, -3.042]**、p95 latency **7.745 ms**、decision **达标**；T2 未开箱（val 未达标，保留规则兜底）
- `report` / `report --check` → `REPORT.md`（7 节 + §8 人工补充），`report: ok`
- `repro` / `repro --check` → `manifest.json` + `REPRODUCIBILITY.md`，`repro: ok`
- `explain` → local 248.5 vs baseline 285.0（delta -36.5）；生成 `fig-36-2-importance-{light,dark}.svg`
- `runs` → `t1-hist-v1`（val MAE 20.118，第 35 章）与 `t1-test-…`（MAE 20.404，达标）
- `deliver` → 交付物清单除“test 人工一次性运行”外全部 `[x]`；test 已由主编跑过一次

修复记录（本轮实际代码问题）：

1. `freeze.py` 的不变量写反了：`t1_min_mae` 应比 `t1_target_mae` **宽松**（23.326 > 22.0），原代码却在其大于目标线时抛错，导致 `pytest` **1 failed + 4 errors**。已改为 `min_mae < target_mae` 才报错。
2. `freeze.py` 里的函数名 `test_split_fingerprint` 以 `test_` 开头，被 pytest 当成测试收集，报 `fixture 'test' not found`。已改名 `split_fingerprint`（`freeze.py` 与 `tests/test_freeze.py` 同步）。

## 我查了什么

- 数据口径与案例圣经 §6.14 一致；第 35 章同源文件未改语义；
- T1 特征不含 `listed_price`/`sold_price`/`sold_at`/`risk_label`；
- T2 不含标签/事后字段；价差只来自基线参考价；
- `train` 只用 `splits.train`；`test` 只在 `freeze` 后加载冻结 artifact；
- `freeze` 记录 charter/artifact/test split 三处 hash，改任一都会被拒绝；
- `test` 重跑锁与 `TEST_RUNS.md` 规则写进 README/CHECKLIST；
- 报告七节 + §8 人工补充可被 `report --check` 校验；manifest 六项可被 `repro --check` 校验；
- 未写真实平台数据、真实个人信息、平台规则；`risk_label` 仍是代理标签。

## 发现与修复（静态）

- `explain.local_compare` 的基线预测改为先 `prepare(frame)`，避免把原始列直接传给
  分层中位数查表；
- `main.py` 的 artifact 特征校验改为直接导入 `T1_FEATURES`，避免 `__import__`；
- `report.py` 调整 import 顺序；`artifacts.py`/`explain.py` 拆分超长签名；
- `main.py` 的 `test` 重跑锁先检查 `test_run.json` 再训练/评估，避免误跑；
- 把 `raw` 未使用处改为 `_raw`，减少 lint 噪声。

## 结论

- 最终代码结构、数据边界与文件契约按任务书落地；本机执行门全部通过，**G6 本地已签**；CI 未验证（首跑待 publish）。
- test 读数已回填（diff -21.3%，达标），T2 未开箱的决策与正文一致。

## 残余风险

- `joblib` 版本：本机已能保存/加载 artifact（sha256 已记录），`requirements.txt` 仍写范围；
- SHAP 未安装、未验证；只在 L3 文字路径出现，主路径不依赖。
- test 已跑一次并回填；若后续改动代码，需重新 freeze 并重跑 test（正文已写明纪律）。
- 图 36.2 的中文字体依赖本机字体；缺字体时按第 35 章办法回退。
