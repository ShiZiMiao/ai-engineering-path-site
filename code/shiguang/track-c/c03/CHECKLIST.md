# C3 检查清单

## 内容与边界

- [ ] H1 为 `# Docker、Linux 与上线部署`，不写章号；生成章 `book/track-c/03-docker-linux-deploy.qmd` 由 `build_track_common.py` 组装，共享段不手改
- [ ] wrapper §1 为“这份工作的真实一天”，收束句固定为“下面 §2 起是 Docker、Linux 与上线部署的公共核心，镜像、部署与层级口径以公共源为准。”
- [ ] 共享标记恰好一对，`BEGIN` 与 `END` 之间只空行
- [ ] 3 个概念簇：C-DEP-1 Linux 进程/文件/网络与本地服务；C-DEP-2 容器镜像、配置与环境；C-DEP-3 上线部署：反向代理/HTTPS/日志/进程管理/CI/CD 与回滚；不另加第四簇
- [ ] §1 只按名称回链 C2 交付物（评测协议、回归门禁、复现清单）；不写内部案例编号 §6.x；不新增数据事实/ID/schema/seed/读数
- [ ] 存储切换固定措辞：“C 册没有既有 SQLite 降级存储，本节只做通用检查演练，不连真实数据库、不装 PostgreSQL”，不写“已完成迁移/已切换”
- [ ] 基础册引用均带“基础册”前缀（含第 21/62/6/10 章支撑回链）；第 51 章只指向 C4；不重讲基础册第 11/12/13/15 章同层；不展开 C4/C5/C12
- [ ] L1/L2 离线 CPU-only；本机回环优先，环境不允许监听时配置/模拟兜底并写明 `skip`（不算通过）；L3 真实 VPS/Docker/HTTPS/CI/PG 只给地图并标“未验证”
- [ ] 不写就业承诺、具体低代码/Agent 平台产品、模型名/版本、价格/榜单/公司名单、真实密钥/域名/IP/个人信息

## 代码与工程

- [ ] 公共模块 `code/shiguang/common/docker-linux/` 为六项检查与 `mini_service` 的唯一实现；c03 只编排调用与回环演练，不重造检查逻辑
- [ ] 公共 `report`/`exit_code_for`：只有 `status=ok` 退出 0；`ok_with_skip`/`skip`/`fail` 退出 1；`release` 缺 `regression_gate_status` 或为 `skip` 记 `fail` 阻断；`health --url` 不可达记 `reachable` fail、退出 1
- [ ] `deploy_pipeline.py` 默认读公共夹具并给 `config` 传 `--env`；命令行相对路径按调用者 cwd 解析；退出码 0 仅 `ok`、1 `fail`/`ok_with_skip`/`skip`、2 参数或输入错误
- [ ] `deploy_drill.py` 只连 `127.0.0.1`、子进程起停：`loopback` 记录 `pid`/`port`/`version`/`exit_code`/日志事件/`killed` 对照；`port-busy` 用旧进程（0.1.0）占端口、新进程（0.2.0）绑定失败；`fallback` 只读夹具并标 `skip`；权限错误（含 WinError 10013）返回 `skip` 并写原因
- [ ] `fixtures/constructed_repro_manifest.json` 与 C2 `repro_check.py` 的 8 个顶层字段对齐，标“构造示例/测试夹具，不是数据集”
- [ ] `tests/test_c03.py` 覆盖编排/失败/错误/相对路径/门禁缺失阻断、回环/端口占用/兜底；`practice.py` 4 个 TODO 默认 skip
- [ ] `pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`（待调度方实跑）
- [ ] 不把密钥写进代码；不联网、无 API key、无 GPU、无 Docker、不连真实数据库

## 文档与复跑

- [ ] `README.md` 从零可复跑，命令按 cwd 写清，含公共夹具的 `../../common/docker-linux/fixtures/...` 相对路径与 `--env` 完整命令
- [ ] `RUNS.md` 实跑结果待调度方回填；未验证项如实标“未验证”
- [ ] `review-record.md` 按内容规范 §2.10 写意图、改动、我跑了什么、我查了什么、发现、结论、残余风险
- [ ] 未先建 `book/track-c/assets/images/c03/`；§1 如需拓扑图先提需求，确认后最多 1 对浅/深 SVG
- [ ] 未改主 `book/_quarto.yml`、`book/_quarto-publish.yml`、`book/common/docker-linux/body.qmd`、其他章、`published.txt`
