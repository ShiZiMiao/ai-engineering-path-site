# A20 检查清单

> 静态 JSON 测试夹具/构造示例，不是数据集、不是招聘材料/面试记录，不进入案例圣经；示例参数不是招聘标准或公司流程。
> 写作环境未执行命令；以下“待实跑”项留待调度方/读者实跑后勾选，未勾选前一律视为未验证。

## 内容与边界

- [ ] H1 为 `# 简历与项目讲述`，不写章号；正文 `book/track-a/20-resume-project-story.qmd`；独立章、不走公共源、未改 `book/common/`
- [ ] 3 个概念簇（简历项目条目与量化写法；STAR 项目讲述；常见追问与证据对齐）；§1 真实一天与 §7 L3 地图不计簇
- [ ] §1“这份工作的真实一天”承接 A19 章末问题；构造教学场景，不写平台真实读数/招聘结论
- [ ] 不重讲 A19 证据链/四入口/六段项目故事/追问应答；不重讲 A11–A18 实现；A11–A18 只按名称回链与接口行
- [ ] 量化四件套（`baseline`/`metric_definition`/`window`/`evidence`）必填；区间/样本量只在有评测协议时补，不作必填、不因缺区间判 `fail`；正文与 §2/§3 字段口径一致（六要素 + 四件套 + `limitation`；`contract.json` 必填 13 字段，另含按需的 `unverified_note`，`unverified` 时必填）
- [ ] STAR 四段（S/T/A/R）必填；Learning 只点名可选收尾，不进夹具与验收；全文无“STAR 五要素”；1 分钟版四段各留一句（含 `task`），与 @tbl-a20-3 和 `one_minute_fields` 一致；完整版统一 2–3 分钟
- [ ] 示例证据路径统一 `artifacts/eval_report.md#main_metric`；`artifacts/` 中跨章归属写 A18（反馈闭环）、A16（合规），不写“上一章”
- [ ] ATS 首现给全称 + 定义 + 类比；量化四件套与过度声称在 §3 正式定义；证据指针与证据入口分清
- [ ] 两条例子线：点名 A 册项目只指方向与工件类别、不写读数；带数字/字段/夹具 ID 的示例与夹具用独立构造项目名并标“构造示例”
- [ ] 2 组浅/深 SVG 放 `book/track-a/assets/images/a20/`，正文写 `assets/images/a20/...` 并用 `{.only-light}`/`{.only-dark}`；1 个 Mermaid；6 张表；不做动画
- [ ] 基础册引用带“基础册”前缀；A 册用 A 前缀；后置只按名称点名 A21/E5；正文不写内部案例编号、方向名、裸章号、手写图表号
- [ ] 夹具为静态 JSON、只读、无 `GEN_SEED`、无运行时生成；前缀 `RB`/`ST`/`FQ`；不引用 `track-b/b16` 任何文件；正常夹具的证据指向 `artifacts/` 下真实文件与标题锚点
- [ ] 夹具标“测试夹具/构造示例，不是数据集”；示例参数不是招聘标准或公司流程；不登记案例圣经、不新增数据事实
- [ ] L1/L2 离线 CPU-only；L3 简历筛选/ATS、在线投递、笔试/在线评测、面试流程、录用流程只给地图并标“未验证、可跳过、不纳入统一验收”，“笔试/在线评测”“面试流程”回链上一章 L3 地图
- [ ] 不写就业承诺、薪资承诺、公司面经、内推渠道；不写“已上线系统”“提升 X%”式无来源结论

## 代码与工程

- [ ] `resume_story.py`：检查函数（`check_bullets`/`check_star`/`check_followups`/`combine_status`）与 CLI；读 `fixtures/contract.json`；输出 `stage`/`status`/`passed`/`failed`/`skipped`/`note`；`evidence_problem` 校验 `artifacts/` 文件与 `#锚点` 存在（`artifact_not_found`/`locator_not_found`）
- [ ] `main.py` `bullets`/`star`/`followups`/`summary`/`check`；退出码 0 仅 `ok`、1 `ok_with_skip`/`skip`/`fail`、2 参数或输入错误；相对路径按 cwd 解析
- [ ] `practice.py` 5 个 TODO 默认 skip；`tests/test_a20.py` 覆盖夹具声明/前缀、正常与缺陷夹具、证据文件与锚点缺失、汇总规则、输入错误退 2、副本先红后绿、`--out` 写文件、`check`
- [ ] 不联网、无 API key、无 GPU、无 Docker；不 import A17/A18/A19、不调用任何平台 API
- [ ] 夹具只读；改动复制 `out/` 副本，`out/` 被 `.gitignore` 忽略

## 文档与复跑

- [ ] `python scripts/count_cjk.py book/track-a/20-resume-project-story.qmd` 正文 ≤ 8,300 CJK
- [ ] `quarto render book/track-a` 通过；`scripts/check_merged_numbering.py` 通过
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方/读者实跑，见 `RUNS.md`）
- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含预期输出字段与先红后绿步骤；数据声明含前缀口径一句
- [ ] `RUNS.md` 如实标未跑/未验证；`review-record.md` 写意图、范围、检查项与残余风险
- [ ] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`published.txt`、`docs/case-shiguang.md`、其他章、公共模块/公共代码
- [ ] 起草阶段按先例更新 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 目录、`.github/workflows/track-a.yml`（仅预览与 CI，不发布）；新术语进 `GLOSSARY.md` 标 A20 归属
