# B13 review record

> 写作会话未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 意图

为方向 B 第 13 章（B13）《监控与 MLOps》新增 B 册 wrapper `book/common/monitoring-mlops/wrapper-b.qmd`、生成章 `book/track-b/13-monitoring-mlops.qmd` 与 B 册薄封装 `code/shiguang/track-b/b13/`；公共核心 `body.qmd` 与公共代码由公共源维护，本轮按主编裁决同步修正 `body.qmd` 并重建 B13 与 C5 生成章共享段，不改 `wrapper-c.qmd` 与公共夹具。

## 改动

- 新增 `book/common/monitoring-mlops/wrapper-b.qmd`：YAML `crossref`、H1 `# 监控与 MLOps`、一行层级摘要 + 折叠 callout（含“B 侧读法”）、§1“这份工作的真实一天”（B 侧映射 1–2 句，不出现案例名与平台事实）、固定收束句、共享标记、章末练习与验收（必做 8 / 选做 3 / 挑战 3 / 验收 / 自检 8 题 / 用时 / 下一章问题 / 主流做法）。
- 新增生成章 `book/track-b/13-monitoring-mlops.qmd`：共享段取当前 `body.qmd`（md5 与 `body.qmd` 一致）。
- 新增 `code/shiguang/track-b/b13/`：`mlops_review.py`（`run`/`defects`/`model-review`，`--keep-model-review`、`--stages` 单阶段）、`practice.py`（4 个 B 侧 TODO）、`tests/test_b13.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`pyproject.toml`、`requirements.txt`、`.gitignore`。
- `book/track-b/_quarto.yml` 只加一行 `- 13-monitoring-mlops.qmd` 供本地预览；不改主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`、`index.qmd`、`modules.json`。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`quarto render`/`build_track_common.py --check` **未运行**；仅用 `grep`/`sed`/`md5sum` 静态核对：生成章共享段与 `body.qmd` sha256 一致、方向名/裸章号/手写图表号扫描、字数粗算（第 1 轮记录：去代码块、去章首口径正文约 8,259 CJK，全文 8,920；第 2 轮仅小幅文字修正，未重新计数，以调度方统计为准）。

## 我查了什么

- 核对任务书与四条裁决：B 侧映射两处（§1 与章首 callout）、实际夹具口径（小样本 `ok_with_skip` 退 1；`trace` 缺陷 `failed` 六项：`required_fields`、`allowed_values`、`timestamps`、`durations`、`parent_links`、`parent_child_time_order`；错误预算用 `alerts` 的 `slo_observations`；`alerts` 默认重复规则同时静默所以通知是 `suppressed_by_silence`；“数据管道章”= B1）、薄封装三模式与 `--keep-model-review` 语义、B8/B10 回链边界与 §1 不出现案例名。
- 第 1 轮修改（按主编审核与试读意见）：公共 `body.qmd` 因三册共用，本轮在公共源与 B13 共享段同步修正：`drift` 小样本顶层 `ok_with_skip`（退出 1）；`trace` 缺陷日志列出实际六个 `failed` 项（`durations` 对应 `end_ts` 早于 `start_ts`，`reversed_time` 是 Span 名不是检查 ID）；“数据管道章”补“本册对应章见章首前置”；“让门禁非零退出”改为“`status="fail"` 且退出码 1（非零即未通过，不是系统故障）”；`alerts` 去重与静默的关系写明（默认夹具重复规则同时静默，输出 `suppressed_by_silence`）；安装注释改为先 `cd` 再建 venv/装依赖；Trace 节补无工具循环服务的对应样例。wrapper 的 L1/L2 分层摘要、必做 1–4 层级、L1/L2 验收与 `body.qmd` 分节层级对齐；`practice.py` 的 `version_pointers_consistent` docstring 补齐 `seed`/`command`/`result_path` 与占位值规则，测试加断言；`b13/README.md` 安装注释与退出码预期同步。同步重建 C5 生成章共享段（`build_track_common.py --check` 待调度方实跑）。
- 第 2 轮修改（按主编审核与试读意见）：公共 `body.qmd` §6 正常夹具“未漂移（`status="ok"`）”改为“未漂移，但默认未提供 `--labels` 时 `label_quality` 为 `skip`，顶层 `status="ok_with_skip"`、退出 1；只有提供覆盖率达标标签夹具后才可能出现 `status="ok"`”；§8 `alerts` 行改为“无 firing 时 0；firing/预算耗尽/观测不足 1（默认夹具含 `MX-rule-error-rate` firing，预期 `fail`、退出 1）”，`drift` 行改为“未漂移但缺标签 `ok_with_skip` 1；漂移/小样本 1”；同步到 B13 与 C5 生成章共享段。`wrapper-b.qmd` 章首层级摘要改用可见章节号（13.2–13.3、13.4、13.5、13.10；13.6–13.9、13.11）；验收 L1 改为“能说清前两概念簇……知道第三簇的名称与位置”。`practice.py` TODO 3 docstring 补 `seed` 必须为数字（非 bool）；`tests/test_b13.py` 增 `seed="seventeen"` 失败断言。公共 `code/shiguang/common/monitoring-mlops/README.md` 的 `drift` 行、`alerts` 行与小样本夹具说明同步为 `ok_with_skip` 口径。`b13/RUNS.md` 与 `review-record.md` 的旧限制已更新：公共 `body.qmd` 与 B13 共享段已同步修正，旧差异已消除。
- 核对公共 `main.py` 参数与输出字段，使 `_build_args` 与六子命令一一对应。
- 核对公共夹具字段：`fixture_mlops_bundle_ok/bad.json` 版本指针字段、`fixture_drift_small_sample.csv` 行数与 `min_samples=10`、`fixture_quality_labels_delayed.json` 覆盖率不足触发 `skip`。

## 发现与已知限制

- 公共 `body.qmd` 的“小样本夹具整项 `skip`”、正常夹具 `status="ok"`、`alerts` 退出码表、`README.md` 的 `drift` 行与旧限制均已在第 1–2 轮同步修正（公共源与 B13/C5 共享段一致），旧差异已消除。
- 本机未验证项：macOS/Linux、远端 CI、浏览器渲染、真实平台（L3）。
- 第 2 轮新增：`alerts` 默认夹具 `MX-rule-error-rate` 预期 `fail`、退出 1 已写进 `body.qmd` §8 表与公共 `README.md`；`drift` 默认正常夹具缺失标签时 `ok_with_skip` 已写进正文与 README。运行类检查仍**待调度方实跑**。

## 结论

wrapper、生成章、`b13` 薄封装与练习已落盘；共享段与公共 body 一致；静态核对通过；运行类检查待调度方复跑。
