# C6 检查清单

## 内容与边界

- [ ] H1 为 `# 合规与风险`，不写章号；生成章 `book/track-c/06-compliance-risk.qmd` 由 `build_track_common.py` 组装，共享段不手改
- [ ] wrapper §1 为“这份工作的真实一天”，收束句固定为“下面 §2 起是合规与风险的公共核心，许可、标识、内容安全与事故响应口径以公共源为准。”
- [ ] 共享标记恰好一对，`BEGIN` 与 `END` 之间只空行
- [ ] 3 个概念簇：数据、内容、模型许可与授权；内容安全与风险评估；事故响应、备案/报告与合规运营；不另加第四簇
- [ ] §1 只按名称回链 C1–C5 交付物；不写内部案例编号 §6.x；不新增数据事实/ID/schema/seed/读数
- [ ] 夹具标“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”；规则/评分/策略/复核周期为示例参数，非法律要求、非合规结论、非真实组织读数
- [ ] 基础册引用均带“基础册”前缀（含第 33/47/50/60/62 章及回链章）；不重讲基础册第 33/47/50/60/62 章同层；不展开 C1–C5 实现、C7 分布式训练、C8 大规模数据、C10 对齐安全评测
- [ ] L1/L2 离线 CPU-only 夹具回放；L3 真实法务/备案/内容审核服务只给地图并标“未验证”
- [ ] 不提供法律意见或合规定论；不写具体法规条文编号、罚款数字、备案时限；不写就业承诺、具体平台/审核产品结论、价格、榜单、公司名单、真实密钥

## 代码与工程

- [ ] 公共模块 `code/shiguang/common/compliance-risk/` 为六个子命令的唯一实现；c06 只编排调用与缺陷副本，不重造检查逻辑
- [ ] `compliance_drill.py --mode run` 默认读公共夹具；命令行相对路径按调用者 cwd 解析；退出码 0 仅 `ok`、1 `fail`/`ok_with_skip`/`skip`、2 参数或输入错误
- [ ] `compliance_drill.py --mode defects` 只写 `out/defects/` 副本，不改公共夹具源；覆盖 `ok_with_skip` 与 `fail` 都退 1
- [ ] `practice.py` 4 个 TODO 默认 skip；`tests/test_c06.py` 覆盖编排/失败/错误/相对路径/缺陷副本/汇总规则
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（结果记入 `review-record.md` 的 `## 本次运行记录`）
- [ ] 不把密钥写进代码；不联网、无 API key、无 GPU、无 Docker

## 文档与复跑

- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含公共夹具相对路径与预期输出字段
- [ ] `RUNS.md` 只列预期输出与未验证项（读者版）；实际运行记录统一写 `review-record.md` 的 `## 本次运行记录`，未验证项如实标“未验证”
- [ ] `review-record.md` 为读者填写版，只保留 `## 本次运行记录` 模板；内部 review record 在 `review-record/c06.md`（不在读者路径）
- [ ] 未建 `book/track-c/assets/images/c06/`；§1 用文字场景不配专属图
- [ ] 未改主 `book/_quarto.yml`、`book/_quarto-publish.yml`、其他章、`published.txt`；`book/common/modules.json` 由调度方登记 `compliance-risk`
