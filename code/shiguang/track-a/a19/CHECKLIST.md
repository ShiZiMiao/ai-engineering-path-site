# A19 检查清单

> 静态 JSON 测试夹具/构造示例，不是数据集、不是平台上线记录/用户反馈/招聘材料，不进入案例圣经；示例参数不是平台流程或招聘标准。
> 写作环境未执行命令；以下“待实跑”项留待调度方/读者实跑后勾选，未勾选前一律视为未验证。

## 内容与边界

- [ ] H1 为 `# 上线、复盘与作品集`，不写章号；正文 `book/track-a/19-launch-retro-portfolio.qmd`；独立章、不走公共源、未改 `book/common/`
- [ ] 3 个概念簇（上线清单与上线复盘；证据链与诚实结论；作品集结构与项目故事）；§1 真实一天与 §8 L3 地图不计簇
- [ ] §1“这份工作的真实一天”承接 A18 章末问题；构造教学场景，不写平台真实读数/日志/上线结论
- [ ] 反馈闭环机制只按名称回链、只取反馈记录与行动项作素材，不重讲、不改 A18；A13–A17 只按名称回链与接口行，不重讲实现
- [ ] 上线清单六类接口行为 data/evaluation/release_gate/deploy_rollback/monitoring/compliance；`done` 有证据、`na` 有原因、`pending` 不算通过
- [ ] 2 组浅/深 SVG 放 `book/track-a/assets/images/a19/`，正文写 `assets/images/a19/...` 并用 `{.only-light}`/`{.only-dark}`；1 个 Mermaid；7 张表；不做动画
- [ ] 基础册引用带“基础册”前缀；A 册用 A 前缀；后置只按名称点名 A20/A21/E5；正文不写内部案例编号（§6.x/P5-A/P5-B/P6）、方向名、裸章号、手写图表号
- [ ] 夹具为静态 JSON、只读、无 `GEN_SEED`、无运行时生成；前缀 `LK`/`RR`/`EC`/`PS`，四入口固定 `slot`；不引用 A17/A18 夹具；正常夹具的证据指向 `artifacts/` 下真实文件与标题锚点
- [ ] 夹具标“测试夹具/构造示例，不是数据集”；示例参数不是平台流程或招聘标准；不登记案例圣经、不新增数据事实
- [ ] L1/L2 离线 CPU-only；L3 真实代码托管/站点发布/在线演示/云服务器/招聘平台只给地图并标“未验证、可跳过、不纳入统一验收”
- [ ] 不写就业承诺、薪资承诺、公司面经；不写“已上线系统”“提升 X%”式无来源结论

## 代码与工程

- [ ] `launch_review.py`：五个检查函数（`check_checklist`/`check_retro`/`check_claims`/`check_portfolio`/`combine_status`）与 CLI；读 `fixtures/contract.json`；输出 `stage`/`status`/`passed`/`failed`/`skipped`/`note`；`evidence_problem` 校验 `artifacts/` 文件与 `#锚点` 存在（`artifact_not_found`/`locator_not_found`）
- [ ] `main.py` `checklist`/`retro`/`claims`/`portfolio`/`summary`/`check`；退出码 0 仅 `ok`、1 `ok_with_skip`/`skip`/`fail`、2 参数或输入错误；相对路径按 cwd 解析
- [ ] `practice.py` 5 个 TODO 默认 skip；`tests/test_a19.py` 覆盖夹具声明/前缀、正常与缺陷夹具、证据文件与锚点缺失、汇总规则、输入错误退 2、副本先红后绿、`--out` 写文件、`check`
- [ ] 不联网、无 API key、无 GPU、无 Docker；不 import A17/A18、不调用任何平台 API
- [ ] 夹具只读；改动复制 `out/` 副本，`out/` 被 `.gitignore` 忽略

## 文档与复跑

- [ ] `python scripts/count_cjk.py book/track-a/19-launch-retro-portfolio.qmd` 正文 ≤ 8,300 CJK
- [ ] `quarto render book/track-a` 通过；`scripts/check_merged_numbering.py` 通过
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方/读者实跑，见 `RUNS.md`）
- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含预期输出字段与先红后绿步骤
- [ ] `RUNS.md` 如实标未跑/未验证；`review-record.md` 写意图、范围、检查项与残余风险
- [ ] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`published.txt`、`docs/case-shiguang.md`、其他章、公共模块/公共代码
- [ ] 起草阶段按先例更新 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 目录、`.github/workflows/track-a.yml`（仅预览与 CI，不发布）；新术语进 `GLOSSARY.md` 标 A19 归属
