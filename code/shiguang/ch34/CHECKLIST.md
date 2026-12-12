# 第 34 章工程门清单

> 主编本机 `pytest` 16 passed / 3 skipped（含本轮断言）；`data`/`metrics`/`baseline`/`check` 已跑通；
> `ruff check`、`ruff format --check`、`compileall` 已由主编本机实跑通过，G6 已签。

## 静态审查

- [x] 数据字段/规模/seed 与案例圣经 §6.14 一致（5,000 × 15、`seed=2035`）；
- [x] `risk_label` 代理口径、T1/T2 特征边界与正文一致；
- [x] `DATA_CARD.md`、`RISK_CHECKLIST.md`、`P1_CHARTER.md`、`README.md` 齐全；
- [x] `review-record.md` 记录 AI 生成代码的审查与未验证项；
- [x] 无密钥、无真实个人信息、无未授权数据；
- [x] 正文与数据卡的重复计数口径一致（按 `listing_id` 50 行；`df.duplicated()` 40）。

## 执行门

- [x] `pytest`：主编本机 16 passed / 3 skipped；
- [x] `python main.py data`（主编本机）；
- [x] `python main.py metrics`（主编本机）；
- [x] `python main.py baseline`（主编本机）；
- [x] `python main.py check`（主编本机）；
- [x] `ruff check .`（主编本机实跑：All checks passed）；
- [x] `ruff format --check .`（主编本机实跑：17 files already formatted = 11 个 `.py` + 6 个 `.md`，ruff 0.17.1 连 Markdown 代码围栏一起查）；
- [x] `python -m compileall -q .`（主编本机实跑：通过）；
- [x] 类型检查：经主编批准豁免，理由：教学 CLI、函数已有类型注解。

