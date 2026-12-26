# C3 Docker、Linux 与上线部署：上线前检查单编排、回环演练与练习

> **数据声明**：本目录 `fixtures/` 与公共模块 `code/shiguang/common/docker-linux/fixtures/` 的配置、代理、发布、存储检查单、健康状态、复现清单都是**测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；占位域名用 `.invalid`，密钥样式字符串为 `sk-fixture...` 构造值。不调用 Docker、不访问外网、不连接真实数据库、不调真实模型/API、无 GPU、无 API key。

本目录是方向 C 第 3 章（C3）《Docker、Linux 与上线部署》的 C 册专属薄封装与练习。配置/密钥、镜像构建清单、反向代理/HTTPS、健康检查、发布门禁、存储切换检查的唯一实现在公共模块 `code/shiguang/common/docker-linux/`；本目录只做三件 C 侧的事：

1. **上线前检查单编排**（`deploy_pipeline.py`）：依次只读调用公共模块六个检查，汇总 `status` 与退出码；不重造检查逻辑；命令行相对路径按调用者 cwd 解析后再交给公共子进程（默认参数指向公共夹具 `../../common/docker-linux/fixtures/`，默认给 `config` 带 `--env fixtures/fixture_env_values.env`）；
2. **本机进程与回环服务实验**（`deploy_drill.py`）：用子进程启动公共模块 `mini_service.py`：`loopback` 记录真实子进程 `pid`、端口、健康响应 `version`、优雅停机退出码与日志事件（`shutdown_requested`/`stopped`），并做一次 `killed` 对照（非零退出码、停机后不可达）；`port-busy` 用旧版本（`0.1.0`）子进程占端口、新版本（`0.2.0`）在同端口绑定失败退出，演示端口被占与版本没切换；环境禁止监听时走 `fallback` 夹具路径并标 `skip`；
3. **练习起点**（`practice.py` + `tests/test_c03.py`）：4 个 TODO，未实现时 pytest 自动 skip。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；`fixtures/constructed_repro_manifest.json` 是构造示例，字段与 C2 的 `repro_check.py` 对齐（8 个顶层字段：`code_version`/`data_version`/`model_card`/`hyperparams`/`seed`/`environment`/`command`/`result_record`）。
- 「存储上线路线」只做通用切换检查单与配置校验：**C 册没有既有 SQLite 降级存储，本节只做通用检查演练，不连真实数据库、不装 PostgreSQL**，不写「已完成迁移/已切换」。
- L1/L2 不调用真实模型 API/GPU、不访问外网、不要求 Docker daemon、云服务器、域名/证书或真实数据库；只连 `127.0.0.1` 回环。
- §1 只按名称回链 C2 的评测协议、回归门禁、复现清单，不引用具体评测读数。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-c/c03
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库。

## 2. 命令链与预期输出

在 `code/shiguang/track-c/c03` 目录执行（默认参数指向公共模块 `../../common/docker-linux/fixtures/` 的测试夹具）：

