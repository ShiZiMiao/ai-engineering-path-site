# B4 运行记录

> 2026-12-24 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线；numpy）。合成数据/测试夹具，不是数据集，不用于业务读数/不进入案例圣经。

## 实跑结果（在 `code/shiguang/track-b/b04/`）

| 命令 | 结果 |
|---|---|
| `python main.py check` | 退出码 0；各阶段检查 `*_ok`（含 `online_learning_runs: true`） |
| `python main.py platform` / `skew` / `pit` / `online` | 各子命令退出码 0（无报错） |
| `python -m pytest -q` | 13 passed、6 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 17 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向B --chapter 4` | 通过（8276 字） |
| 仓库根 `quarto render book/track-b` | 通过（`_book/index.html`、`_book/04-feature-platform.html` 生成） |

修复记录：`ruff format` 自动整理 5 文件；第 1 轮阻塞后补充特征时点/在线学习等内容并按审核意见改稿；无未解决失败。

## 字数与未验证

- `scripts/count_cjk.py book/track-b/04-feature-platform.qmd`：终稿正文 **8276** 字（≤8300）。
- 未验证：真实特征平台/流处理引擎/在线学习服务、真实业务数据与线上流量（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
- 读数均为合成教学数据，不构成业务效果承诺。
