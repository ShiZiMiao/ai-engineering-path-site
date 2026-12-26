# review record（公共源 evaluation）

- 日期：2026-12-23
- 范围：`code/shiguang/common/evaluation/`（`main.py`、`metrics.py`、`agreement.py`、`intervals.py`、`calibration.py`、`gate.py`、`judge_stub.py`、`fixtures/`、`tests/`、`README.md`）与 `book/common/evaluation/body.qmd`
- 依赖：Python 3.12 标准库；开发依赖 `pytest`、`ruff`（见 `requirements.txt`）
- 数据边界：`fixtures/` 全部是测试夹具，不是数据集；泛化 ID `FX*`，不使用 `SP/O/KB/E/EV/PV` 等前缀；不写入 `summary.json`；不进入 `docs/case-shiguang.md`；不作为验收 gold；正文构造演算表标注“构造示例，不是数据集”
- AI 生成说明：代码、夹具与正文由 AI 代理起草，按调度方审阅记录逐项复核；未验证项如实列在下方

## 复核项

| 项 | 状态 | 说明 |
|---|---|---|
| 指标口径与缺角色/阈值边界 | 调度方复核 | `metrics.py` 覆盖分类/回归/排序/偏好；缺角色、缺阈值、缺 seed 抛 `MetricError`，CLI 退出 2；无定义项返回 `null` + `unavailable` 原因；pytest 覆盖 |
| 一致率与 kappa 退化情形 | 调度方复核 | `agreement.py` 输出 raw agreement、`p_e`、kappa、不一致数；`p_e≈1` 时 `kappa=None` 且 `status=skip`；空标签报错 |
| 区间估计可复现 | 调度方复核 | `intervals.py` 的 bootstrap seed/次数/置信水平只从契约读取；同 seed 同结果；缺 seed 报错 |
| 校准分箱与空箱 | 调度方复核 | `calibration.py` 等宽分箱，空箱 `skip` 并写原因；ECE 按样本数加权；输出 Brier |
| 回归门禁语义 | 调度方复核 | `gate.py` 按 `gate_tolerances` 与 `higher_is_better` 判 `pass/fail/skip`；任一口径退化超容差 `fail`、退出码 1；缺容差单项 `skip` 并写原因；candidate 缺指标判 fail |
| stub judge 边界 | 调度方复核 | `judge_stub.py` 文件头、README、正文均标“测试替身，不是真实 LLM，不产出模型能力结论”；不调用 API |
| 夹具标注与 ID | 调度方复核 | 文件名 `fixture_*`、文件头、README、正文首次出现处四处标注；泛化前缀 `FX`/`QX`/`FXR` |
| 工程门 | 上一轮调度方实跑通过；本轮修改后待调度方复跑 | 上一轮：`python -m pytest -q` 20 passed；`ruff check .` 通过；`ruff format --check .` 12 files；`compileall` 退出码 0；`main.py` 各子命令实跑见 `RUNS.md`（`gate` 退化候选退出码 1，`degraded` 含 f1）。本轮新增 `test_mrr_is_not_truncated_by_k`（当前共 21 条）并修改 `metrics.py` 文档与 README，待调度方实跑后回填为 21 passed |

## 调度方最终复核（2026-12-23）

- 实跑 `metrics` 四任务、`agreement`、`interval`、`calibration`、`gate`、`judge`：全部退出码 0；`gate --candidate fixtures/fixture_candidate_degraded.json` 退出码 1、`status=fail`、`degraded` 含 f1；上一轮 `pytest` 20 passed。本轮新增 MRR 不截断测试（现共 21 条）后待调度方复跑，勿沿用 20 passed 作为当前状态。
- `build_track_common.py` 组装 B2/C2 生成章（上一轮 8206/8234 字，≤8300）；`--check` 与 `check_track_common.py` 上一轮通过；本轮修改 body/wrapper 与生成章后待调度方复跑确认 0 diff；`modules.json` 已登记 `evaluation`（A12 pending true）。
- 仍未验证：macOS/Linux、远端 CI、浏览器目检、真实 LLM-as-judge/外部评测集（L3 地图）。详见 `RUNS.md`。

## 未验证项

- 本机实跑 `pytest`/`ruff`/`compileall` 与 `main.py` 各子命令：上一轮（2026-12-23）调度方实跑并回填 `RUNS.md`；本轮新增 MRR 不截断测试并修改文档后**待调度方复跑**，预计 `pytest` 21 passed，复跑后以实际结果为准。
- macOS/Linux 实机运行：未验证（Windows 环境，命令按 README 编写）。
- CI 配置：本目录尚无 workflow，未验证。
- 真实 LLM-as-judge 与外部评测集：L3 地图范围，未实现、未验证。
- 浏览器深浅图/Mermaid 目检：未做。
