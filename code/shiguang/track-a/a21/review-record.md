# A21 review record

> 写作环境未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 本次运行记录

- 写作会话（2026-12-27）：`python main.py concepts|scenarios|expression|summary|check`、`python -m pytest -q`、`python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`、`python scripts/count_cjk.py`、`quarto render book/track-a` **未运行**，待调度方实跑后回填命令、结果、退出码与日期。

## 意图

为方向 A 第 21 章（A21）《面试：本方向八股与业务场景》新增独立终章 `book/track-a/21-interview-a-track.qmd`、2 组浅/深 SVG、离线教学代码 `code/shiguang/track-a/a21/` 与 `GLOSSARY.md` 真新词；不走公共源，不改 `book/common/`、公共代码、其他章与 `docs/case-shiguang.md`。

## 改动

- 新增 `book/track-a/21-interview-a-track.qmd`：YAML `crossref`、H1 `# 面试：本方向八股与业务场景`、轻量章首 + 折叠 callout、§1“这份工作的真实一天”、§2–§7 正文、§8 L3 地图、章末练习与验收（必做 7 / 选做 3 / 挑战 3 / 验收 L1/L2 / 自检 8 题 / 用时 / A 册收束 / 主流做法与官方入口）。
- 新增 `book/track-a/assets/images/a21/`：`fig-a21-1-question-to-answer-{light,dark}.svg`、`fig-a21-2-scenario-steps-{light,dark}.svg`（2 组浅/深，无动画）。
- 新增 `code/shiguang/track-a/a21/`：`interview_a.py`、`main.py`、`practice.py`、`fixtures/`、`tests/test_a21.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`DATA_CARD.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 预览挂载（仅预览与 CI，不发布）：按 A20 先例更新 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 目录、`.github/workflows/track-a.yml`（安装依赖与 A1–A21 循环）；新术语追加到 `GLOSSARY.md` 标 A21 归属（仅 `混合追问`，以及作为命名概念保留的 `场景七步`、`问题域地图`），并追加 A21 边界说明段；未动主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`，未改案例圣经，不发布。

## 五条裁决落实

1. 前缀与枚举：`CQ`/`SQ`/`EQ`；7 类问题域、6 类场景、4 类领域题、`allowed_steps` 5 值、`required_steps` 3 值、`min_steps` 4 照用；`AB`/`AS`/`AF` 不用；`contract.json` 按此落盘，阶段 `status` 四值与条目 `answered`/`partial`/`unverified` 分开；红线词/过度声称词只在被检字段与契约检查词，不进 `_notice` 与说明文字；`README.md` 写清前缀口径与不引用 `track-b/b17`。
2. L3：§8 四行（技术面/项目面深挖/系统设计开放题回链 E5/远程与现场环境）+ 在线笔试、ATS 两行回链上一章 L3 地图；表前一句回链上一章 L3 地图并说明技术面/项目面是上一章“面试流程”行的细化；不重列录用流程与招聘平台；全文无内推、薪资、面经原文。
3. 术语：交付时单列 `GLOSSARY.md` 追加清单，只列真新词；同名词首次出现按名称回链，不重复定义；“A 方向领域表达与证据对齐”在正文只作 A21 的限定说法，不作独立词条。
4. 终章收束：在 `### 用时 {.unnumbered}` 后的 `**A 册收束**` 段写 2–3 句，文字以定稿就业验收与附录《就业竞争力地图》为准，不加自评、不加跨册桥接。
5. 官方入口：放在章末“本章写作时的主流做法”处，三个链接后跟“仅作概念学习入口，不作面试题库或公司结论”。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**；仅静态核对与人工走查：
  - 逐段核对正文引用的 `@fig-`/`@tbl-` 标签与定义一一对应（`@tbl-a21-1..6`、`@fig-a21-1..2`）。
  - 静态走查 `fixtures/` 与 `interview_a.py` 规则、`main.py` 子命令、`practice.py` 5 个 TODO 与 `tests/test_practice.py` 断言口径一致；`main.py check` 的 9 项判据与夹具缺陷一一对应。
  - 静态核对：正文不写内部案例编号、方向名、裸章号、手写图表号；不 import A1–A20 或 `track-b/b17`；不出现其他章夹具文件名与路径；正文示例不出现挂到发布助手/工单 Agent 的具体读数。

## 我查了什么

- 核对五条裁决落实见上节。
- 核对数据边界：`fixtures/` 全部带 `_notice`，无 `GEN_SEED`、无运行时生成，前缀 `CQ`/`SQ`/`EQ`，七类 topic、六类 scenario_type。
- 核对篇幅：以 `count_cjk.py` 实跑为准（未运行，待回填）；按章节预算静态控制。

## 发现与已知限制

- 沙箱未执行命令，`pytest`/`ruff`/`compileall`/`quarto render` 与字数统计待调度方实跑回填。
- 真实面试环节、在线评测、ATS 与招聘/录用流程属 L3 地图，未实现、未验证。
- 截图为人工检查项，未在浏览器中目检双主题渲染。

## 结论

改动口径已在正文、SVG、a21 代码、夹具、测试与文档中对齐；本环境未执行命令，工程门、字数与 render 待调度方实跑后回填。
