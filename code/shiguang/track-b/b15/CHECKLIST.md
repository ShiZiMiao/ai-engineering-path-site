# B15 自检清单

> 测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经；示例参数，不是平台流程或招聘标准。
> 状态说明：本清单记录起草时的静态核对项；标 `[ ]` 的实跑项由读者或维护者按 README 第 3 节建 venv 后在自己的环境核对，结果写进自己 `review-record.md` 副本的“本次运行记录”小节（不要求修改本文件）。

## 裁决落实

- [x] 裁决 1：不调整 B16 范围；本章不教简历量化写法、STAR 五要素与简历模板；“项目故事六段”不称为 STAR；追问应答只做到用证据回答、答不上标“未验证”。正文 §5 与章末“下一章问题”写明“简历量化写法、STAR、常见追问见下一章《简历与项目讲述》”。
- [x] 裁决 2：L2 演示入口按本地可运行步骤或说明（README/命令/预期输出）；在线演示/可公开访问链接只入 §8 L3 地图并标“未验证”，不作为 L1/L2 验收项；L2 验收不出现“在线演示/可访问链接”要求。
- [x] 裁决 3：静态 JSON 夹具、只读，前缀 `LP`/`RT`/`CL`，脚本名 `launch_review.py`，五子命令 `checklist`/`retro`/`claims`/`portfolio`/`summary`；不加 `GEN_SEED`，不在运行时生成夹具；作品集夹具固定 `slot` 值、不新增前缀；副本只写 `out/`。

## 正文与图片

- [x] 正文 `book/track-b/15-launch-retro-portfolio.qmd`：YAML `crossref`、H1 `# 上线、复盘与作品集`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§8、L3 地图、章末练习/验收/自检/用时/下一章问题
- [x] 概念预算固定 3 簇：C-B15-1 上线清单与上线复盘；C-B15-2 证据链；C-B15-3 作品集结构与项目故事；“真实一天”不计簇；L3 地图不计簇
- [x] 2 对深浅 SVG：`fig-b15-1-launch-retro-portfolio-loop-{light,dark}.svg`、`fig-b15-2-project-story-evidence-{light,dark}.svg`；正文写 `assets/images/b15/...` 并成对引用；§3 用 Mermaid `{mermaid}` 闭环；不加第 3 对、不做动画
- [x] 图表自动编号用 `@fig-b15-*`/`@tbl-b15-*`；正文不写方向名、裸章号、内部案例编号、手写图表号；基础册写“基础册第 N 章”
- [x] 不写就业承诺、薪资承诺、公司面经；L1/L2 离线 CPU-only、无 GPU/API/Docker；L3 标“未验证”；不写“显然/易得/众所周知”

## 代码与文档

- [x] `code/shiguang/track-b/b15/`：`launch_review.py`、`practice.py`、`fixtures/`（`contract.json` + 4 组正常/缺陷）、`tests/`（`test_b15.py`、`test_practice.py`）、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 依赖：`pytest==9.0.3`、`ruff==0.14.0`；只用标准库，不引入外部服务
- [x] 夹具统一标“测试夹具/构造示例，不是数据集；不用于业务读数/不进入案例圣经；示例参数，不是平台流程或招聘标准”；每个文件带 `_notice`；无 `GEN_SEED`

## 读者/维护者复跑核对（按 README 第 3 节装依赖后逐项勾选）

- [ ] `python launch_review.py checklist` / `retro` / `claims` / `portfolio` / `summary` 与缺陷夹具、副本先红后绿、参数错误退出码 2（PowerShell 用 `echo $LASTEXITCODE` 看退出码）
- [ ] `python -m pytest -q`（预期主测试通过、练习 5 skipped；填完 `practice.py` 函数要删对应 `pytest.skip`）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/15-launch-retro-portfolio.qmd`（正文 ≤ 8,300 CJK）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检
- [ ] CI（`track-b.yml`）、发布配置（`_quarto-publish.yml`）与索引（`index.qmd`）属发布阶段事项；未做前标“未验证”
