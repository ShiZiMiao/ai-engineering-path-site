# A2 完成自检清单

> 第 1 轮审核修改后：本轮改了 `rerank.py`（bigram 覆盖）、新增 `demo.py`/`main.py cases`、正文与文档、
> CI；第 2 轮改了 `chunk.py`（超长结构单元不硬切）、`main.py`（`--strategy` 一致化、默认读 config）、
> 正文/README/tests。修改后的工程门与读数**待调度方实跑**（见 `RUNS.md`）。未验证项（render/浏览器/L3 真实依赖/macOS/CI）如实保留。

| 门 | 检查 | 状态 |
|---|---|---|
| G1 结构 | 章号/H1 `# RAG 工程化`、前置（第 20/28/51 章已修正）、7 编号节 + 1 unnumbered 章末块、跨章引用与已确认方案一致 | 通过（静态核对）；`_quarto.yml` 与 `_quarto-publish.yml` 均已列入 A2 |
| G2 代码 | `python main.py data/parse/chunk/index/ask/eval/compare/bench/cases`、`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` | 第 1 轮（修改前代码）调度方实跑通过（5 项主命令 + 11 passed，见 RUNS.md）；**本轮修改后待调度方实跑** |
| G3 事实 | 数据只复用 A1（60/30、seed 3001/3002、dev20/test10；4 条退换货规则、8 件商品）；不新增事实/字段/ID/gold；BC2 事实已改回 `KB0018 在 top-3=False`、命中碎片 `KB0049#c02`/`KB0049#c03`；切片组名 `faq`/`faq+policy`/`product`；重排四特征互不相同 | 通过（静态核对）；读数待本轮实跑回填 |
| G4 教学 | 概念簇 3 个（C-A2-1/2/3）；L1→L2→L3；无“显然/易得/众所周知”；三策略同读数已如实说明；练习分必做/选做/挑战 | 通过（静态核对） |
| G5 一致 | 术语（标准 Recall@K vs A1 专用口径，GLOSSARY 补 A2 术语）、案例字段、代码风格、README/DATA_CARD/RUNS 口径一致；读者侧去内部出处 | 通过（静态核对） |
| G6 工程 | 类型注解、logging、config、pytest、README/DATA_CARD/RUNS/CHECKLIST/review-record；`track-a.yml` 已加 A2 步骤 | 通过（静态核对）；CI 与修改后实跑**待调度方实跑** |
| G7 时效/算力 | 工具层给官方链接并标“写作时主流做法”；CPU-only、离线、无 API/GPU；无 Docker 降级路线与 A13 生产路线写清 | 通过（静态核对；L3 适配层未安装未验证） |
| G8 AI 审查 | review-record 已按固定字段重写（意图/改动/我跑了什么/我查了什么/发现/结论/残余风险）；未实跑项如实标“未验证” | 通过（静态核对） |

## 已知未验证 / 待回填

- 本轮修改后的 `data/parse/chunk/index/ask/eval/compare/bench/cases`、`pytest`、`ruff`、`format`、`compileall`：**待调度方实跑**。
- `quarto render book/track-a` 预览与浏览器目检、Mermaid/图注、浅/深色图匹配：**待调度方实跑**。
- 字数（`scripts/count_cjk.py book/track-a/02-rag-engineering.qmd`）：本轮补充后**待调度方实跑复核**。
- macOS/Linux、远端 CI、干净环境重装依赖：未验证。
- L3：sqlite-vec/Chroma、真实嵌入/cross-encoder/LLM judge、真实 PDF/OCR：未验证/未安装。
