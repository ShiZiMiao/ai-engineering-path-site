# C5 检查清单

## 内容与边界

- [ ] H1 为 `# 监控与 MLOps`，不写章号；生成章 `book/track-c/05-monitoring-mlops.qmd` 由 `build_track_common.py` 组装，共享段不手改
- [ ] wrapper §1 为“这份工作的真实一天”，收束句固定为“下面 §2 起是监控与 MLOps 的公共核心，可观测性、告警与 SLO、漂移与 MLOps 复现口径以公共源为准。”
- [ ] 共享标记恰好一对，`BEGIN` 与 `END` 之间只空行
- [ ] 3 个概念簇：C-MON-1 可观测性；C-MON-2 告警、SLO 与回滚/事故响应；C-MON-3 漂移、质量监控与 MLOps 复现闭环；不另加第四簇
- [ ] §1 只按名称回链 C1–C4 交付物；不写内部案例编号 §6.x；不新增数据事实/ID/schema/seed/读数
- [ ] 夹具标“测试夹具，不是数据集；不用于业务读数/不作为案例数据引用”；SLO/阈值/窗口为示例参数，非承诺、非实测、非平台事故/读数
- [ ] 基础册引用均带“基础册”前缀（含第 13/47/50/58/62 章及回链章）；不重讲基础册第 13/47/50/58/62 章同层；不展开 C2 评测方法、C3 部署与回滚实现、C4 推理基线、C6 合规、C12 引擎内部
- [ ] L1/L2 离线 CPU-only 夹具回放；L3 真实 APM/追踪/告警/托管 MLOps 只给地图并标“未验证”
- [ ] 不写就业承诺、具体低代码/Agent 平台产品、模型名/版本、价格/榜单/公司名单、真实密钥

## 代码与工程

- [ ] 公共模块 `code/shiguang/common/monitoring-mlops/` 为六个子命令的唯一实现；c05 只编排调用与缺陷副本，不重造检查逻辑
- [ ] `monitoring_drill.py --mode run` 默认读公共夹具；命令行相对路径按调用者 cwd 解析；退出码 0 仅 `ok`、1 `fail`/`ok_with_skip`/`skip`、2 参数或输入错误
- [ ] `monitoring_drill.py --mode defects` 只写 `out/defects/` 副本，不改公共夹具源；覆盖 `ok_with_skip` 与 `fail` 都退 1
- [ ] `practice.py` 4 个 TODO 默认 skip；`tests/test_c05.py` 覆盖编排/失败/错误/相对路径/缺陷副本/汇总规则
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（2026-12-24 首轮实跑见 `RUNS.md`；第 1 轮修改后待调度方复跑）
- [ ] 不把密钥写进代码；不联网、无 API key、无 GPU、无 Docker

## 文档与复跑

- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含公共夹具相对路径与预期输出字段
- [ ] `RUNS.md` 实跑结果；未验证项如实标“未验证”
- [ ] `review-record.md` 按内容规范写意图、改动、我跑了什么、我查了什么、发现、结论、残余风险
- [ ] 未建 `book/track-c/assets/images/c05/`；§1 用文字场景不配专属图
- [ ] 未改主 `book/_quarto.yml`、`book/_quarto-publish.yml`、其他章、`published.txt`；`book/common/modules.json` 已由调度方登记 `monitoring-mlops`
