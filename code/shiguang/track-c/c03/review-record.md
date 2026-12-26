# C3 review record

> 状态：**第 3 轮主编与读者双审通过并收尾（`stage=done`）；调度方已实跑终稿命令与 `quarto render book/track-c`（见 `RUNS.md`）**。

## 0. 第 2 轮小修（本轮）

按试读与审核遗留意见逐条修改：

1. **TLS/证书定义**：`body.qmd` §6（生成章 §6）在「HTTPS 用 TLS 保护传输并验证身份」后补「**TLS** 是 HTTPS 底层的加密传输协议，负责加密内容并校验对端身份；**证书**是站点的身份证明，写有域名与有效期，过期或域名不匹配会让握手失败。」
2. **向量/嵌入白话**：`body.qmd` §9（生成章 §9）在基础册第 21 章句后补「**嵌入**与**向量检索**的定义见基础册第 53、54 章」，并补「**向量**是一串数字（如 128 个数），**嵌入**（Embedding）把文本等对象表示成向量，语义相近的对象向量也相近；**向量列**就是存这些数字数组的表列，**向量维度**就是数组长度（所有行必须一致）」；「验证查询」补「是否与嵌入模型一致、近邻抽样是否合理」。
3. **§1 术语白话**：wrapper `wrapper-c.qmd` §1（生成章 §1）压缩为「配置与密钥 → 版本与镜像 → 本机服务 → 代理与 HTTPS → 日志 → 门禁与回滚 → 存储检查」，给构建标识、`.dockerignore`、转发头、发布门禁、连接串（DSN）等半句白话。
4. **§10 补 c03 说明**：`body.qmd` §10（生成章 §10）补 2 句：`code/shiguang/track-c/c03/` 的 `deploy_pipeline.py`（六项编排）、`deploy_drill.py`（`loopback`/`port-busy`/`fallback`）、`practice.py`（4 个 TODO），均在 `c03` 目录运行。
5. **练习 4 两条完整命令**：wrapper 必做 4（生成章必做 4）改为公共包目录下三条完整命令：`python main.py config`（`env_values=skip`、`status=ok_with_skip`、退出 1）、`python main.py config --env fixtures/fixture_env_values.env`（`env_values=pass`、`status=ok`、退出 0）、`python main.py config --config fixtures/fixture_config_bad_secret.json`（明文密钥被拦、退出 1）。
6. **症状→层映射**：`code/shiguang/track-c/c03/practice.py` `triage_layer` docstring 列出六个映射（`service_down→process`、`port_in_use→port`、`502→proxy_upstream`、`cert_expired→tls`、`old_process_still_running→version`、`storage_migration_failed→storage`）；`body.qmd` §11 表（生成章 §11）补「端口被占 | 端口」「版本没切换 / 旧进程未停 | 进程/端口」两行。
7. **`--check config` 与 `--env` 空串**：`deploy_pipeline.py` 把 `--env ""` 当作“省略此项”（`env` 置 `None`，不传 `--env`），其余键空串回到默认；`README.md` 说明默认总是带 `--env`、要看 `ok_with_skip` 直接在公共包目录跑 `python main.py config`；`tests/test_c03.py` 新增 `test_pipeline_empty_env_means_omit`。
8. **`deploy_drill.py` 写日志与启动失败**：`run_loopback` 写日志目录/文件处 `try/except OSError` 返回 `status="fail"`、`error="无法写入日志文件 …"`、`reason` 指向 `--log` 或 `fallback`（不写成“环境禁止监听”）；`_start_service` 抛 `StartFailed` 时 `loopback`（两处）与 `port-busy` 均返回 `status="fail"` + `returncode`，不回溯；`tests/test_c03.py` 新增 `test_drill_loopback_unwritable_log_is_clear_fail`；`README.md` 同步说明。
9. **练习 8 门禁演练**：wrapper 必做 8（生成章必做 8）改为：在 `c03` 把正常夹具 `../../common/docker-linux/fixtures/fixture_release.json` 复制到 `out/release_no_gate.json`（不改公共夹具源），在副本删 `regression_gate_status`（或设为 `"skip"`），跑 `python deploy_pipeline.py --checks release --release out/release_no_gate.json` 观察 `failed` 含 `regression_gate_status`、退出码 1；恢复后回绿；再用 `fixture_release_bad.json` 看多个阻断项。

