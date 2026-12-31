# B16 自检清单

> 测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经；示例参数，不是招聘标准、不是公司流程。
> 状态说明：本清单记录起草时的静态核对项；标 `[ ]` 的实跑项由读者或维护者按 README 第 3 节建 venv 后在自己的环境核对，结果写进自己 `review-record.md` 副本的“本次运行记录”小节（不要求修改本文件）。

## 裁决落实

- [x] 裁决 1：STAR 保持 S/T/A/R 四段必填；Learning 只在正文 §4 一句点名（L2 验收有“不检查 Learning”的边界提及），不展开、不给字段、不进验收与自检题；`fixture_star*.json` 不出现 `learning` 字段，`star_gaps` 不检查 L。
- [x] 裁决 2：量化四件套 `baseline`/`metric_definition`/`window`/`evidence` 必填；区间/样本量只在有评测协议时补，写进 `result`/`limitation` 自由文本，不作为字段与 `fail` 条件；`bullet_gaps` 只查四件套与角色/过度声称，不因缺区间判 `fail`；夹具不构造假区间。
- [x] 裁决 3：ATS 风险与类别的展开只在工具层概览、§8 L3 一节与 `@tbl-b16-6-l3-map`；章首、§1、L3 验收与章末边界句有“ATS 只作 L3 地图、未验证”的声明提及但未展开风险与方法；风险限定为解析格式、关键词筛选、隐私与信息失真；不写产品/厂商/公司、操作步骤、关键词优化方法，不引导注册或投递；不进 L1/L2 验收与必做。
- [x] 裁决 4：`b16` 夹具固定 `RB`/`ST`/`QA` 前缀、独立项目示例、静态 JSON、只读、无 `GEN_SEED`；不复用 B15 的 `LP`/`RT`/`CL`，不新建共享夹具，不改 `code/shiguang/track-b/b15/`、B15 章节与 `docs/case-shiguang.md`；`_notice` 与 README 同步声明。

## 正文与图片

- [x] 正文 `book/track-b/16-resume-project-story.qmd`：YAML `crossref`、H1 `# 简历与项目讲述`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§8、L3 地图、章末练习/验收/自检/用时/下一章问题
- [x] 概念预算固定 3 簇：C-B16-1 简历项目条目与量化写法；C-B16-2 STAR 结构；C-B16-3 常见追问与证据对齐；“真实一天”不计簇；L3 地图不计簇
- [x] 2 对深浅 SVG：`fig-b16-1-evidence-to-bullet-{light,dark}.svg`、`fig-b16-2-star-followup-decision-{light,dark}.svg`；正文写 `assets/images/b16/...` 并成对引用；§5 用 Mermaid `{mermaid}`；不加第 3 对、不做动画
- [x] 图表自动编号用 `@fig-b16-*`/`@tbl-b16-*`；正文不写方向名、裸章号、内部案例编号、手写图表号；基础册写“基础册第 N 章”
- [x] 不写就业承诺、薪资承诺、公司面经、内推；L1/L2 离线 CPU-only、无 GPU/API/Docker；L3 标“未验证”；不写“显然/易得/众所周知”

## 代码与文档

- [x] `code/shiguang/track-b/b16/`：`resume_story.py`、`practice.py`、`fixtures/`（`contract.json` + 3 组正常/缺陷）、`tests/`（`test_b16.py`、`test_practice.py`）、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 依赖：`pytest==9.0.3`、`ruff==0.14.0`；只用标准库，不引入外部服务
- [x] 夹具统一标“测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经；示例参数，不是招聘标准、不是公司流程”；每个文件带 `_notice`；无 `GEN_SEED`

## 读者/维护者复跑核对（按 README 第 3 节装依赖后逐项勾选）

- [ ] `python resume_story.py bullets` / `star` / `followups` / `summary` 与缺陷夹具、副本先红后绿、参数错误退出码 2（PowerShell 用 `echo $LASTEXITCODE` 看退出码）
- [ ] `python -m pytest -q`（预期主测试通过、练习 5 skipped；填完 `practice.py` 函数要删对应 `pytest.skip`）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/16-resume-project-story.qmd`（正文 ≤ 8,300 CJK）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检
- [ ] CI（`track-b.yml`）、发布配置（`_quarto-publish.yml`）与索引（`index.qmd`）属发布阶段事项；未做前标“未验证”
