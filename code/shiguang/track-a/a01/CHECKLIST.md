# A1 检查清单

> 用途：读者侧与作者/调度方分开；未跑项如实标“未跑/待调度方实跑”。

## 读者侧（L1/L2）

- [ ] 已按 README 建 venv（可选）并运行 `python main.py data`；`summary.json` 计数一致（60/30、36/12/12、dev20/test10）。
- [ ] 已确认索引范围：全部 60 篇 KB 入索引，`KB.split` 只作元数据；评测只按 `RQ.split`。
- [ ] 能跑 `python main.py ask "SP004 的成色怎么样？"`（`RQ0004`，dev 查询），记录 top-3（`doc_id#chunk_id`、分数）与引用；回答是 1 句答句 + 1 个引用。
- [ ] 能跑 `python main.py eval --split dev`，说出 Recall@3（文档级任一 gold 命中，非标准 IR recall）与 MRR 各衡量什么；说明 test 只评一次、dev 读数不是“真实效果”。
- [ ] 能跑 `python main.py badcases`，对 4 个 badcase 填最早断点/证据/修法方向；区分“检索错”（BC3）和“检索命中但回答错”（BC4）。
- [ ] 能填手写 vs 框架取舍表，写出 A1 选择手写的理由与 A2 引入框架组件的一个条件；不安装框架。
- [ ] 已回答 L1/L2/L3 验收表中自己能独立完成的条目。
- [ ] 本地工程门：`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`。
- [ ] 无密钥、无网络、无真实模型调用；回答与读数标“构造示例/本机合成数据读数”。

## 作者/调度方

- [x] `quarto render`（`book/track-a/` 项目内）通过，A1 出现在目录且自动编号为第 1 章。
- [ ] 图 A1.1/A1.2 浅/深 SVG 在浏览器目检；图 A1.3 Mermaid 按 `flowchart-v2` 渲染正常；track-a 的 `only-light`/`only-dark` 规则可见（theme 配置见 `_quarto.yml`）。
- [x] 第一轮实跑：`data` / `eval --split dev` / `badcases` / `eval --split test`（只跑一次）已回填 `RUNS.md`（2026-12-23）。
- [x] `badcases/report.json` 已是 4 例（解析/切分/检索/回答）；BC1/BC2/BC4 证据锚定实际 top 命中；BC1 `symptom` 无“回答：答：”重复。
- [x] 第 3 轮已按当前数据重跑 `eval --split test`（新一轮），`results/test_eval.json` 已更新（RQ0013 top-3 为 `KB0053/KB0017/KB0018`；汇总 1.0 / 0.8667）。
- [x] 调度方最终实跑：`python main.py data` / `ask "SP004 的成色怎么样？"`（1 句答句 + 1 引用）/ `eval --split dev`（0.7 / 0.6667）/ `badcases`（BC1–BC4）/ `pytest`（7 passed）/ `ruff check .` 通过 / `ruff format --check .`（15 files）/ `python -m compileall -q .`，并已回填 `RUNS.md` 与正文参考读数。
- [x] README、DATA_CARD、正文、`data/kb.jsonl` 四处 `KB`/`RQ`、seed、split、许可、`source_ref` 口径一致（`source_ref` 为“商品 SPxxx”/“退换货规则”，无内部编号）。
- [x] 不发布、不写 `published.txt`、不改主 `book/_quarto.yml`。