另：为保持正文 8,300 上限，本轮对 `body.qmd`/`wrapper-c.qmd` 部分重复说明做了等义压缩（§2、§4、§6、§8 与章末参考思路/选做/挑战措辞），不改变结构、不删知识点。

## 1. 第 1 轮修改（上一轮）

按主编审核与读者试读的 13 条意见逐条修改：

1. **假绿门禁（事实错误）**：`code/shiguang/common/docker-linux/release_check.py` 第 9 项 `regression_gate_status` 缺失或为 `skip` 由 `skipped(...)` 改为 `check("fail", ...)`，阻断发布；`common.py` 的 `report()` 增加 `blocking_skips`，新增 `ok_with_skip` 状态，`exit_code_for()` 改为仅 `status="ok"` 返回 0，`ok_with_skip`/`skip`/`fail` 返回 1。同步 `tests/test_docker_linux.py`（新增 `test_release_missing_gate_status_blocks`、`test_release_gate_skip_blocks`，更新 `config`/`proxy`/`release` 与 CLI 退出码断言）、`main.py` 模块说明、`_selfcheck.py`（`config` 带 `--env`）、`run_checks.sh`、`README.md`、`RUNS.md`、`CHECKLIST.md`、`review-record.md`；更新公共 `body.qmd`（§5/§7/§8/§10/§11/§12 的 `status` 与 skip 语义）。
2. **§3 指针悬空**：`body.qmd` §3 本机回环服务段改为“`mini_service.py` 就是这个服务，启动与探测命令见共享代码一节”；§10 命令块与表格补出 `python mini_service.py --port 8080 --version 0.2.0 --env local --log logs/app.log` 与 `# 另开一个终端：python main.py health --url http://127.0.0.1:8080/health`，并补一段 `mini_service.py` 行为说明。
3. **`health --url` 不可达语义**：`body.qmd` §3 优雅停机段改为“`--url` 不可达记 `fail`、退出 1（不是 `skip`）；不允许监听时用 `--fixture` 夹具，或在 `c03` 用 `fallback` 输出 `skip` 并写原因”；公共 `README.md` `health` 行与 §5 同步。
4. **`deploy_drill.py` 证据真实化**：改为启动 `mini_service.py` 真实子进程（`loopback`：子进程 `pid`、端口、健康响应 `version`、优雅停机 `exit_code`、日志事件 `shutdown_requested`/`stopped`、停机后再探不可达，并加 `killed` 子进程对照（非零退出码、停机后不可达））；`port-busy` 改为旧版本子进程（`0.1.0`）占端口、新版本子进程（`0.2.0`）绑定失败退出、旧端口仍返回 `0.1.0`、再查 `version_after`；`mini_service.py` 增加 `--stop-on-stdin-eof` 供跨平台确定性优雅停机与 `MiniHTTPServer` 禁止端口复用；`body.qmd` §3 与 wrapper 必做 3 同步写清可观察证据。
5. **练习 4 命令与 cwd**：wrapper 必做 4 与 c03 `README.md` 均改为“在公共包目录（`code/shiguang/common/docker-linux`）跑 `python main.py config --env fixtures/fixture_env_values.env`”，并写明缺陷夹具相对路径 `fixtures/fixture_config_bad_secret.json` 也在公共包目录下。
6. **`.env.example` 规则口径**：`body.qmd` §5 改为“必需密钥键齐全且为占位值（其他键可写普通值，但不得命中密钥样式）”；`config_check.py` 的 pass 文案改为“必需密钥键为占位值，其他键未命中密钥样式”，与 `fixture_env.example` 中的 `SHIGUANG_LOG_LEVEL=INFO` 一致；wrapper §1 同步为“密钥键只有键名与占位值”。
7. **§10 层级口径**：`body.qmd` §10 本节目标改为“能按 README 从零跑通六个子命令并读懂 `status`/退出码（L1）；能注入缺陷看门禁从通过变失败……（L2）”；wrapper L1 验收同步写 `status` 四值与退出码（`ok` 才 0）。
8. **`deploy_pipeline.py` 相对路径**：新增 `_resolve(value, cwd)` 与 `run_pipeline(..., cwd=...)`，命令行相对路径按调用者 cwd 解析成绝对路径再交给公共 `main.py`；`main()` 传 `cwd=Path.cwd()`；默认给 `config` 传 `--env` 公共夹具（`fixture_env_values.env`）；测试新增 `test_pipeline_relative_path_resolves_from_caller_cwd`。
9. **Windows `WinError 10013`**：`deploy_drill.py` 权限识别改为子进程 stderr 标记（`PermissionError`、`WinError 10013`、`Errno 10013`、`An attempt was made to access a socket`、`permission denied`、`forbidden by its access permissions`）命中即 `status="skip"` 并写原因；去掉未用的 `_listen_permission_error`/`PERMISSION_ERRNOS`。
10. **管理入口端口口径**：`body.qmd` §6 改为“只放行 80 与 443，管理入口不进公网白名单”，与 `contract.json` 的 `allowed_public_ports: [80, 443]` 及 `proxy_check.py` 一致。
11. **裸章号**：wrapper 第 15 行改为“基础册第 21/62/6/10 章支撑；基础册第 51 章只指向 C4”，生成章同步。
12. **方向 C 首页目录**：`book/track-c/index.qmd` 的“已上线试读”补 `- [C3 Docker、Linux 与上线部署](03-docker-linux-deploy.qmd)`，并在说明句补 C3 共用 Docker/Linux 上线部署。
13. **`ok_with_skip` 路径可达**：公共 `report()` 在“有通过项且有可选 skip”时返回 `ok_with_skip`（不再显示为 `ok`）；`deploy_pipeline.overall_status` 将子检查 `ok_with_skip`/`skip` 汇总为 `ok_with_skip`；`exit_code_for` 仅 `ok` 为 0；c03 `README.md` 预期输出与 `tests/test_c03.py` 的汇总/退出码用例同步。

