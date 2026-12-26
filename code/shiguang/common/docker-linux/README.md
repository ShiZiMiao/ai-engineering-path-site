# 公共 docker-linux 最小实现（公共源）

> **测试夹具声明**：本目录 `fixtures/` 下的 `fixture_*` 与 `contract.json` 全部是**测试夹具，不是数据集；不用于业务读数/不进入案例圣经**。文件头 `_notice`、README 与正文首次出现处均标注；不含真实密钥、域名、IP、个人信息；占位值统一用 `CHANGE_ME` / `REPLACE_ME`。

本目录是方向册公共章《Docker、Linux 与上线部署》的最小共享代码：配置与密钥检查、镜像构建清单静态校验、反向代理与 HTTPS 配置静态校验、本机回环服务健康检查、发布门禁与回滚检查、存储上线切换检查单。Python 3.12；核心只用标准库，开发依赖 `pytest`、`ruff`；CPU-only、离线、无 API key；**不调用 Docker、不连接真实数据库、不访问外网**；输入只读，不改源夹具。

## 1. 目录

```text
code/shiguang/common/docker-linux/
├── README.md
├── requirements.txt
├── pyproject.toml
├── main.py            # CLI: config / image / proxy / health / release / storage
├── common.py          # 错误类型、JSON 读取、报告格式、密钥扫描
├── config_check.py    # 配置必需键、密钥引用、明文密钥扫描、.env.example
├── image_check.py     # Dockerfile 与 .dockerignore 静态清单校验
├── proxy_check.py     # 反向代理与 HTTPS 配置静态校验
├── health_check.py    # 进程/健康夹具判定与 127.0.0.1 回环探测
├── release_check.py   # 发布门禁与回滚清单检查
├── storage_check.py   # SQLite → PostgreSQL/pgvector 通用切换检查单
├── mini_service.py    # 本机回环最小服务（/health、/version、结构化 JSON 日志）
├── fixtures/          # 测试夹具（不是数据集）
├── tests/             # pytest 软件测试
├── run_checks.sh      # 可选：本地一键跑工程门与六个子命令（bash）
├── _selfcheck.py      # 可选：本地依次跑六个子命令并打印退出码
├── RUNS.md
├── CHECKLIST.md
└── review-record.md
```

## 2. 安装与运行（Windows PowerShell 与 bash）

在仓库根执行。PowerShell：

