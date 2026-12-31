# B11 Docker、Linux 与上线部署：上线前检查单编排、B2 回归门禁接入、回环演练与练习

> **数据声明**：本目录 `fixtures/` 与公共模块 `code/shiguang/common/docker-linux/fixtures/`、`code/shiguang/common/evaluation/fixtures/` 的配置、代理、发布、存储检查单、健康状态、指标报告都是**构造示例/测试夹具，不是数据集；不用于正文读数、不进入案例圣经**；占位域名用 `.invalid`，密钥样式字符串为构造值。不调用 Docker、不访问外网、不连接真实数据库、不调真实模型/API、无 GPU、无 API key。

本目录是方向 B 第 11 章（B11）《Docker、Linux 与上线部署》的 B 册专属薄封装与练习。配置/密钥、镜像构建清单、反向代理/HTTPS、健康检查、发布门禁、存储切换检查的唯一实现在公共模块 `code/shiguang/common/docker-linux/`；模型能力回归评测门禁的唯一实现在公共模块 `code/shiguang/common/evaluation/`。本目录只做四件 B 侧的事：

1. **上线前检查单编排 + 接入 B2 回归门禁**（`release_pipeline.py`）：依次只读调用公共模块六个检查，汇总 `status` 与退出码；`--gate` 调用公共 `evaluation` 的 `gate` 对基线/候选夹具跑模型能力回归门禁，把结果写入发布清单副本（默认 `out/release_gated.json`）的 `regression_gate_status` 再交给公共 `release` 检查（先红后绿）；不重造检查逻辑；
2. **本机进程与回环服务实验**（`loopback_drill.py`）：用子进程启动公共模块 `mini_service.py`：`loopback` 记录真实子进程 `pid`、端口、健康响应 `version`、优雅停机退出码与日志事件（`shutdown_requested`/`stopped`），并做一次 `killed` 对照（非零退出码、停机后不可达）；`port-busy` 用旧版本（`0.1.0`）子进程占端口、新版本（`0.2.0`）同端口绑定失败退出，演示端口被占与版本没切换；环境禁止监听时走 `fallback` 夹具路径并标 `skip`；
3. **练习起点**（`practice.py` + `tests/test_practice.py`）：4 个 B 向 TODO，未实现时 pytest 自动 skip；
4. **夹具副本**（`fixtures/`）：发布清单副本 `release_b11.json`（`repro_manifest` 指向 b11 构造复现清单 `track-b/b11/fixtures/constructed_repro_manifest.json`）、缺门禁副本 `release_b11_no_gate.json`、门禁 `skip` 副本 `release_b11_gate_skip.json`、缺陷副本 `release_b11_bad.json`、构造复现清单 `constructed_repro_manifest.json`；不改公共 `fixture_release.json`。

> **同源示例消歧**：共享正文《共享最小代码与测试》会同时提到各册薄封装（如 `track-c/c03/` 与 `track-b/b11/`），那是公共源中的同源示例；本章练习与代码以 `code/shiguang/track-b/b11/` 为准，命令按 `b11/README.md` 执行。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；`fixtures/constructed_repro_manifest.json` 是构造示例/测试夹具，字段与 B2/C2 的复现清单口径对齐（8 个顶层字段：`code_version`/`data_version`/`model_card`/`hyperparams`/`seed`/`environment`/`command`/`result_record`）。
- **B 册没有既有 SQLite 降级存储，《存储上线路线》一节只做通用存储切换检查单演练，不连接真实数据库、不装 PostgreSQL**，不写「已完成迁移/已切换」。
- L1/L2 不要求 Docker daemon、真实服务器、云账号、域名、证书或真实数据库；只连 `127.0.0.1` 回环；不访问外网；不调真实模型/API。
- “这份工作的真实一天”一节只按名称回链 B2 的评测协议、回归门禁、复现清单与 B10 的指标口径、看板、报告，不引用具体读数。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-b/b11
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库。首次装 `pytest`/`ruff` 要联网一次；装完后 L1/L2 命令全部离线运行（不访问外网、不调用 Docker/真实数据库/真实模型）。

## 2. 命令链与预期输出

在 `code/shiguang/track-b/b11` 目录执行（默认参数指向公共模块 `../../common/docker-linux/fixtures/` 的测试夹具，`release` 默认用本目录 `fixtures/release_b11.json`）：