```powershell
python deploy_pipeline.py
python deploy_pipeline.py --checks proxy --proxy ../../common/docker-linux/fixtures/fixture_proxy_bad.json
python deploy_pipeline.py --checks release --release ../../common/docker-linux/fixtures/fixture_release_bad.json
python deploy_pipeline.py --checks config --config fixtures/does_not_exist.json
python deploy_drill.py loopback
python deploy_drill.py port-busy
python deploy_drill.py fallback
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

> 公共夹具的相对路径是 `../../common/docker-linux/fixtures/...`（从 `c03` 出发：`track-c/c03` → `shiguang` → `common`）。`deploy_pipeline.py` 会先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共 `main.py`，所以 `fixtures/constructed_repro_manifest.json` 这类 c03 内相对路径也能正确找到；不要写成 `../common/...`，它会解析到 `track-c/common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python deploy_pipeline.py`：退出码 0，`status="ok"`，`summary` 为 6 项、`ok=6`、`fail=0`、`skip=0`、`error=0`；默认给 `config` 传入 `--env ../../common/docker-linux/fixtures/fixture_env_values.env`，所以 `config` 子命令 `status=ok`。编排脚本默认总是带 `--env`；要观察 `config` 缺 `--env` 时的 `ok_with_skip`（退出 1），直接在公共包目录跑 `python main.py config`。`--env ""` 按“省略此项”处理（不传 `--env`）。
- `--checks proxy --proxy .../fixture_proxy_bad.json`：退出码 1，`status="fail"`，该检查 `failed` 含 `domain`、`upstream`、`listen`、`https_redirect`、`renewal_auto`、`exposed_ports`。
- `--checks release --release .../fixture_release_bad.json`：退出码 1，`status="fail"`，`failed` 含 `version_build`、`secret_leak`、`secret_refs`、`log_fields`、`gate_and_repro_refs`、`release_checks`、`regression_gate_status`、`rollback`。
- `--checks config --config fixtures/does_not_exist.json`：退出码 2，`status="error"`，该检查 `returncode=2`，`error` 含文件不存在提示。
- `python deploy_drill.py loopback`：退出码 0，`status="pass"`，输出子进程 `pid`、`port`、健康响应 `version="0.2.0"`、`health.status="ok"`、优雅停机 `exit_code=0`、`stopped_reachable=false`、`log_events` 含 `shutdown_requested` 与 `stopped`、`log_fields` 含 `request_id` 等字段；`killed` 对照含 `returncode` 非 0 与 `reachable_after=false`。环境禁止监听 `127.0.0.1` 时改为退出码 0、`status="skip"`、`reason` 写明「环境禁止监听…skip 不算通过」；日志路径不可写时退出码 1、`status="fail"`、`error` 写明「无法写入日志文件 …」，不会写成「环境禁止监听」；`mini_service.py` 启动失败（非权限原因）时同样返回 `status="fail"`、退出码 1，不回溯。
- `python deploy_drill.py port-busy`：退出码 0，`status="pass"`，输出 `old_pid`、`old_version="0.1.0"`、第二进程 `second_returncode` 非 0（绑定失败）、`version_after="0.1.0"`、`port_busy_detected=true`、`evidence` 两条说明与两条 `hints`。环境禁止绑定时 `status="skip"`。
- `python deploy_drill.py fallback`：退出码 0，`status="skip"`，`reason` 写明「未启动本机回环服务，仅做夹具/模拟兜底；skip 不算通过」，`fixture_status="ok"`。
- 退出码约定：`deploy_pipeline.py` 0 仅当 `status="ok"`；1 任一子检查 `fail` 或 `ok_with_skip`/`skip`；2 参数/输入/公共模块缺失（`error`）。`deploy_drill.py` 0 `pass` 或 `skip`；1 `fail`；2 参数/输入错误。
- 公共模块与编排层 `status`：`ok`（全通过，退出 0）、`ok_with_skip`（有通过项但有可选 skip，**不算全通过**）、`skip`（全跳过）、`fail`（失败或必需项被跳过，如回归门禁缺失/`skip`）；后三者退出 1。必须在 README 或运行记录里写明 `skip` 原因与替代检查。
- 公共模块输出 JSON 的 `note` 字段均为「测试夹具，不是数据集；不用于业务读数/不进入案例圣经」。
- `pytest`：编排、失败/错误路径、回环/端口占用/兜底、练习 4 个 TODO；`practice` 未实现时 4 个断言用例自动 skipped（未实现不是环境问题）。
- `out/`、`logs/` 是运行产物，已在 `.gitignore` 中忽略，不提交仓库、不发布。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 配置与密钥检查 | `common/docker-linux/config_check.py` | 不重复实现，只编排调用 |
| 镜像构建清单静态校验 | `common/docker-linux/image_check.py` | 不重复实现 |
| 反向代理/HTTPS 静态校验 | `common/docker-linux/proxy_check.py` | 不重复实现 |
| 进程/回环健康检查 | `common/docker-linux/health_check.py`、`mini_service.py` | 起停演练与夹具兜底 |
| 发布门禁与回滚检查 | `common/docker-linux/release_check.py` | 不重复实现 |
| 存储切换检查单 | `common/docker-linux/storage_check.py` | 不重复实现，通用检查不连真实数据库 |
| 上线前检查单编排 | 本目录 `deploy_pipeline.py` | C 侧示例 |
| 本机进程/回环实验 | 本目录 `deploy_drill.py` | C 侧示例 |

公共模块 CLI 与契约见 `code/shiguang/common/docker-linux/README.md`；`health --url` 只允许 `http://127.0.0.1` 或 `http://localhost`，服务未启动/不可达时记 `reachable` fail、退出 1（不是 `skip`）。公共模块的 `config` 默认不提供环境值文件，此时 `env_values` 为 `skip`、`status=ok_with_skip`、退出 1；在公共包目录（`code/shiguang/common/docker-linux`）显式加 `--env fixtures/fixture_env_values.env`（构造占位值，不是真实密钥）后 `status=ok`、退出 0。

