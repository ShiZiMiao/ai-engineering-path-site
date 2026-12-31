# A21 检查清单

> 静态 JSON 测试夹具/构造示例，不是数据集、不是题库、不是公司面经，不进入案例圣经；示例参数不是面试评分标准或公司流程。
> 写作环境未执行命令；以下“待实跑”项留待调度方/读者实跑后勾选，未勾选前一律视为未验证。

## 内容与边界

- [x] H1 为 `# 面试：本方向八股与业务场景`，不写章号；正文 `book/track-a/21-interview-a-track.qmd`；独立章、不走公共源、未改 `book/common/`
- [x] 3 个概念簇（本方向核心概念追问；业务场景题；表达与证据对齐）；§1 真实一天与 §8 L3 地图不计簇
- [x] §1“这份工作的真实一天”承接上一章章末问题；构造教学场景，不写平台真实读数/面试结论
- [x] 不重讲上一章条目/量化/STAR/九类追问；不重讲 A1–A18 原理与实现，A19–A20 为求职模块前两章；A1–A20 只按名称回链与接口行
- [x] 7 类问题域、6 类业务场景、4 类领域题（评测/安全/成本/合规）、`allowed_steps` 5 值、`required_steps` 3 值、`min_steps` 4 与任务书裁决一致
- [x] 命名概念首现给英文 + 定义 + 类比；同名词（本方向核心概念追问、回答五段、业务场景题、领域表达与证据对齐、模拟问答、红线）回链同名条目不重复定义；“混合追问”为新词；无“A 方向领域表达与证据对齐”独立词条
- [x] 两条例子线：点名 A 册项目只指方向与工件类别、不写读数；带数字/字段/夹具 ID 的示例与夹具用独立构造项目名并标“构造示例”
- [x] 2 组浅/深 SVG 放 `book/track-a/assets/images/a21/`，正文写 `assets/images/a21/...` 并用 `{.only-light}`/`{.only-dark}`；1 个 Mermaid；6 张表；不做动画
- [x] 基础册引用带“基础册”前缀；A 册用 A 前缀；正文不写内部案例编号、方向名、裸章号、手写图表号
- [x] 夹具为静态 JSON、只读、无 `GEN_SEED`、无运行时生成；前缀 `CQ`/`SQ`/`EQ`；不引用 `a20` 或 `track-b/b17` 任何文件
- [x] 夹具标“测试夹具/构造示例，不是数据集/不是题库/不是公司面经”；示例参数不是面试评分标准或公司流程；不登记案例圣经、不新增数据事实；红线词/过度声称词只在被检字段与契约检查词里，不进 `_notice` 与说明文字
- [x] L1/L2 离线 CPU-only；L3 只补技术面/项目面深挖/系统设计开放题（回链 E5）/远程与现场环境四行 + 在线笔试、ATS 两行回链上一章 L3 地图；表前一句回链上一章 L3 地图；不重列录用流程与招聘平台；全部标“未验证、可跳过、不纳入统一验收”
- [x] 不写就业承诺、薪资承诺、公司面经、押题、内推渠道；“零幻觉/绝对安全/肯定合规”列为红线；不写“提升 X%”式无来源结论

## 代码与工程

- [x] `interview_a.py`：`check_concepts`/`check_scenarios`/`check_expression`/`combine_status` 与 CLI；读 `fixtures/contract.json`；输出 `stage`/`status`/`passed`/`failed`/`skipped`/`note`；阶段 `status` 四值与条目 `answered`/`partial`/`unverified` 分开
- [x] `main.py` `concepts`/`scenarios`/`expression`/`summary`/`check`；退出码 0 仅 `ok`、1 `ok_with_skip`/`skip`/`fail`、2 参数或输入错误；相对路径按 cwd 解析
- [x] `practice.py` 5 个 TODO 默认 skip；`tests/test_a21.py` 覆盖夹具声明/前缀、正常与缺陷夹具、汇总规则、输入错误退 2、副本先红后绿、相对路径按 cwd 解析、`--out` 写文件、`check`；`ref_not_found` 不在默认单阶段判 fail
- [x] 不联网、无 API key、无 GPU、无 Docker；不 import A1–A20 或 `track-b/b17`
- [x] 夹具只读；改动复制 `out/` 副本，`out/` 被 `.gitignore` 忽略

## 文档与复跑

- [ ] `python scripts/count_cjk.py book/track-a/21-interview-a-track.qmd` 正文 ≤ 8,300 CJK（待实跑）
- [ ] `quarto render book/track-a` 通过；`scripts/check_merged_numbering.py` 通过（待实跑）
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方/读者实跑，见 `RUNS.md`）
- [x] `README.md` 从零可复跑，命令按 cwd 写清，含预期输出字段与先红后绿步骤；数据声明含前缀口径
- [x] `RUNS.md` 如实标未跑/未验证；`review-record.md` 写意图、范围、检查项与残余风险
- [x] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`published.txt`、`docs/case-shiguang.md`、其他章、公共模块/公共代码；起草阶段按先例更新 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 目录、`.github/workflows/track-a.yml`（仅预览与 CI，不发布）；真新词追加到 `GLOSSARY.md` 标 A21 归属