```powershell
python release_pipeline.py
python release_pipeline.py --gate
python release_pipeline.py --gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json
python release_pipeline.py --checks proxy --proxy ../../common/docker-linux/fixtures/fixture_proxy_bad.json
python release_pipeline.py --checks release --release fixtures/release_b11_no_gate.json
python release_pipeline.py --checks release --release fixtures/release_b11_gate_skip.json
python release_pipeline.py --checks release --release fixtures/release_b11_bad.json
python release_pipeline.py --checks config --config fixtures/does_not_exist.json
python loopback_drill.py loopback
python loopback_drill.py port-busy
python loopback_drill.py fallback
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

公共包（`code/shiguang/common/docker-linux`）的缺陷夹具命令：

```powershell
python main.py config
python main.py config --env fixtures/fixture_env_values.env
python main.py config --config fixtures/fixture_config_bad_secret.json
python main.py image
python main.py image --dockerfile fixtures/fixture_Dockerfile_bad --dockerignore fixtures/fixture_dockerignore_bad
python main.py proxy
python main.py proxy --proxy fixtures/fixture_proxy_bad.json
```

> 公共夹具的相对路径是 `../../common/docker-linux/fixtures/...`（从 `b11` 出发：`track-b/b11` → `shiguang` → `common`）；evaluation 夹具是 `../../common/evaluation/fixtures/...`。`release_pipeline.py` 会先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共脚本，所以 `fixtures/release_b11.json` 这类 b11 内相对路径也能正确找到；不要写成 `../common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python release_pipeline.py`：退出码 0，`status="ok"`，`summary` 为 6 项、`ok=6`、`fail=0`、`skip=0`、`error=0`。默认给 `config` 传入 `--env` 公共夹具，所以 `config` 子命令 `status=ok`。
- `python release_pipeline.py --gate`：`gate.status="pass"`（`gate.returncode=0`），写出 `out/release_gated.json`，其中 `regression_gate_status="pass"`；该副本交给 `release` 检查通过，整体退出码 0。
- `--gate --candidate .../fixture_candidate_degraded.json`：`gate.status="fail"`（`returncode=1`，`f1` 退化超容差），写出副本 `regression_gate_status="fail"`，`release` 检查 `failed` 含 `regression_gate_status`，整体退出码 1（先红）；去掉 `--candidate` 恢复后回绿。
- `--checks proxy --proxy .../fixture_proxy_bad.json`：退出码 1，`status="fail"`，该检查 `failed` 含 `domain`、`upstream`、`listen`、`https_redirect`、`renewal_auto`、`exposed_ports`。
- `--checks release --release fixtures/release_b11_no_gate.json`：退出码 1，`status="fail"`，`failed` 含 `regression_gate_status`（缺字段即阻断）。
- `--checks release --release fixtures/release_b11_gate_skip.json`：退出码 1，`status="fail"`，`failed` 含 `regression_gate_status`（`skip` 也算未确认）。
- `--checks release --release fixtures/release_b11_bad.json`：退出码 1，`status="fail"`，`failed` 含 `version_build`、`secret_leak`、`gate_and_repro_refs`、`log_fields`、`release_checks`、`regression_gate_status`、`rollback` 等。
- `--checks config --config fixtures/does_not_exist.json`：退出码 2，`status="error"`，该检查 `returncode=2`。
- `python loopback_drill.py loopback`：退出码 0，`status="pass"`，输出子进程 `pid`、`port`、健康响应 `version="0.2.0"`、`health.status="ok"`、优雅停机 `exit_code=0`、`stopped_reachable=false`、`log_events` 含 `shutdown_requested` 与 `stopped`、`log_fields` 含 `request_id` 等；`killed` 对照含 `returncode` 非 0 与 `reachable_after=false`。环境禁止监听 `127.0.0.1` 时改为退出码 0、`status="skip"`、`reason` 写明「环境禁止监听…skip 不算通过」（`skip` 表示兜底、不算通过）；日志路径不可写时退出码 1、`status="fail"`、`error` 写明「无法写入日志文件 …」。
- `python loopback_drill.py port-busy`：退出码 0，`status="pass"`，输出 `old_pid`、`old_version="0.1.0"`、第二进程 `second_returncode` 非 0（绑定失败）、`version_after="0.1.0"`、`port_busy_detected=true`、`evidence` 两条与 `hints` 两条。环境禁止绑定时 `status="skip"`。
- `python loopback_drill.py fallback`：退出码 0，`status="skip"`，`reason` 写明「未启动本机回环服务，仅做夹具/模拟兜底；skip 不算通过」，`fixture_status="ok"`。
- 退出码约定（两套工具口径不同）：
  - `release_pipeline.py`（编排层）与公共 `main.py`：`status` 为 `ok`（全通过，退出 0）、`ok_with_skip`、`skip`、`fail`（后三者退出 1，跳过不算通过）；参数/输入/公共模块缺失时为 `error`，退出 2。
  - `loopback_drill.py`（回环演练）：`status` 为 `pass`（退出 0）、`fail`（退出 1）、`skip`（退出 0，但表示环境不允许监听或只读夹具兜底，**不算通过**，是否通过以 `status == "pass"` 为准）；参数/输入错误退出 2。
- `pytest`：编排、失败/错误路径、门禁先红后绿、回环/端口占用/兜底、练习 4 个 TODO；`practice` 未实现时 4 个断言用例自动 skipped（未实现不是环境问题）。
- 读者复跑在本机看到的结果应回填到自己的运行记录副本；仓库里的 `RUNS.md` 与 `review-record.md` 是作者写作时的记录，不是让读者修改的审查文件。
- `out/`、`logs/` 是运行产物，已在 `.gitignore` 中忽略，不提交仓库、不发布。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 配置与密钥检查 | `common/docker-linux/config_check.py` | 不重复实现，只编排调用 |
| 镜像构建清单静态校验 | `common/docker-linux/image_check.py` | 不重复实现 |
| 反向代理/HTTPS 静态校验 | `common/docker-linux/proxy_check.py` | 不重复实现 |
| 进程/回环健康检查 | `common/docker-linux/health_check.py`、`mini_service.py` | 子进程起停演练与夹具兜底 |
| 发布门禁与回滚检查 | `common/docker-linux/release_check.py` | 不重复实现；传入 b11 发布清单副本 |
| 存储切换检查单 | `common/docker-linux/storage_check.py` | 不重复实现，通用检查不连真实数据库 |
| 模型能力回归评测门禁 | `common/evaluation/gate.py`（`main.py gate`） | `--gate` 调用并把结果接入发布清单副本 |
| 上线前检查单编排 | 本目录 `release_pipeline.py` | B 侧示例 |
| 本机进程/回环实验 | 本目录 `loopback_drill.py` | B 侧示例 |

公共模块 CLI 与契约见 `code/shiguang/common/docker-linux/README.md`；回归门禁 CLI 见 `code/shiguang/common/evaluation/README.md`。`health --url` 只允许 `http://127.0.0.1` 或 `http://localhost`，服务未启动/不可达时记 `reachable` fail、退出 1（不是 `skip`）。公共模块的 `config` 默认不提供环境值文件，此时 `env_values` 为 `skip`、`status=ok_with_skip`、退出 1；在公共包目录（`code/shiguang/common/docker-linux`）显式加 `--env fixtures/fixture_env_values.env`（构造占位值，不是真实密钥）后 `status=ok`、退出 0。

