# C1 CHECKLIST

- [x] `py -3.12 -m venv .venv` 建环境并激活（调度方用仓库 `.venv` 复跑）
- [x] `python -m pip install -r requirements.txt`（使用仓库 `.venv`；干净环境重装未验证）
- [x] `python p2_readonly.py`：`raw=12000 license_dropped=1200 clean_dropped=600 exact_dropped=600 near_dropped=1200 final=8400 train/val/test=6720/840/840 seed=2041`
- [x] `python slice_manifest.py --out-dir out`：`checks: schema=pass, license=pass, pii=pass, split_disjoint=pass, exact_split_overlap=pass, near_split_overlap=pass, contamination=skip, counts=pass, ngram_overlap=pass`；`out_dir: out`；退出码 0
- [x] `out/manifest.json`：来源基础册第 47 章《P2 小 GPT》的 P2 教学语料、seed=2041、split 计数与 `stats` 一致、含 split SHA-256、`note` 写明不是后续继续预训练与对齐实验包
- [x] `out/stats.json`：raw/各掉量/final/train/val/test/seed/阈值/overlap 齐全
- [x] `out/checks.json`：9 项含 `near_split_overlap` 与 `contamination=skip`，顶层 `skipped` 有原因；`ngram_overlap` train-val≈0.2687、train-test≈0.2701 已解释
- [x] `out/DATA_CARD.md`：数据测试行写“无 fail（含 1 项 skip：contamination）”；许可 `synthetic-a`/`synthetic-b` 与“数据许可：待确认 / 教学示例”；显式跳过；来源/字段/规模/切分/seed/偏差/不适用/维护命令齐全
- [x] `python -m pytest -q`：`5 passed, 1 skipped`（含污染/近重复负例、退出码 2 测试；练习默认 skip）
- [x] `ruff check .`（All checks passed!）、`ruff format --check .`（9 files already formatted）、`python -m compileall -q .`（退出码 0）通过
- [x] `python scripts/build_track_common.py --check` 0 diff；`quarto render book/track-c` 通过（修复 theme scss 层标记后）
- [x] `out/` 与 `*.jsonl` 不进 Git；临时语料已清理
- [x] `review-record.md` 已更新；未验证项（macOS/Linux/CI、浏览器目检、公共包 `--corpus p2` 主路径）如实标注
