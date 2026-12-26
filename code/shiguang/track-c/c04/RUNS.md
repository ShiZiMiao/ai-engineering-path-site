# C4 运行记录

> 2026-12-24 调度方本机实跑（Windows `.venv` Python 3.12，CPU-only，离线；无 GPU/API/Docker/云账号）。所有夹具/示例参数为测试夹具/示例参数，不是报价、不是实测；不进案例圣经/不作为业务读数/验收读数。

## 实跑结果（在 `code/shiguang/track-c/c04/`）

| 命令 | 结果 |
|---|---|
| `python serving_drill.py --mode run` | 退出码 0；`status=ok`，6 阶段全过：`total=6 / ok=6 / fail=0 / skip=0 / error=0`；`baseline` 阶段 `n=12`；`degrade` 阶段 `triggered_steps` 四级、`effective_step=async_or_cache` |
| `python serving_drill.py --mode run --stages config --config ../../common/inference-deploy/fixtures/fixture_config_bad.json` | 退出码 1；`status=fail` |
| `python serving_drill.py --mode run --stages config --config out/does_not_exist.json` | 退出码 2；路径缺失报错 |
| `python serving_drill.py --mode overload` | 退出码 1；`status=fail`（`cost=ok_with_skip`、`capacity=fail`、`degrade=ok` 触发 `queue_wait`；示例过载注入符合预期） |
| `python -m pytest -q` | 8 passed、4 skipped（练习默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 7 files formatted / 退出码 0 |
| 仓库根 `build_track_common.py --check` / `check_track_common.py` | `ok: 6 shared chapter(s) up to date` / 通过 |
| 仓库根 `preflight --volume 方向C --chapter 4` | 通过（生成章 8294 字） |

修复记录：`ruff format` 自动整理 2 文件；无逻辑改动。

## 组装与字数

- 公共源 `book/common/inference-deploy/body.qmd` 6210 字（≤6300）；`wrapper-c.qmd` 2084 字；C4 生成章 `book/track-c/04-inference-optimization.qmd` **8294** 字（≤8300）；第 4 轮双审双方通过。
- `book/common/modules.json` 已登记 `inference-deploy`（A14/B12 pending true，C4 pending false）；`build --check` 通过（6 shared chapters）。

## 未验证

- 真实 vLLM/SGLang/GPU/量化/云端推理/真实压测（L3 地图，未验证可跳过）；成本/容量结果为示例参数算例，不是平台真实价格/性能。
- macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
