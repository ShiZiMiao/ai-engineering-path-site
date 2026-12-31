# B17 自检清单

> 测试夹具/构造示例，不是数据集/不是题库/不是公司面经。示例参数，不是面试评分标准、不是招聘标准、不是公司流程。
> 状态说明：本清单记录起草时的静态核对项；标 `[ ]` 的实跑项由读者或维护者按 README 第 3 节建 venv 后在自己的环境核对，结果写进自己 `review-record.md` 副本的“本次运行记录”小节（不要求修改本文件）。

## 裁决落实

- [x] 裁决 1：B 册收束留在章末块（2–3 句，放在 `## 本章练习与验收 {.unnumbered}` 收束段，不新起 H2/H3，不另立册末页、不做方向自评与跨册桥接）；含 §3.4 四条就业验收与“能投初级 ML/推荐算法（本科+强项目；大厂常要硕士）、不能投大模型算法岗、还差 LLM 训练；具体以招聘信息为准，本书不做就业承诺”；其后保留“本章写作时的主流做法”与两个官方学习入口。
- [x] 裁决 2：`@tbl-b17-6-l3-map` 的 ATS 行压成 1 行回链（类别名 + “细节见上一章 L3 地图”），前提/风险/验证点列写“见上一章 L3 地图”，不重写；正文不单列 ATS 说明段；其余类别只给类别、前提、主要风险、验证点，全表标“未验证”，不进 L1/L2 验收、必做与主测试。
- [x] 裁决 3：§2 问题域地图严格 7 类（推荐链路、特征与样本、评估与实验、搜索与排序、广告与校准、风控与漂移、部署监控与合规）；§3 场景类型严格 6 类（指标下滑/异常、冷启动、样本不平衡与阈值、离线好线上差、实验不显著、成本与延迟）；不增不减不改名；只按业务结构，不按公司或岗位，不写“大厂必考”“某公司高频”。
- [x] 裁决 4：`contract.json` 写全 7/6/5/3/4（`concepts.topics` 7 值、`scenarios.scenario_types` 6 值、`expression.allowed_steps` 5 值、`required_steps` 3 值且为 `allowed_steps` 子集、`min_steps` 4），并写明“示例参数，不是面试评分标准”；检查器只输出 `passed`/`failed`/`skipped` 的结构性原因，不出分数或“答得好/不好”；`ref` 存在性留给 `practice.py` 的 `align_answers` 与挑战 1，默认 `expression`/`summary` 不因 `ref_not_found` 判 `fail`；README/CHECKLIST 写清 `steps` 枚举对应 §5 回答结构（澄清/结论/机制/业务落点/边界），§2 五段里的“常见坑”是内容字段不是枚举值；坏夹具红线词/过度声称词写在被检字段，不写进 `_notice` 或说明文字。
- [x] 裁决 5：全文（§1、夹具、练习、自检、README、RUNS、CHECKLIST）不出现“拾光集市”、平台/公司名、面经原文、薪资、内推、真实或构造读数；所有示例标“构造示例”；不改 `docs/case-shiguang.md`、不新增 `§6.x`、不改 B1–B16。

## 正文与图片

- [x] 正文 `book/track-b/17-interview-b-track.qmd`：YAML `crossref`、H1 `# 面试：本方向八股与业务场景`（无章号）、轻量章首 + 折叠“本章怎么读”、§1“这份工作的真实一天”、§2–§8、L3 地图、章末练习/验收/自检/用时/B 册收束
- [x] 概念预算固定 3 簇：C-B17-1 本方向核心概念追问；C-B17-2 业务场景题；C-B17-3 领域表达与证据对齐；“真实一天”不计簇；L3 地图不计簇
- [x] 2 对深浅 SVG：`fig-b17-1-question-to-answer-{light,dark}.svg`、`fig-b17-2-scenario-steps-{light,dark}.svg`；正文写 `assets/images/b17/...` 并成对引用；§5 用 Mermaid `{mermaid}`；不加第 3 对、不做动画
- [x] 图表自动编号用 `@fig-b17-*`/`@tbl-b17-*`；正文不写方向名、裸章号、内部案例编号、手写图表号；基础册写“基础册第 N 章”
- [x] 不写就业承诺（B 册收束按附录《就业竞争力地图》表述边界）、薪资承诺、公司面经、内推、押题；L1/L2 离线 CPU-only、无 GPU/API/Docker；L3 标“未验证”；不写“显然/易得/众所周知”

## 代码与文档

- [x] `code/shiguang/track-b/b17/`：`interview_prep.py`、`practice.py`、`fixtures/`（`contract.json` + 3 组正常/缺陷）、`tests/`（`test_b17.py`、`test_practice.py`）、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`、`requirements.txt`、`pyproject.toml`、`.gitignore`
- [x] 依赖：`pytest==9.0.3`、`ruff==0.14.0`；只用标准库，不引入外部服务
- [x] 夹具统一标“测试夹具/构造示例，不是数据集/不是题库/不是公司面经”；每个文件带 `_notice`；无 `GEN_SEED`

## 读者/维护者复跑核对（按 README 第 3 节装依赖后逐项勾选；工程门由调度方实跑）

- [ ] `python interview_prep.py concepts` / `scenarios` / `expression` / `summary` 与缺陷夹具、副本先红后绿、参数错误退出码 2（PowerShell 用 `echo $LASTEXITCODE` 看退出码）
- [ ] `python -m pytest -q`（预期主测试通过、练习 5 skipped；填完 `practice.py` 函数要删对应 `pytest.skip`）
- [ ] `python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .`
- [ ] `scripts/count_cjk.py book/track-b/17-interview-b-track.qmd`（正文 ≤ 8,300 CJK）
- [ ] `quarto render book/track-b` 与深浅图/Mermaid 目检（`_quarto.yml` 与 `index.qmd` 已接入本章）
- [ ] CI（`track-b.yml`）与发布配置（`_quarto-publish.yml`）属发布阶段事项；未做前标“未验证”
