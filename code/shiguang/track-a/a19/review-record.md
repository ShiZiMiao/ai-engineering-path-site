# A19 review record

> 写作环境未获命令执行授权（沙箱禁止执行属常态），`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**，**待调度方实跑**，见 `RUNS.md`。

## 本次运行记录

- 待调度方在 `code/shiguang/track-a/a19/` 实跑后回填命令、结果、退出码、未验证项与日期；本节当前留空占位。

## 意图

为方向 A 第 19 章（A19）《上线、复盘与作品集》新增独立章 `book/track-a/19-launch-retro-portfolio.qmd`、2 组浅/深 SVG 与离线教学代码 `code/shiguang/track-a/a19/`；不走公共源，不改 `book/common/`、公共代码、其他章与 `docs/case-shiguang.md`。

## 改动

- 新增 `book/track-a/19-launch-retro-portfolio.qmd`：YAML `crossref`、H1 `# 上线、复盘与作品集`、轻量章首 + 折叠 callout、§1“这份工作的真实一天”（承接 A18 章末问题）、§2–§7 正文、§8 L3 地图、章末练习与验收（必做 7 / 选做 3 / 挑战 3 / 验收 L1/L2 / 自检 8 题 / 用时 / 下一章问题 A20 / 主流做法）。
- 新增 `book/track-a/assets/images/a19/`：`fig-a19-1-launch-retro-portfolio-loop-{light,dark}.svg`、`fig-a19-2-story-evidence-decision-{light,dark}.svg`（2 组浅/深，无动画）。
- 新增 `code/shiguang/track-a/a19/`：`launch_review.py`、`main.py`、`practice.py`、`fixtures/`、`artifacts/`、`tests/test_a19.py`、`tests/test_practice.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`DATA_CARD.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`。
- 预览挂载：按 A18 先例更新 `book/track-a/_quarto.yml`、`book/track-a/index.qmd`、`.github/workflows/track-a.yml`（仅预览/CI），新术语加入 `GLOSSARY.md` 标 A19 归属；未动主 `book/_quarto.yml`、`_quarto-publish.yml`、`published.txt`，未改案例圣经，不发布。
- 第 1 轮修改（按主编审核与试读 4 条）：
  1. §4 无基线改写例子改为“本地离线原型只做规则检查，未与基线对比，不给提升百分比，只作定性描述”，补上基线与口径版本后才写方向性结论；
  2. 新增 `artifacts/` 10 个构造示例工件，夹具 `evidence`/`artifact`/`path` 改指 `artifacts/...#锚点`；`launch_review.py` 新增 `evidence_problem` 校验文件与锚点存在（`artifact_not_found`/`locator_not_found`/`path_not_found`），`main.py check` 与 `tests/test_a19.py` 补相应检查；`portfolio_ok.json` 的 `project_story` 改为带工件引用的六段构造示例；
  3. 章首折叠框补可点回看链接与前置词速查（发布门、版本指针、回滚与审计链、合规放行、合规台账/复核台账、日志追踪事故复盘、性能基线与成本口径、评测协议回归门复现清单、口径卡、三入口、结论强度四级）；§2 正文补发布门与合规放行的一句定义；§1 压缩重复列举；
  4. §6 补 3 分钟（约 600–800 字）/1 分钟（约 200–250 字）版本口径与合格线，指到 `fixtures/portfolio_ok.json` 的 `project_story` 构造示例。

## 我跑了什么

- 本轮未获执行授权，`python`/`pytest`/`ruff`/`compileall`/`quarto render`/`count_cjk.py` **未运行**；仅静态核对与人工走查：
  - 逐段核对正文引用的 `@fig-`/`@tbl-` 标签与定义一一对应。
  - 静态走查 `fixtures/` 与 `launch_review.py` 规则、`main.py` 子命令、`practice.py` 5 个 TODO 与 `tests/test_practice.py` 断言口径一致。
  - 静态核对：正文不写内部案例编号、方向名、裸章号、手写图表号；不 import A17/A18；不出现其他章夹具文件名与路径。

## 我查了什么

- 核对裁决口径：三簇不扩；反馈闭环机制只按名称回链、只取反馈记录与行动项作素材；A13–A17 只按名称回链与接口行；夹具为静态构造示例、不登记案例圣经、不新增数据事实；不写就业/薪资承诺；L3 只给地图并标未验证。
- 核对数据边界：`fixtures/` 全部带 `_notice`，无 `GEN_SEED`、无运行时生成，前缀 `LK`/`RR`/`EC`/`PS`，四入口固定 `slot` 值 `repo`/`report`/`article`/`demo`。
- 核对篇幅：以 `count_cjk.py` 实跑为准（未运行，待回填）；按章节预算静态控制。

## 发现与已知限制

- 沙箱未执行命令，`pytest`/`ruff`/`compileall`/`quarto render` 与字数统计待调度方实跑回填。
- 真实代码托管、站点发布、在线演示、云服务器、招聘平台属 L3 地图，未实现、未验证。
- 截图为人工检查项，未在浏览器中目检双主题渲染。

## 结论

改动口径已在正文、SVG、a19 代码、夹具、测试与文档中对齐；本环境未执行命令，工程门、字数与 render 待调度方实跑后回填。
