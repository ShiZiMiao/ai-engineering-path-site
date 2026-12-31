# C2 运行记录

> 2026-12-23 调度方最终复核（第 6 轮双审通过后，`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线，无 API key/GPU）。所有夹具/构造文本均为测试夹具，不是数据集。

## 实跑结果（在 `code/shiguang/track-c/c02/`）

| 命令 | 实际结果 |
|---|---|
| `python judge_bias.py` | 退出码 0；输出位置偏差与长度偏差两组构造桩对照（`note` 标明确定性桩、不是真实 LLM、不产出模型能力结论） |
| `python contamination_check.py --eval fixtures/constructed_eval_texts.json --train fixtures/constructed_train_clean.json` | 退出码 0；`hits=[]`（pass） |
| `python contamination_check.py --eval fixtures/constructed_eval_texts.json --train fixtures/constructed_train_overlap.json` | 退出码 0；`hits` 非空（fail，构造重叠命中） |
| `python contamination_check.py --eval fixtures/constructed_eval_texts.json` | 缺 `--train` 输出 `skip` 并写原因“未提供训练文本（--train），跳过污染检查” |
| `python smoke_and_regression.py smoke --config fixtures/smoke_config.json` | 退出码 0；`loss_start=0.691754768`、`loss_end=0.0006624519`、`loss_decreased=true`、`state_sha256` 固定、日志含 seed/steps/lr |
| `python smoke_and_regression.py gate` | 退出码 0；`degraded=[]`、`skipped=[]` |
| `python smoke_and_regression.py gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json` | 退出码 1；`degraded` 非空（模型能力回归门禁按预期失败） |
| `python repro_check.py --manifest fixtures/constructed_repro_complete.json` | 退出码 0；核对通过、`warnings=[]` |
| `python repro_check.py --manifest fixtures/constructed_repro_missing.json` | 退出码 0；输出缺失项/警告（构造缺失样例，测试覆盖） |
| `python -m pytest -q` | 13 passed、1 skipped（`.............s`） |
| `python -m ruff check .` | `All checks passed!` |
| `python -m ruff format --check .` | `10 files already formatted` |
| `python -m compileall -q .` | 退出码 0 |
| 仓库根 `python scripts/build_track_common.py --check` | `ok: 4 shared chapter(s) up to date` |
| 仓库根 `quarto render book/track-c` | 通过（`_book/index.html`、`_book/02-evaluation-system.html` 生成） |

## 字数与未验证

- 终稿生成章（wrapper-c 2029 + 公共 body 6269）`scripts/count_cjk.py`：**8298** 字（≤8300）；第 6 轮双审双方通过。
- 未验证：macOS/Linux、远端 CI（推送后由 `track-c` workflow 验证）、浏览器深浅图/Mermaid 目检、真实 LLM-as-judge/外部评测集（L3 地图）、干净环境重装依赖。
- 口径：§1 只读基础册第 50 章合成评测集说明（240 题、v1/v2 构造输出、40 条双标，明确构造输出不是真实模型推理）；不提前使用后续实验包。
