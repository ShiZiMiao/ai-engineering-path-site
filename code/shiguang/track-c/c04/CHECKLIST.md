# C4 检查清单

## 内容与边界

- [ ] H1 为 `# 部署与推理优化`，不写章号；生成章 `book/track-c/04-inference-optimization.qmd` 由 `build_track_common.py` 组装，共享段不手改
- [ ] wrapper §1 为“这份工作的真实一天”，收束句固定为“下面 §2 起是部署与推理优化的公共核心，性能基线、部署选型与生产配置口径以公共源为准。”
- [ ] 共享标记恰好一对，`BEGIN` 与 `END` 之间只空行
- [ ] 3 个概念簇：C-INF-1 推理成本与性能基线；C-INF-2 部署形态与选型；C-INF-3 生产配置与容量/降级；不另加第四簇
- [ ] §1 只按名称回链 C2 评测协议与 C3 发布门；不写内部案例编号 §6.x；不新增数据事实/ID/schema/seed/读数
- [ ] 成本/容量为示例参数，非报价、非实测；夹具标“测试夹具，不是数据集”
- [ ] 基础册引用均带“基础册”前缀（含第 39/13/15/36/59/62/6/10 章）；不重讲基础册第 51/39 章同层；不展开 C2 评测方法、C3 部署实现、C5 监控漂移、C7 训练显存、C12 引擎实现与调优
- [ ] L1/L2 离线 CPU-only；L3 真实引擎/GPU/量化/云端推理只给地图并标“未验证”
- [ ] 不写就业承诺、具体低代码/Agent 平台产品、模型名/版本、价格/榜单/公司名单、真实密钥

## 代码与工程

- [ ] 公共模块 `code/shiguang/common/inference-deploy/` 为六个子命令的唯一实现；c04 只编排调用与过载副本，不重造检查逻辑
- [ ] `serving_drill.py --mode run` 默认读公共夹具；命令行相对路径按调用者 cwd 解析；退出码 0 仅 `ok`、1 `fail`/`ok_with_skip`/`skip`、2 参数或输入错误
- [ ] `serving_drill.py --mode overload` 只写 `out/overload/` 副本，不改公共夹具源；覆盖 `ok_with_skip` 与 `fail` 都退 1
- [ ] `practice.py` 4 个 TODO 默认 skip；`tests/test_c04.py` 覆盖编排/失败/错误/相对路径/过载副本/汇总规则
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（待调度方实跑）
- [ ] 不把密钥写进代码；不联网、无 API key、无 GPU、无 Docker

## 文档与复跑

- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含公共夹具相对路径与预期输出字段
- [ ] `RUNS.md` 实跑结果；未验证项如实标“未验证”
- [ ] `review-record.md` 按内容规范写意图、改动、我跑了什么、我查了什么、发现、结论、残余风险
- [ ] 未建 `book/track-c/assets/images/c04/`；§1 用文字场景不配专属图
- [ ] 未改主 `book/_quarto.yml`、`book/_quarto-publish.yml`、`book/common/inference-deploy/body.qmd`、其他章、`published.txt`
