# 第 50 章交付检查清单

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

> 状态：起草版；本环境未运行任何 Python 命令。表 14.7 的数值由主编另行复算（命令记录待补）；勾选只代表文件/口径已写，不代表已跑通。

## 数据与口径

- [x] 240 items、4×60、`EV0001`–`EV0240` 口径写入 `evaldata.py`。
- [x] 480 outputs、240 preferences、40 double labels 的对应关系写入数据卡。
- [x] `source=synthetic`；480 outputs 标“构造输出，不是真实模型推理”。
- [x] 不设 `item_id`、不用 `price`；不复用此前章节的合成教学数据（见 DATA_CARD）。
- [x] 本章按本章口径写 `license=教学示例`；§6.15/第 47 章的“待确认/教学示例”与本章口径尚未统一，待主编裁决。
- [x] 污染注入 30 exact + 10 near；检测阈值 0.7（短文本教学值）。
- [x] `docs/case-shiguang.md` §6.18 已登记（维护者文档）；正文引用读者可见的 DATA_CARD。
- [x] `output_seed` 控制缺陷落到哪些题、`contam_seed` 控制哪些题被注入，计数不变；无未使用 seed。
- [x] 表 14.3/14.8 为草案设计值，表 14.7 为主编复算值（未验证，缺命令记录），表 14.5/14.9 为 6 条构造示例；全量读数以 RUNS/CI 记录为准。

## 代码

- [x] `checks.py` 四项检查与 `overall` 权重 0.2/0.4/0.2/0.2。
- [x] `systems.py` v1/v2/memorizer 构造器。
- [x] `judge.py` 只用 `stub_judge`；偏差设计写进 docstring。
- [x] `metrics.py` Wilson、配对差值、kappa。
- [x] `contamination.py` 注入/检测/分数对比。
- [x] `regression.py` 护栏 format/fact/length；主指标 coverage/overall。
- [x] `main.py` 子命令 data/eval/judge/contaminate/ci/regress/all/report。
- [x] `configs/eval.json` 与正文口径一致。
- [x] 测试覆盖 checks/metrics/judge/contamination/regression/data。
- [x] `ruff check .`：All checks passed（本机实跑）。
- [x] `ruff format --check .`：21 files already formatted（本机实跑）。
- [x] `python -m compileall -q .`：退出码 0（本机实跑）。
- [x] `pytest`：24 passed（本机实跑）。
- [x] `python main.py all --smoke`：跑通，结论 hold（本机实跑）。

## 文档

- [x] README 有安装、命令、预期输出、未验证说明。
- [x] DATA_CARD 六项 + 规模/重复/切分/偏差/不适用。
- [x] EVAL 协议、权重、护栏、结果占位。
- [x] RUNS 复跑记录模板。
- [x] review-record 意图/改动/未跑/残余风险。
- [ ] 全量正文读数按调度方实跑回填（本环境未跑）。

## 发布

- [x] `book/_quarto.yml` 已加入本章（附录保持在册末；后续章节加在其前）。
- [ ] Mermaid 视觉检查（未跑）。
- [ ] SVG light/dark 视觉检查（未跑）。
- [ ] macOS/Linux 验证（未做，标未验证）。
- [ ] 未改 `_quarto-publish.yml` / `published.txt`。