```powershell
cd code/shiguang/common/docker-linux
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

bash / macOS / Linux：

```bash
cd code/shiguang/common/docker-linux
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`（PowerShell）或 `.venv/bin/python`（bash）。`requirements.txt` 只锁 `pytest`、`ruff`；跑 `main.py` 本身不需要第三方包。正文与任务书里的命令均在 `code/shiguang/common/docker-linux/`（或由调用方指明的目录）下执行，路径按 cwd 写清。

## 3. 命令链与预期输出

默认参数都指向 `fixtures/` 夹具，可直接跑通：

```powershell
python main.py config
python main.py config --env fixtures/fixture_env_values.env
python main.py image
python main.py proxy
python main.py health
python main.py release
python main.py storage
python -m pytest -q
python -m ruff check .
python -m ruff format --check .
python -m compileall -q .
```

| 命令 | 做什么 | 关键输出（JSON） | 正常夹具结果 |
|---|---|---|---|
| `config [--config] [--env-example] [--env] [--contract] [--out]` | 配置必需键、密钥引用名、明文密钥扫描、端口范围、`.env.example` 中密钥键占位值检查；`--env` 缺省时 `env_values` 为 `skip` | `command`、`status`、`checks`、`failed`、`skipped`、`blocking_skips`、`note` | 带 `--env` 时 `status=ok`；不带时 `status=ok_with_skip`、`skipped=["env_values"]`、退出码 1 |
| `image [--dockerfile] [--dockerignore] [--tag] [--contract]` | Dockerfile 与 `.dockerignore` 静态清单校验；不执行 `docker build` | 同上 + `risks`、`dockerfile_summary` | `status=ok`，`risks=[]` |
| `proxy [--proxy] [--contract]` | 域名、upstream、转发头、HTTPS、证书路径、续期项、暴露端口静态校验 | 同上 | `status=ok`；缺续期项 `ok_with_skip`、退出 1 |
| `health [--fixture] [--url] [--contract]` | 健康状态夹具判定，或只连 `127.0.0.1`/`localhost` 做一次真实 GET；`--fixture` 与 `--url` 二选一，缺省 `--fixture` | 同上；`--url` 时附 `probe` | 夹具 `status=ok`；`--url` 不可达 `reachable` fail、退出 1 |
| `release [--release] [--contract]` | 发布清单字段、版本/构建标识、密钥扫描、日志字段、回归门禁与复现清单引用、回滚清单、可选存储迁移段 | 同上 | `status=ok`；门禁结果缺失/`skip` 记 `fail` |
| `storage [--plan] [--contract]` | 存储切换检查单：连接引用、schema、迁移、扩展、索引、备份、验证、回滚、真实实例声明 | 同上 | `status=ok` |

退出码：`0` 仅当 `status="ok"`（全部检查通过）；`1` 任一检查 `fail`，或 `status` 为 `ok_with_skip`/`skip`（**跳过不算通过**）；`2` 参数、输入文件或契约错误（文件不存在、JSON 非法、契约缺段/缺字段/正则无效、`--url` 非回环地址等）。`skip` 必须带 `reason` 且不算通过；`ok_with_skip` 与 `skip` 的 `exit_code_for` 也返回 1。`status` 取值：`ok`（全通过）、`ok_with_skip`（有通过项但有可选跳过项，不算全通过）、`skip`（全跳过）、`fail`（有失败或必需项被跳过）；发布门禁的回归门禁结果缺失或为 `skip` 属于必需项未确认，记 `fail` 阻断。每个结果都带 `note: 测试夹具，不是数据集；不用于业务读数/不进入案例圣经`。实际读数以你本机运行为准，README 与正文不预填读数。

示例（`python main.py config --env fixtures/fixture_env_values.env`，非预填读数）：

```text
{
  "command": "config",
  "status": "ok",
  "checks": [{"id": "required_keys", "status": "pass", ...}, ...],
  "failed": [],
  "skipped": [],
  "blocking_skips": [],
  "note": "测试夹具，不是数据集；不用于业务读数/不进入案例圣经"
}
```

不带 `--env` 时 `skipped` 为 `["env_values"]`、`status` 为 `ok_with_skip`、退出码 1（跳过不算通过）。

## 4. 契约 `contract.json`

契约只做字段与规则配置，不提供默认 seed/阈值；各段缺失时直接报错退出 2：

| 段 | 作用 |
|---|---|
| `config` | `required_keys`、`required_credential_refs`、`required_secret_keys`、`ref_name_pattern` |
| `secrets` | `key_patterns`（密钥类字段名）、`value_patterns`（明文密钥样式）、`placeholders` |
| `health` | `allowed_hosts`（只许回环）、`expected_http_status`、`expected_response_status`、`required_health_path`、`timeout_seconds`、`max_latency_ms` |
| `image` | `forbidden_base_tags`、`required_dockerignore_patterns`、`forbidden_copy_sources`、`min_recommended_tags`（登记用，本最小实现不比较版本） |
| `proxy` | `expected_health_path`、`required_forward_headers`、`allowed_public_ports`、`allowed_upstream_hosts`、`placeholder_values` |
| `release` | `required_fields`、`required_log_fields`、`required_release_checks`、`required_rollback_steps`、`required_storage_steps`、`forbidden_secret_patterns`、`placeholder_values` |
| `storage` | `required_fields`、`required_extensions`、`required_sections`、`required_index_groups`、`required_verify_checks`、`forbidden_value_patterns`、`allowed_target_engines`、`placeholder_values` |

夹具里的 `_notice` 字段声明“测试夹具；不用于业务读数/不进入案例圣经”。单条检查缺失时输出 `skip` 并写原因（如 `renewal`、`storage_migration`、`real_instance_flag`）；发布门禁的 `regression_gate_status` 缺失或为 `skip` 按 `fail` 阻断（未确认不等于通过）。改夹具或临时契约注入缺陷即可观察门禁从通过变失败，例如：`fixture_config_bad_secret.json`（明文密钥）、`fixture_proxy_bad.json`（缺域名/upstream/证书/续期/暴露端口）、`fixture_Dockerfile_bad`（latest、root、COPY .、无 HEALTHCHECK、`.dockerignore` 不全）、`fixture_release_bad.json`（latest、密钥写值、缺回滚字段、门禁 fail）、`fixture_storage_plan_bad.json`（明文 DSN、缺迁移/扩展/备份/回滚）、`fixture_health_bad.json`（进程未运行、版本不符、延迟超限）。

## 5. 本机回环最小服务

```powershell
python mini_service.py --port 8080 --version 0.2.0 --env local --log logs/app.log
```

另开终端：`python main.py health --url http://127.0.0.1:8080/health`。服务只监听 `127.0.0.1`，提供 `/health`（`{"status":"ok","version":...}`）与 `/version`（`{"version":...,"env":...}`），响应带 `X-Request-Id`，日志为 JSON 行（`ts`、`level`、`request_id`、`route`、`status`、`latency_ms`）。`--port 0` 由系统分配端口；Ctrl+C 或 SIGTERM 走优雅停机。该服务是 `health --url` 的真实回环探测对象；`--url` 探测不可达时 `reachable` 记 `fail` 并退出 1（不是 `skip`）。若运行环境禁止监听端口，改用 `--fixture` 夹具路径，或在 `c03` 用 `deploy_drill.py fallback` 输出 `skip` 并写原因（`skip` 不算通过）。

## 6. 数据边界与未验证项

- 不读 `docs/case-shiguang.md` 业务表；不新增数据事实、ID、schema、seed 或 gold；不写 `summary.json`；不进入站点发布清单。
- 不调用 Docker、nginx/Caddy、systemd、CI 平台、PostgreSQL/pgvector；无网络请求（`health --url` 仅 `127.0.0.1`/`localhost`，并显式禁用系统代理）。
- `image`、`proxy`、`release`、`storage` 是静态配置/清单校验，结果不是真实引擎执行结果；L3 真实环境只给地图并标“未验证”，见正文 L3 节与 `RUNS.md`。
- 未验证项：macOS/Linux 实机、远端 CI、真实 Docker/代理/数据库。本机实跑记录见 `RUNS.md`。

写作时主流做法是用容器镜像与固定标签发布、反向代理做 TLS 终止与自动续期、结构化日志带请求 ID、CI/CD 发布门禁并按版本/配置/迁移回滚、PostgreSQL/pgvector 作生产存储；工具层 2–3 年一变，请查最新官方文档。
