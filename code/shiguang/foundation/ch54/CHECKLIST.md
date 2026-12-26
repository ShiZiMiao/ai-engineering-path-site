# CHECKLIST：第 18 章交付检查

> **收尾状态（2026-12-23）**：工程门与实跑结果以同目录 RUNS.md（若有）、README 与 `.github/workflows/` 的 CI 记录为准；本次已核对 CI 最新结论为 success，正文不写 CI/仓库实现状态。以下旧“待调度方实跑/未完成”字样保留作历史快照时，以本行为准。

## 数据与口径

- [x] `docs/case-shiguang.md` §6.22 已登记；`DATA_CARD.md` 与正文数字已核对（400/100/60-20-20、399、50k×128、64 簇、seed 1801/1802/1803）。
- [x] 表 18.2/18.4/18.5、消融与权重已按 2026-12-15 本机实跑回填；未使用 smoke 数字。
- [ ] 400 条数据行（不是 401）；100 族；60/20/20 = 240/80/80。
- [ ] 400 条语料 / 80 条 test 查询 / 399 候选（排除自身）；与第 53 章 79 池不直接比。
- [ ] ANN 50,000×128 / 64 个生成簇 / 200 查询 / `nlist=100`；64 簇 ≠ `nlist`。
- [ ] 64 维句向量 ≠ 128 维 ANN 向量 ≠ 768 维算术示例。
- [ ] 50k 只测 ANN 重合率/延迟/内存，不测语义相关性。
- [ ] 不写价格/平台规模/真实商品；不把 400/50k 外推百万级。

## 代码

- [ ] `prepare` 默认 `../ch17`，`--ch17-dir` 可覆盖；`Path.exists()` 检查、400 行/64 维/三键校验。
- [ ] 缺失或 shape 不符时非零退出，提示 `cd ../ch17 && python main.py data && python main.py train`（不是 `--smoke`）。
- [ ] 不 import 第 53 章代码；编码器/分词最小逻辑复制并在 README 注明。
- [ ] `--smoke` 只用 hash，写 `results/smoke/`，打印 `SMOKE: hash embedding, not ch17 model`。
- [ ] `ann`/`hybrid`/`rerank` 可跑；CSV 字段固定。
- [ ] 重排特征不含 `family_id`/`is_accessory`/`confusable_with`；train/val/test 分工正确。
- [ ] 必须报无重排基线、oracle recall@50、每条查询延迟；读数不利照实写。

## 图表

- [ ] 图 18.1 Mermaid `flowchart LR`，`{mermaid}`，渲染后按 flowchart-v2/SVG 视觉检查。
- [ ] 图 18.2/18.3/18.4 为 light/dark SVG 对，放 `book/assets/images/ch54/`，正文 `.only-light`/`.only-dark` 成对引用。
- [ ] 图 18.4 图注写明 cross-encoder 仅概念对照、未实现。
- [ ] 不做动画；IVF 用静态图 + 参数表。
- [ ] 表 18.1–18.8 编号连续；正文引用无悬空。

## 工程（见 RUNS/CI 记录（2026-12-23 核验））

- [ ] `ruff check .`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `ruff format --check .`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `python -m compileall -q .`：见 RUNS/CI 记录（2026-12-23 核验）。
- [ ] `pytest`：见 RUNS/CI 记录（2026-12-23 核验）；网络/L3 测试默认跳过。
- [ ] `.github/workflows/ch54.yml` **真实存在**：见 RUNS/CI 记录（2026-12-23 核验） CI（不是只在清单里写）。
- [ ] README 含 Windows PowerShell 安装/运行、第 53 章前置命令、未验证项。
- [ ] `DATA_CARD.md`/`RUNS.md`/`review-record.md` 齐全；读数已回填，工程门以 RUNS/CI 记录为准。

## 文档同步

- [ ] `book/_quarto.yml` 已加本章。
- [x] 已加入 `_quarto-publish.yml` / `published.txt`（线上已发布）。
- [ ] `GLOSSARY.md` 补 ANN/IVF/BM25/RRF/成对特征重排器/nDCG 等；修正 cross-encoder 出处。
- [ ] `DEPENDENCIES.md` 加第 18 章行，覆盖到 1–18。
- [ ] `STYLE.md` 登记 `ch54` 与图号。
- [ ] 新文件纳入 git；`review-record/chl18.md` 按 G8 写。

## 终读

- [ ] 399 vs 79 候选池没有混。
- [ ] 64 vs 128 vs 768 维没有混。
- [ ] 成对特征重排器没有叫成 cross-encoder。
- [ ] RAG 只出现在边界/回链，没有写成闭环。
- [ ] 不写“效果更好”“生产可用”“百万级实测”。