## 2. 意图

为方向 C 第 3 章（C3）《Docker、Linux 与上线部署》维护 C 册 wrapper（`book/common/docker-linux/wrapper-c.qmd`）、公共核心正文（`book/common/docker-linux/body.qmd`，与公共源同步）、生成章（`book/track-c/03-docker-linux-deploy.qmd`）、公共代码 `code/shiguang/common/docker-linux/` 与 C 册专属薄封装/练习 `code/shiguang/track-c/c03/`。本轮按主编第 1 轮意见修正假绿门禁、skip 语义、回环演练证据、命令 cwd、规则一致性、层级口径与目录入口。

## 3. 我跑了什么

- 本轮作者环境**没有命令执行权限**：`python` / `py -3.12` / `pytest` / `ruff` / `compileall` / `scripts/count_cjk.py` / `build_track_common.py` 等命令均被环境拒绝（工具返回未授权），因此**未实跑**任何工程门、未运行 `deploy_pipeline.py`/`deploy_drill.py`/`pytest`/`ruff`/`build_track_common.py`/`quarto render`。
- 仅用 `grep`/`sed`/`md5sum`/`wc` 做静态核对：生成章共享段（第 38–263 行）md5 与 `book/common/docker-linux/body.qmd` 一致（`f0b5546ce8eff570e038f7ceed39afd3`）；共享标记在生成章第 37/264 行、wrapper 第 37/39 行；wrapper 1,000+ / body 6,363 / 生成章 8,769 raw CJK（去代码块 108、章首 362 后正文 8,299，≤8,300，待 `count_cjk.py` 复核）；生成章与 wrapper 均无“方向 A/B/C”、裸章号、手写图表号、`§6.`；基础册引用均带“基础册”前缀。
- 待调度方实跑清单见 `code/shiguang/track-c/c03/RUNS.md` 与 `code/shiguang/common/docker-linux/RUNS.md`。

## 4. 我查了什么

