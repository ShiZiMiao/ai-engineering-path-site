# B3 运行记录

> 2026-12-24 调度方最终实跑（第 6 轮双审通过后，`stage=done`；Windows `.venv` Python 3.12，CPU-only，离线；numpy 2.5.5）。合成演示/测试夹具，不是数据集，不用于业务读数/不进入案例圣经。

## 实跑结果（在 `code/shiguang/track-b/b03/`）

| 命令 | 结果 |
|---|---|
| `python main.py check` | 退出码 0；`chain_ok=true`、`bandit_ok=true` |
| `python main.py chain --model lr` | 退出码 0；四阶段计数/指标/切片与曝光（`new_item_exposure=86`、`new_item_share=0.215`、`diversity=0.6225` 等） |
| `python main.py chain --model fm` | 退出码 0；FM 对照（`new_item_exposure=88`、`new_item_share=0.22`、`diversity=0.63`） |
| `python main.py chain --model lr --fault popularity_only` | 退出码 0；故障注入有效：`new_item_exposure=0`、`new_item_share=0.0`、`diversity=0.6` |
| `python main.py chain --model lr --fault kill_new_items` | 退出码 0；冷启动商品曝光掉零（`new_item_exposure=0`、`new_item_share=0.0`、`diversity=0.660625`） |
| `python main.py models` / `python main.py bandit` | 退出码 0（无报错） |
| `python -m pytest -q` | 11 passed、5 skipped（练习 TODO 默认 skipped） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 14 files already formatted / 退出码 0 |
| `quarto render book/track-b` | 通过（`_book/index.html`、`_book/03-recommender-system.html` 生成） |

修复记录：`pipeline.py` 的 `train_rows` 特征字典漏了 `clicked` 标签导致 `models.fit` KeyError，已补 `"clicked": row["clicked"]`；`ruff format` 自动整理。修复后 `check`、`chain`、`pytest` 全部通过。

## 字数与未验证

- `scripts/count_cjk.py book/track-b/03-recommender-system.qmd`：终稿正文 **8290** 字（≤8300）；`preflight` 通过。
- 未验证：真实业务数据/线上流量效果；生成式推荐/LLM 推荐真实模型调用；macOS/Linux、远端 CI、浏览器深浅图/Mermaid 目检、干净环境重装依赖。
- 读数均为合成教学数据，不构成业务收益承诺。
