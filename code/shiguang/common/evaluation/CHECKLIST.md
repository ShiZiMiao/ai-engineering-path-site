# 公共源 evaluation 自检清单

> 夹具为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。调度方实跑见 `RUNS.md`。

- [x] `python main.py metrics --task classification` 退出码 0，输出 `n`、`confusion`、`metrics`（accuracy/precision/recall/f1/roc_auc）、`unavailable`、`subgroups`；G2 切片为 `skip` 并写原因
- [x] `python main.py metrics --task regression` 退出码 0，输出 mae/rmse/r2/mape 与 `units`
- [x] `python main.py metrics --task ranking` 退出码 0，输出 `k`、`queries`、recall_at_k/mrr/ndcg_at_k 与 `per_query`
- [x] `python main.py metrics --task preference` 退出码 0，输出含 tie 与非 tie 两种胜率口径
- [x] `python main.py agreement` 退出码 0，输出 `raw_agreement`、`p_e`、`kappa`、`disagreements`、`contingency`
- [x] `python main.py interval` 退出码 0，输出各系统 Wilson 区间与配对差值 bootstrap 区间（seed 来自契约）
- [x] `python main.py calibration` 退出码 0，输出分箱、空箱 `skip`、`ece`、`brier`
- [x] `python main.py gate` 退出码 0（pass）；`--candidate fixtures/fixture_candidate_degraded.json` 退出码 1 且 `degraded` 含 `f1`
- [x] `python main.py judge` 退出码 0，输出 stub 与人工一致率/kappa 与顺序翻转率
- [x] 上一轮 `python -m pytest -q` 20 passed（指标、一致率与退化、区间可复现、校准空箱、门禁 pass/fail/skip、stub 偏差、CLI 退出码）；本轮新增 `test_mrr_is_not_truncated_by_k` 后共 21 条，待调度方复跑确认
- [ ] 本轮修改后 `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`：待调度方实跑（上一轮 12 files 通过）
- [x] 夹具文件名、文件头、README、正文首次出现处均标“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”
- [x] 契约无默认 seed/阈值：缺角色、缺阈值、缺 `bootstrap_seed` 报错退出 2；缺容差/方向输出 `skip` 并写原因
- [x] `gate` 退化非零退出；这是模型能力回归评测门禁，不是软件回归测试
- [x] 无密钥、无网络请求、无大文件、无对 `code/shiguang/common/data-pipeline/` 或基础册章节代码的 import
- [x] 文件头与文档标明 stub judge 不是真实 LLM、不产出模型能力结论
- [x] `scripts/check_track_common.py`（`build_track_common.py --check`）的 body 静态检查通过（无 YAML/H1/真实一天/方向名/裸章号/手写图表号）
