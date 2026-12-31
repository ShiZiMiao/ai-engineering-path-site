# C1 运行记录

> 2026-12-23 调度方本机最终实跑（Windows，`.venv` Python 3.12，CPU-only，降级路径 B 调用基础册 ch47 `corpus.py`；无网络/GPU/API key）。

## 最终实跑结果（2026-12-23 19:35）

| 命令（在 `code/shiguang/track-c/c01/`） | 结果 |
|---|---|
| `python p2_readonly.py` | `raw=12000 license_dropped=1200 clean_dropped=600 exact_dropped=600 near_dropped=1200 final=8400 train/val/test=6720/840/840 seed=2041` |
| `python slice_manifest.py --out-dir out` | 9 项测试：`schema=pass, license=pass, pii=pass, split_disjoint=pass, exact_split_overlap=pass, near_split_overlap=pass, contamination=skip, counts=pass, ngram_overlap=pass`；`out_dir: out`；退出码 0 |
| `out/checks.json` | 顶层 `skipped` 说明 `contamination` 无外部评测集；`ngram_overlap` train-val≈0.2687、train-test≈0.2701（模板重叠，不是切分泄漏） |
| `python -m pytest -q` | `5 passed, 1 skipped`（练习默认 skip；含新增污染/近重复负例与退出码 2 测试） |
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `9 files already formatted` |
| `python -m compileall -q .` | 退出码 0 |
| 仓库根 `python scripts/build_track_common.py --check` | `ok: 2 shared chapter(s) up to date` |
| 仓库根 `quarto render book/track-c` | 通过（`_book/index.html` 生成；修复 `book/track-c/theme/track-components.scss` 缺失 `/*-- scss:rules --*/` 层标记后） |

## 口径与边界

- 语料只读派生自基础册第 47 章《P2 小 GPT》的 P2 教学语料，不改源行/读数；临时快照在系统临时目录生成并清理；`out/` 与临时语料不进 git、不发布。
- `exact_overlap=0`、`near_split_overlap=pass`、`split_disjoint=pass`；`ngram_overlap` 约 0.269/0.270 属模板复用重叠，需在正文/数据卡说明“需抽样复核”。
- 公共包 `--corpus p2` 适配器尚未落地时，当前走降级路径 B（只读基础册 `code/shiguang/foundation/ch47/corpus.py`）；基础册路径缺失时返回退出码 2。

## 未验证

- 公共包 `--corpus p2` 主路径适配器（未实现；降级路径 B 已实跑）。
- macOS/Linux、远端 CI。
- 浏览器浅/深图与 Mermaid 目检。
- `p2_readonly.py` 在基础册 `ch47/corpus.py` 缺失时的退出码 2 路径由测试覆盖，未单独在真实缺文件环境触发。