## 4. 练习

`practice.py` 有 4 个 TODO，输入输出约定写在 docstring 里：

1. `triage_layer(symptom)`：按症状返回先查的层（`process`/`port`/`proxy_upstream`/`tls`/`version`/`storage`）；未知症状抛 `ValueError`。
2. `can_promote(release)`：发布清单的简化门禁判定，返回 `(可发布, 阻断原因列表)`；`build_id` 为 `latest`、`regression_gate_status` 非 `pass`（含缺失/`skip`/`fail`）、回滚清单缺项或与当前版本相同都阻断。
3. `missing_repro_fields(manifest)`：返回构造复现清单缺失的 8 个顶层字段（固定顺序 `REPRO_FIELDS`）；值为 `None`/空串/空容器视为缺失。
4. `redact_log_record(record)`：返回脱敏后的日志记录，不修改输入；键名含 `password`/`secret`/`token`/`api_key` 或值含 `sk-` 样式的替换为 `<redacted>`。

`tests/test_practice.py` 的四个用例在未实现时自动 skip，实现后自动按断言校验，不需要手动“去掉 skip”。

## 5. 边界与未验证项

- 本目录是 B11 的薄封装与练习，不是新数据集；不新增数据登记，不改公共模块定义、公共夹具源与其他章。
- 不重讲基础册第 11/12/13/15/36/62 章同层；不展开 B12 推理优化、B13 监控/MLOps、B14 合规与风险；第 21/53/54 章作回链，第 51 章只指向 B12。
- 术语统一：镜像/容器/仓库、反向代理/TLS 终止、发布门禁/回滚、模型能力回归评测门禁（不是软件回归测试）；存储检查措辞固定为“B 册没有既有 SQLite 降级存储，《存储上线路线》一节只做通用存储切换检查单演练，不连接真实数据库、不装 PostgreSQL”。
- 不把静态配置校验/模拟说成真实 Docker/nginx/Caddy/CI/PostgreSQL 执行结果；L3 真实 VPS/Docker/HTTPS/CI/PostgreSQL 只给地图并标“未验证”，不写购买/注册/真实账号步骤。
- 本机未验证项（以实际为准）：macOS/Linux、CI、浏览器渲染、真实 Docker/nginx/CI/PostgreSQL、干净环境重装依赖；本轮工程门（`pytest`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`）结果见 `RUNS.md`。`RUNS.md` 与 `review-record.md` 是作者写作时的记录（写作环境未执行命令，全部标“未跑”），读者复跑后应在自己的副本里补运行记录，不需要改作者记录。
- 写作时主流做法：容器镜像固定标签发布、反向代理做 TLS 终止与自动续期、进程管理器监督、结构化日志带请求 ID、CI/CD 发布门禁并按版本/配置/迁移回滚；工具与配置 2–3 年一变，请查最新官方文档：Dockerfile reference <https://docs.docker.com/reference/dockerfile/>；nginx <https://nginx.org/en/docs/>；Caddy <https://caddyserver.com/docs/>；systemd <https://systemd.io/>；Let's Encrypt <https://letsencrypt.org/docs/>；GitHub Actions <https://docs.github.com/actions>；PostgreSQL <https://www.postgresql.org/docs/>；pgvector <https://github.com/pgvector/pgvector>。
