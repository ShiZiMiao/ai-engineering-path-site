# B1 自检清单

> 派生视图，来源 §6.12，不改源；构造示例/测试夹具，不是数据集。
> 本轮改动后工程门**待调度方实跑**；勾选项为上一轮复跑结果，复跑后按实际更新。

- [x] `python run_checks.py` 退出码 0；`out/check.json` 生成且只含 `pass/fail/skip` 与原因，不写业务读数、不落盘派生数据行
- [x] `schema` 为 `pass`、`distribution` 为 `pass`、`leakage` 为 `skip`（`split_col` 为 null，原因可见）
- [x] `python -m pytest -q` 全部通过（上一轮 9 passed, 4 skipped；本轮改 `tests/test_practice.py` TODO 2 后待复跑）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`：待调度方实跑（上一轮通过）
- [x] `view.py` 只读调用 `ch32/data.py` 的 `generate_users(seed=2032)`；不复制生成器、不改源、不落盘
- [x] `contract.json` 的 `time_col`/`group_col`/`text_col`/`label_col`/`split_col` 均为 `null`
- [x] 600 行、`user_id` 唯一、8 列与 §6.12 一致、无日期列
- [x] 数据卡、README、派生说明三处标“派生视图，来源 §6.12，不改源；教学运行产物”
- [x] `fixtures/constructed_double_label.csv` 与 README 标“构造示例/测试夹具，不是数据集”，标注员甲/乙，不用 A1/A2，无新 ID
- [x] 未与 §6.3 join/对账/合并；未新增字段/ID/seed/切分/标签；不改 `docs/case-shiguang.md`
- [x] `.gitignore` 覆盖 `out/` 与临时产物；无密钥、无网络请求、无大文件
- [x] `book/common/data-pipeline/wrapper-b.qmd` 有且仅有一对共享标记，中间只有空行；不手改 body 与生成章共享段
- [x] §1 只写 §6.12 窗口口径，无被禁用的时间/趋势/埋点类词（固定否定句“不做时间趋势”除外）；无 §6.12/§6.3 join/对账结论
- [x] 未新增 SVG/动画；`book/track-b/assets/images/b01/` 预留不用
- [x] 组装与 render 相关：`build_track_common.py --check` 通过、生成章 8289 字（≤8300）；`quarto render book/track-b` 通过
