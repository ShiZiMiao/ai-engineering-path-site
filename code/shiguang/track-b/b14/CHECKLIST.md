# B14 检查清单

## 内容与边界

- [ ] H1 为 `# 合规与风险`，不写章号；wrapper 为 `book/common/compliance-risk/wrapper-b.qmd`，生成章 `book/track-b/14-compliance-risk.qmd` 共享段与 `body.qmd` 一致、不手改
- [ ] 共享标记恰好一对，`BEGIN` 与 `END` 之间只空行
- [ ] 3 个概念簇（数据、内容、模型许可与授权；内容安全与风险评估；事故响应、备案/报告与合规运营）；§1 真实一天与 L3 地图不计簇，不加第 4 簇
- [ ] 正文不再用 `C3`/`C5` 指代：公共 `body.qmd` 5 处已改中性表述（“接发布门与日志/追踪（对应前置章）”），wrapper 的公共源说明按 B11/B13 章名回链，不写 `A16`/`C6`（第 7 轮）；第 8 轮补回 L3 表 4 行（监管备案 / 报告、治理审计 / 认证、数据处理协议 / 跨境评估、外部红队 / 安全评估）、L3 官方入口句与边界段、排查表“申诉无记录”行、wrapper 自检第 7/8 题；第 5 轮恢复的 4 条收口段与章末主流做法段保持
- [ ] §1 只写一个推荐模型新版本上线评审（含第三方基座与生成标题/描述），标“教学构造，不是平台真实事件或组织合规状态”；风控/风险提示只作内容风险清单里的一个教学条目；回链只用 B1/B2/B4/B8/B11/B12/B13；A4/C10/A16/C6 不出现在 §1
- [ ] 基础册引用均带“基础册”前缀；不写方向名、内部案例编号、裸章号、手写图表号、`§N` 指代
- [ ] 夹具标“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；`label_policy`、`scoring`、复核周期、教学类别为示例参数，不是法律要求、不是合规结论
- [ ] L1/L2 离线 CPU-only 夹具回放；L3 真实法务/备案/审核服务只给地图并标“未验证”；不出现“合规通过/已合规/允许上线”

## 代码与工程

- [ ] 公共模块 `code/shiguang/common/compliance-risk/` 为六子命令唯一实现；`b14` 只编排调用，不重造检查逻辑
- [ ] `release_compliance.py --mode run/defects/release` 默认读公共夹具；相对路径按调用者 cwd 解析；退出码 0 仅 `ok`、1 `fail`/`ok_with_skip`/`skip`、2 参数或输入错误
- [ ] 副本只写 `out/`，不改公共夹具源；`--keep-release` 只在 `--mode release` 下生效 (与 `--mode run` 混用退 2；副本缺失退 2)；不建 `b14/fixtures/`
- [ ] 建议四档 `blocked` / `pending_confirmation` / `all_ok_requires_human_gate` / `error` 写入脚本、README、RUNS 与测试断言；全 `ok` 只落到 `all_ok_requires_human_gate`
- [ ] 边界声明（示例参数、非法律要求、非合规结论、不替代法务与发布决策）在 README 与脚本 `note` 字段各出现一次
- [ ] `practice.py` 4 个 TODO 默认 skip；`tests/test_b14.py` 覆盖编排/缺陷副本/release 建议/错误/相对路径/汇总规则/练习断言
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（写作会话未执行；待调度方实跑，见 `RUNS.md`）
- [ ] 不把密钥写进代码；不联网、无 API key、无 GPU、无 Docker

## 文档与复跑

- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含公共夹具相对路径与预期输出字段
- [ ] `RUNS.md` 如实标未跑/未验证；`review-record.md` 写“B14 未改 body，映射在 wrapper，公共源修改请求已提”
- [ ] 未建 `book/track-b/assets/images/b14/`；复用共享正文 2 张图与 10 张表
- [ ] 未改主 `book/_quarto.yml`、`book/track-b/_quarto-publish.yml`、`published.txt`、`modules.json`、其他章；`book/track-b/_quarto.yml` 只加一行 `- 14-compliance-risk.qmd` 预览条目（第 10 轮确认在 13 之后）；`book/track-b/index.qmd` 在 B13 后补 `- [B14 合规与风险](14-compliance-risk.qmd)` 预览目录项（第 5/10 轮）；`GLOSSARY.md` 19 条合规术语已恢复（第 10 轮）
