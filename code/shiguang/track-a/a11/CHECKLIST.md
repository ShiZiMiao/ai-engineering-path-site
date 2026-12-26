# A11 自检清单

> 派生视图，来源 A10 构造用量日志，不改源；构造示例/测试夹具，不是数据集。
> 工程门与 render 未在作者环境实跑前标“待实跑/未验证”；实跑后按实际更新。

- [ ] `python view.py` 输出 `source`/`rows`/`columns`，不落盘数据文件
- [ ] `python run_checks.py` 退出码 0；`schema=pass`、`distribution=pass`、`leakage=skip`（`split_col` 为 null，原因可见）
- [ ] `python run_checks.py --fixture` 退出码 0；三类 `pass`；`ledger` 恒等式成立
- [ ] `python -m pytest -q`：除 `practice` 4 个 skipped 外全部通过
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .` 通过（待实跑）
- [ ] `view.py` 只读 A10 `usage_log.json`；不改源、不复制、不落盘数据行；字段/行数与来源一致
- [ ] `contract.json` 的 `time_col`/`text_col`/`label_col`/`split_col` 为 `null`，`id_col=request_id`、`group_col=tenant`；`field_mapping` 写明 A5 `tenant_id`、A10 `tenant`、夹具 `rec_id`/`group_id` 的对应
- [ ] 数据卡、README 与派生说明三处标“派生视图，来源 A10 构造用量日志，不改源；教学运行产物”
- [ ] `fixtures/fixture_request_log.csv` 在文件头、README、数据卡、正文四处标“构造示例/测试夹具，不是数据集”；使用 `FX` 前缀
- [ ] `fixtures/constructed_double_label.csv` 16 行、标注员甲/乙，不出现 `A1/A2`；标“不是数据集”；正文同时点明公共包 `fixtures/fixture_double_label.csv`（10 行）与各册练习的 `constructed_double_label.csv`（16 行）都只是构造示例、行数字段不同不要混用
- [ ] 未引用 `p4/data.py`，未新增案例圣经条目，未新增字段/ID/seed/切分/标签
- [ ] `.gitignore` 覆盖 `out/`、`.venv/`、缓存；无密钥、无真实 PII、无网络请求、无大文件
- [ ] `book/common/data-pipeline/wrapper-a.qmd` 有且仅有一对共享标记、中间只有空行；不手改生成章共享段；`body.qmd` 与 B1/C1/A11 共享段已同步（第 5 轮写入后即刻复核：`grep -c "见 C1 章"`、`上一节` 在 body 与 A11/B1/C1 均为 0；双标表句已写明公共包 10 行与 A11 16 行；LF 归一后 `body.qmd` 与三册共享段 md5 一致 `e50985c6…`，`python scripts/build_track_common.py --check` 待调度方实跑）
- [ ] wrapper 无内部案例编号、方向名、裸章号、手写图表号、方向内别册 ID；不新增 SVG、不建 `book/track-a/assets/images/a11/`
- [ ] L1/L2 层级说明、必做标签与验收一致：注入故障看红与修复为 L1（必做 4）、L1 验收含注入修复；L2 为双标 kappa 与仲裁、数据卡/复现清单、工程门
- [ ] 必做命令路径可直接照抄：`python -m compileall -q .`、`python scripts/build_track_common.py --check`（仓库根）、公共包命令在 `code/shiguang/common/data-pipeline/` 下用 `..\..\track-a\a11\fixtures\...` 相对路径；必做 4 重跑 `check` 带 `--contract ..\..\track-a\a11\fixtures\fixture_request_log_contract.json`
- [ ] 字数：wrapper（§1 + 章末）≤2,199、全章 ≤8,300 CJK（待 `count_cjk.py` 复核）
- [ ] 预览/CI：`11-data-pipeline-annotation.qmd` 已加入 `book/track-a/_quarto.yml` 的 `chapters`；`a11` 已加入 `.github/workflows/track-a.yml` 依赖安装与离线循环；未改 `_quarto-publish.yml`、`index.qmd`、主 `book/_quarto.yml`、`published.txt`
- [ ] `python scripts/build_track_common.py --check` 0 diff、`python scripts/check_merged_numbering.py` 通过、`quarto render book/track-a` 通过（待实跑）

## 未验证 / 已知项

- 远端 CI、macOS/Linux、干净环境重装：未验证。
- 真实日志平台、真实标注平台、Spark/分布式：未运行/未验证（只给地图，不安装、不接入）。
- Mermaid/表格渲染视觉目检：未验证（待本地 render 后人工确认）。
- 本轮修改后 `pytest`/`ruff`/`format`/`compileall`/`python scripts/build_track_common.py --check`/`quarto render`/`count_cjk.py` 均待调度方实跑，`RUNS.md` 不预填读数。
- 第 5 轮在公共源 `book/common/data-pipeline/body.qmd:104/:126` 修改双标表句与「上一节」，并同步 A11 `:140/:162`、B1 `:142/:164`、C1 `:141/:163`（本轮写入后复核 `grep -c` 为 0、md5 一致 `e50985c6…`；此前第 2–4 轮记录曾与磁盘不一致，本轮已按实际改实），请主编确认该跨册共享源修改是否认可。
