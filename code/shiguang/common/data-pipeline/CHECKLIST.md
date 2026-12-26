# 公共源 data-pipeline 自检清单

> 夹具为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。

- [ ] `python main.py clean-dedup-split` 退出码 0，`runs/fixture-output/ledger.json` 生成；台账含 raw/clean/dedup_exact/dedup_near/split/final/dropped
- [ ] `python main.py check` 退出码 0，`schema`/`distribution`/`leakage` 均非 `fail`；`skip` 项能在 `skipped` 里看到原因
- [ ] `python main.py check --input fixtures/fixture_timestamp_leak.csv` 退出码 1，reasons 覆盖精确重复/近重复/分组重叠/时间顺序/禁止特征
- [ ] `python main.py kappa` 输出 `raw_agreement`、`p_e`、`kappa`、`contingency`
- [ ] `python main.py tests` 退出码 0
- [ ] `python -m pytest -q` 全部通过（软件测试 + 数据测试 + skip 语义 + CLI 退出码）
- [ ] `python -m ruff check .` 通过（未安装则记为未验证）
- [ ] `python -m compileall -q .` 通过
- [ ] 夹具文件名、文件头、README、正文首次出现处均标“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”
- [ ] 契约无默认 seed/切分；缺 `split.seed`/`split.by`/`split.ratios` 报错退出 2
- [ ] 无密钥、无网络请求、无大文件、无对 `code/shiguang/foundation/` 的 import
- [ ] `scripts/check_track_common.py` 的 body 静态检查通过（无 YAML/H1/真实一天/方向名/裸章号/手写图表号）
