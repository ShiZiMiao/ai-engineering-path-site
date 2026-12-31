# A16 检查清单

> 测试夹具，不是数据集；不用于正文读数、不进入案例圣经。`label_policy`、`scoring`、复核周期与教学类别为示例参数，不是法律要求、不是合规结论、不替代法务与发布决策。
> 写作环境未执行命令；以下实跑项留待调度方/读者实跑后勾选，未勾选前一律视为未验证。

## 内容与边界

- [x] H1 为 `# 合规与风险`，不写章号；wrapper 为 `book/common/compliance-risk/wrapper-a.qmd`，生成章 `book/track-a/16-compliance-risk.qmd` 共享段与 `body.qmd` 一致、不手改
- [x] 共享标记恰好一对，`BEGIN` 与 `END` 之间只空行
- [x] 3 个概念簇（数据、内容、模型许可与授权；内容安全与风险评估；事故响应、备案/报告与合规运营）；§1 真实一天与 L3 地图不计簇，不加第 4 簇
- [x] §1 为构造教学场景（“AI 生成回复摘要/建议回复”，固定“第三方基座 + 内部知识库 + A4 技术护栏”），不登记为拾光集市新增事实；只按名称回链 A2/A3/A4/A5/A9/A11/A12/A13/A14/A15；不复用 A17 标题/描述生成场景
- [x] 生成式 AI 监管要点只写风险类别、判断问题、记录字段与责任分工；不写具体法规名称、地区、条文编号、罚款数字或法域结论；法规入口只回链基础册第 33 章
- [x] 基础册引用均带“基础册”前缀；不写方向名、内部案例编号、裸章号、手写图表号
- [x] 夹具标“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；`label_policy`、`scoring`、复核周期、教学类别为示例参数，不是法律要求、不是合规结论
- [x] L1/L2 离线 CPU-only 夹具回放；L3 真实法务/备案/审核服务只给地图并标“未验证、可跳过、不纳入统一验收”；不出现“合规通过/已合规/允许上线”
- [x] 零新增图；复用公共 body 2 张 Mermaid 与 10 张表；未建 `book/track-a/assets/images/a16/`，正文不引用该路径
- [x] 用户数据人工核对五项（采集范围、留存期、访问控制、脱敏、授权）在正文/练习/清单/README 写全，说明工具不校验；A4 与 A16 分工、报告/备案由法务确认写清

## 代码与工程

- [x] 公共模块 `code/shiguang/common/compliance-risk/` 为六子命令唯一实现；`a16` 只编排调用，不重造检查逻辑；不改公共夹具/契约/代码
- [x] `app_compliance.py --mode run/defects/launch-review` 默认读公共夹具；相对路径按调用者 cwd 解析；退出码 0 仅 `ok`、1 `fail`/`ok_with_skip`/`skip`、2 参数或输入错误
- [x] 副本只写 `out/`，不改公共夹具源；`--keep-launch-review` 只在 `--mode launch-review` 下生效（与 `--mode run` 混用退 2；副本缺失退 2）；不建 `a16/fixtures/`
- [x] 建议四档 `blocked` / `pending_confirmation` / `all_ok_requires_human_gate` / `error` 写入脚本、README、RUNS 与测试断言；全 `ok` 只落到 `all_ok_requires_human_gate`
- [x] 边界声明（示例参数、非法律要求、非合规结论、不替代法务与发布决策）在 README 与脚本 `note` 字段出现；建议文案不出现“合规通过/已合规/允许上线”
- [x] `practice.py` 4 个 TODO 默认 skip；`tests/test_a16.py` 覆盖编排/缺陷副本/launch-review 建议/错误/相对路径/汇总规则/keep 语义；练习断言只在 `tests/test_practice.py`
- [x] 不复制 `b14/release_compliance.py`、`c06/compliance_drill.py`；不调用 A12/A13 脚本
- [x] 不把密钥写进代码；不联网、无 API key、无 GPU、无 Docker

## 文档与复跑

- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方/读者实跑，见 `RUNS.md`）
- [ ] `python scripts/build_track_common.py --check` 0 diff（待 `modules.json` 的 `a` 目标 `pending=false` 后）；`check_track_common.py` 与 `check_merged_numbering.py` 通过
- [ ] `python scripts/count_cjk.py book/track-a/16-compliance-risk.qmd` 正文（去代码块、去章首）≤ 8,300 CJK
- [ ] `quarto render book/track-a` 通过
- [x] `README.md` 从零可复跑，命令按 cwd 写清，含公共夹具相对路径与预期输出字段
- [x] `RUNS.md` 如实标未跑/未验证；`review-record.md` 写“A16 未改 body，A 册映射在 wrapper”
- [x] 未建 `book/track-a/assets/images/a16/`；复用共享正文 2 张图与 10 张表
- [x] 未改主 `book/_quarto.yml`、`book/track-a/_quarto-publish.yml`、`published.txt`、`modules.json`、公共 `compliance-risk` 代码/夹具/`body.qmd`、其他章
- [x] 起草交付阶段按 A15/B14 先例更新 `book/track-a/_quarto.yml` 的 `chapters`、`book/track-a/index.qmd` 目录、`.github/workflows/track-a.yml` 的 a16 依赖与循环（预览与 CI，不发布）