## 4. 练习

`practice.py` 有 4 个 TODO，输入输出约定写在 docstring 里：

1. `triage_layer(symptom)`：按症状返回先查的层（`process`/`port`/`proxy_upstream`/`tls`/`version`/`storage`）；未知症状抛 `ValueError`。
2. `can_release(release)`：发布清单的简化门禁判定，返回 `(可发布, 阻断原因列表)`；`build_id` 为 `latest`、`regression_gate_status` 非 `pass`、回滚清单缺项或与当前版本相同都阻断。
3. `missing_storage_fields(plan)`：返回存储切换检查单缺失的 11 个必填字段（固定顺序）；`verified_on_real_instance=false` 是合法值，不算缺失。
4. `redact_log_fields(record)`：返回脱敏后的日志记录，不修改输入；键名含 `password`/`secret`/`token`/`api_key` 或值含 `sk-` 样式的替换为 `<redacted>`。

`tests/test_c03.py` 的四个 `*_assertions` 用例在未实现时自动 skip，实现后自动按断言校验，不需要手动“去掉 skip”。
## 5. 边界与未验证项

- 本目录是 C3 的薄封装与练习，不是新数据集；不新增数据登记，不改公共模块定义与其他章。
- 不重讲基础册第 11/12/13/15/36 章同层；不展开 C4 推理优化、C5 监控/MLOps、C12 引擎内部；第 21/62 章只作支撑回链，第 51 章只指向 C4。
- 术语统一：镜像/容器/仓库、反向代理/TLS 终止、发布门禁/回滚；存储检查措辞固定为“C 册没有既有 SQLite 降级存储，本节只做通用检查演练，不连真实数据库、不装 PostgreSQL”。
- 不把静态配置校验/模拟说成真实 Docker/nginx/Caddy/CI/PostgreSQL 执行结果；L3 真实 VPS/Docker/HTTPS/CI/PostgreSQL 只给地图并标“未验证”，不写购买/注册/真实账号步骤。
- 本机未验证项（以实际为准）：macOS/Linux、CI、浏览器渲染、真实 Docker/nginx/CI/PostgreSQL、干净环境重装依赖；本轮工程门（`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`）由调度方实跑并回填 `RUNS.md` 与 `review-record.md`（待调度方实跑）。
- 写作时主流做法：容器镜像固定标签发布、反向代理做 TLS 终止与自动续期、进程管理器监督、结构化日志带请求 ID、CI/CD 发布门禁并按版本/配置/迁移回滚；工具与配置 2–3 年一变，请查最新官方文档：Dockerfile reference <https://docs.docker.com/reference/dockerfile/>；nginx <https://nginx.org/en/docs/>；Caddy <https://caddyserver.com/docs/>；systemd <https://systemd.io/>；Let’s Encrypt <https://letsencrypt.org/docs/>；GitHub Actions <https://docs.github.com/actions>；PostgreSQL <https://www.postgresql.org/docs/>；pgvector <https://github.com/pgvector/pgvector>。