- `code/shiguang/common/docker-linux/release_check.py:166-177`（回归门禁缺失/skip 原为 `skipped`）、`common.py:87-126`（`report`/`exit_code_for` 原逻辑）、`health_check.py:198-202`（`--url` 不可达原为 fail）、`config_check.py:154-170`（`.env.example` 原 pass 文案）、`mini_service.py`（原无线程起停与 stdin 停机路径）、`tests/test_docker_linux.py`（原 `status == "ok"` 与 CLI 退出码断言）。
- `book/common/docker-linux/body.qmd` §3/§5/§6/§7/§8/§10/§11/§12 与 `book/common/docker-linux/wrapper-c.qmd` 第 15、47–55、73、91 行；`book/track-c/03-docker-linux-deploy.qmd` 同位置。
- `code/shiguang/track-c/c03/deploy_drill.py`（原 `run_loopback` 线程模式、`run_port_busy` socket 占用、`_listen_permission_error` 仅 errno 1/13）、`deploy_pipeline.py`（原 `cwd=COMMON` 下相对路径未解析、默认配置未传 `--env`、`overall_status` 未处理 `ok_with_skip`）、`tests/test_c03.py`、`README.md`、`RUNS.md`、`CHECKLIST.md`。
- `book/common/modules.json`（已含 `docker-linux`：A13/B11 pending true，C3 pending false）、`book/track-c/_quarto.yml`（第 13 行已含 `03-docker-linux-deploy.qmd`）、`book/track-c/index.qmd`（已补 C3 入口）。

## 5. 发现

- 原 `report()` 在 `skipped` 非空且 `passed` 非空时返回 `ok`，导致“未确认的发布门禁”与“缺 `--env` 的配置检查”都被当作通过；统一改为 `ok_with_skip` 且只有 `ok` 退出 0 后，`body`/`README`/`c03` 中所有预期输出与测试必须一起改，否则会出现文档与代码再次不一致。
- 原 `run_loopback` 是同进程线程（`pid=os.getpid()`），不具备“子进程退出码/被杀/版本没切换”的证据；本轮改为子进程后，`mini_service.py` 需要一个跨平台确定性优雅停机入口，故加 `--stop-on-stdin-eof`（默认关闭、不影响 `/health` 行为）；`port-busy` 改为同端口双版本进程，直接演示“旧进程未停导致版本没切换”。
- `deploy_pipeline.py` 调用公共 `main.py` 时以 `cwd=COMMON` 启动子进程，命令行相对路径需先按调用者 cwd 解析，否则 `c03` 内夹具与仓库根相对路径都会指向错误位置。
- `body.qmd` 在本轮同时被公共源压缩过长度（与前一轮文本不同），已按当前 `body.qmd` 同步生成章共享段；若公共源继续改 `body.qmd`，需重新运行 `build_track_common.py`。
- `deploy_pipeline.py` 默认给 `config` 传 `--env`，使默认六项编排在“全通过才 0”的口径下得到 `status=ok`；不带 `--env` 的 `config` 仍可通过 `--checks config` 观察 `ok_with_skip`。

## 6. 结论

13 条修改已逐条落实（详见第 1 节）；生成章共享段与 `body.qmd` byte-identical；`wrapper-c.qmd` 与生成章同位置同步。工程门、命令与 render 未实跑，待调度方回填 `RUNS.md` 后再确认；未把未跑项写成已通过。

## 7. 残余风险

- 本会话命令执行权限被拒，`deploy_drill.py` 的子进程启停、`--stop-on-stdin-eof`、Windows `CTRL_BREAK_EVENT`/`WinError 10013` 分支、`deploy_pipeline.py` 的路径解析与 `pytest`/`ruff`/`format` 均未实跑；常见风险是 `ruff format` 需整理、子进程读 started 行在 Windows 缓冲下超时、`pytest` 中 `tmp_path` 用例与公共夹具契约字段不一致。
- 公共 `body.qmd` 本轮有公共源与 C3 两次改动叠加，需 `build_track_common.py --check` 确认与生成章 0 diff；若公共源后续再改 `body.qmd`，生成章需重生成。
- `code/shiguang/common/docker-linux/` 与 `book/common/docker-linux/body.qmd` 由公共源任务与 C3 任务共同修改，需确认并行会话未覆盖本轮改动。
- macOS/Linux、远端 CI、浏览器渲染、真实 Docker/nginx/Caddy/HTTPS/CI/PostgreSQL/pgvector 未验证（后者按设计只在 L3 地图）。
