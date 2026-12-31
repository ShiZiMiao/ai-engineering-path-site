# inference-deploy 公共源运行记录

> 2026-12-24 调度方本机实跑（Windows `.venv` Python 3.12，CPU-only，离线；纯标准库；无 GPU/API/Docker/云账号）。夹具为测试夹具，不是数据集；成本/容量参数为手写示例参数，不是报价、不是实测，不进案例圣经/不作为业务读数/验收读数。

## 实跑结果（在 `code/shiguang/common/inference-deploy/`）

| 命令 | 结果 |
|---|---|
| `python main.py baseline --input fixtures/fixture_baseline_ok.csv` | 退出码 0；`status=ok` |
| `python main.py baseline --input fixtures/fixture_baseline_tail.csv` | 退出码 1；`status=fail`（尾部慢请求/超时被门禁捕获） |
| `python main.py cost --params fixtures/fixture_cost_params.json` | 退出码 0；`status=ok`（示例参数算例，非报价） |
| `python main.py capacity --scenario fixtures/fixture_capacity_scenario.json` | 退出码 0；`status=ok` |
| `python main.py config --config fixtures/fixture_config_ok.json` | 退出码 0；`status=ok` |
| `python main.py config --config fixtures/fixture_config_bad.json` | 退出码 1；`status=fail` |
| `python main.py degrade --thresholds fixtures/fixture_degrade_thresholds.json` | 退出码 0；`status=ok` |
| `python main.py select --scenarios fixtures/fixture_select_scenarios.json` | 退出码 0；`status=ok` |
| `python main.py --help` | 列出 6 个子命令：`baseline/cost/capacity/config/degrade/select` |
| `python -m pytest -q` | 39 passed |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 13 files already formatted / 退出码 0 |

修复记录：删除 `cost.py` 未使用的 `units` 局部变量（F841）；`ruff --fix` 整理 `main.py` import 排序；`ruff format` 整理 2 文件。

## 组装与字数

- `book/common/inference-deploy/body.qmd` 6210 字（≤6300 目标）；`wrapper-c.qmd` 2084 字；C4 生成章 8294 字（≤8300），第 4 轮双审双方通过。
- `book/common/modules.json` 待 C4 wrapper 落盘后登记 `inference-deploy`（A14/B12 pending true，C4 pending false）。

## 未验证

- 真实 vLLM/SGLang/GPU/量化/云端推理/真实压测（L3 地图，未验证可跳过）；成本/容量结果只是示例参数算例，不是平台真实价格或实测性能。
- macOS/Linux、远端 CI、浏览器目检。
