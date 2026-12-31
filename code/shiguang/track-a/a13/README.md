# A13 Docker、Linux 与上线部署：上线前检查单编排、A12 回归门禁接入、A2 迁移映射与本机回环演练

> **数据声明**：本目录 `fixtures/` 与公共模块 `code/shiguang/common/docker-linux/fixtures/`、`code/shiguang/common/evaluation/fixtures/` 的配置、代理、发布、存储检查单、迁移映射、健康状态、复现清单、指标报告都是**构造示例/测试夹具，不是数据集；不用于业务读数、不进入案例圣经**；占位域名用 `.invalid`，密钥样式字符串为 `sk-fixture...` 构造值。不调用 Docker、不访问外网、不连接真实数据库、不调真实模型/API、无 GPU、无 API key。

本目录是方向 A 第 13 章（A13）《Docker、Linux 与上线部署》的册内薄封装与练习。配置/密钥、镜像构建清单、反向代理/HTTPS、健康检查、发布门禁、存储切换检查的唯一实现在公共模块 `code/shiguang/common/docker-linux/`；模型能力回归评测门禁的唯一实现在公共模块 `code/shiguang/common/evaluation/`。本目录只做四件 A 侧的事：

1. **上线前检查单编排 + 接入 A12 回归门禁**（`deploy_pipeline.py`）：依次只读调用公共模块六个检查，汇总 `status` 与退出码；`--gate` 调用公共 `evaluation` 的 `gate` 对基线/候选夹具跑模型能力回归门禁，把结果写入发布清单副本（默认 `out/release_gated.json`）的 `regression_gate_status` 再交给公共 `release` 检查（先红后绿）；默认 `storage` 指向本目录 `fixtures/a2_migration_map.json`；不重造检查逻辑；
2. **A2 专项迁移映射校验**（`migration_map.py`）：只读 A2 的 `code/shiguang/track-a/a02/store.py` 与 `config.json`，核对 `fixtures/a2_migration_map.json` 与 A2 实际 schema 一致（`chunks`/`index_meta`/`chunks_fts`、`embed_dim=256`、`array('d')` BLOB），再检查目标表 `a2_chunks`/`a2_index_meta`/`a2_chunk_tokens`、`embedding vector(256)`、索引、扩展、迁移 up/down、备份、验证与回滚；离线、不连真实数据库、不装 PostgreSQL、不引入驱动、不声称切换完成；
3. **本机进程与回环服务实验**（`loopback_drill.py`）：用子进程启动公共模块 `mini_service.py`：`loopback` 记录真实子进程 `pid`、端口、健康响应 `version`、优雅停机退出码与日志事件（`shutdown_requested`/`stopped`），并做一次 `killed` 对照；`port-busy` 用旧版本（`0.1.0`）子进程占端口、新版本（`0.2.0`）在同端口绑定失败退出，演示端口被占与版本没切换；环境禁止监听时走 `fallback` 夹具路径并标 `skip`；
4. **练习起点**（`practice.py` + `tests/test_practice.py`）：4 个 TODO，未实现时 pytest 自动 skip。

> **同源示例消歧**：共享正文《共享最小代码与测试》会同时提到 `code/shiguang/track-c/c03/` 薄封装，那是公共源中的同源示例；本章练习与代码以 `code/shiguang/track-a/a13/` 为准，命令按本文件执行。

## 0. 数据与只读边界

- 不新增数据事实、ID、字段、schema、seed、切分或读数；A 册上游是 A2 的 SQLite 库（`code/shiguang/track-a/a02/store.py` 建 `chunks`/`index_meta`/`chunks_fts`，`config.json` 的 `embed_dim=256`）、A5 的 FastAPI 服务（健康端点 `/healthz`）、A9 联调与 A12 评测报告；A13 只做离线迁移映射与 L3 可选实做，**不重跑 A2 评测、不改 A2 数据与读数**，不写「已完成切换 / 已迁移 / 已上线」。
- A 册有 A2 的 SQLite 降级存储；L2 用公共 `storage` 通用五步检查单 + 本目录 A2 专项迁移映射清单（离线），真实 PostgreSQL/pgvector 迁移演练只在 L3 可选挑战（未验证）。
- L1/L2 不要求 Docker daemon、真实服务器、云账号、域名、证书、CI 或真实数据库；只连 `127.0.0.1` 回环；不访问外网；不调真实模型/API。
- §1 只按名称回链 A5、A9、A12 交付物，不引用具体评测读数；A5/A6–A9 的构建、打包、静态部署、CDN 与浏览器兼容矩阵只在边界点名，真实环境指向共享正文 L3 地图。

## 1. 安装（Windows PowerShell）

从仓库根开始：

```powershell
cd code/shiguang/track-a/a13
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

不激活也可以，把下面的 `python` 换成 `.\.venv\Scripts\python.exe`。bash / macOS / Linux 把激活命令换成 `source .venv/bin/activate`（本机未验证）。开发依赖只有 `pytest`、`ruff`；脚本只用标准库。首次装 `pytest`/`ruff` 要联网一次；装完后 L1/L2 命令全部离线运行。

## 2. 命令链与预期输出

在 `code/shiguang/track-a/a13` 目录执行（默认参数指向公共模块 `../../common/docker-linux/fixtures/` 的测试夹具，`release` 默认用本目录 `fixtures/release_a13.json`，`storage` 默认用本目录 `fixtures/a2_migration_map.json`）：

```powershell
python deploy_pipeline.py
python deploy_pipeline.py --gate
python deploy_pipeline.py --gate --candidate ../../common/evaluation/fixtures/fixture_candidate_degraded.json
python deploy_pipeline.py --checks proxy --proxy ../../common/docker-linux/fixtures/fixture_proxy_bad.json
python deploy_pipeline.py --checks release --release fixtures/release_a13_no_gate.json
python deploy_pipeline.py --checks release --release fixtures/release_a13_gate_skip.json
python deploy_pipeline.py --checks release --release fixtures/release_a13_bad.json
python deploy_pipeline.py --checks config --config fixtures/does_not_exist.json
python migration_map.py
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
cd code/shiguang/common/docker-linux
python main.py config
python main.py config --env fixtures/fixture_env_values.env
python main.py config --config fixtures/fixture_config_bad_secret.json
python main.py image
python main.py image --dockerfile fixtures/fixture_Dockerfile_bad --dockerignore fixtures/fixture_dockerignore_bad
python main.py proxy
python main.py proxy --proxy fixtures/fixture_proxy_bad.json
python main.py storage --plan ..\..\track-a\a13\fixtures\a2_migration_map.json
```

> 公共夹具的相对路径是 `../../common/docker-linux/fixtures/...`（从 `a13` 出发：`track-a/a13` → `shiguang` → `common`）；evaluation 夹具是 `../../common/evaluation/fixtures/...`。`deploy_pipeline.py` 会先把命令行传入的相对路径按**调用者 cwd** 解析为绝对路径再交给公共脚本，所以 `fixtures/release_a13.json` 这类 a13 内相对路径也能正确找到；不要写成 `../common/...`。

预期（复跑以实际输出为准，本机复跑读数不预填）：

- `python deploy_pipeline.py`：退出码 0，`status="ok"`，`summary` 为 6 项、`ok=6`、`fail=0`、`skip=0`、`error=0`。默认给 `config` 传入 `--env` 公共夹具，所以 `config` 子命令 `status=ok`；`storage` 用 `fixtures/a2_migration_map.json`，`status=ok`。
- `python deploy_pipeline.py --gate`：`gate.status="pass"`（`gate.returncode=0`），写出 `out/release_gated.json`，其中 `regression_gate_status="pass"`；该副本交给 `release` 检查通过，整体退出码 0。
- `--gate --candidate .../fixture_candidate_degraded.json`：`gate.status="fail"`（`returncode=1`，`f1` 退化超容差），写出副本 `regression_gate_status="fail"`，`release` 检查 `failed` 含 `regression_gate_status`，整体退出码 1（先红）；去掉 `--candidate` 恢复后回绿。
- `--checks proxy --proxy .../fixture_proxy_bad.json`：退出码 1，`status="fail"`，该检查 `failed` 含 `domain`、`upstream`、`listen`、`https_redirect`、`renewal_auto`、`exposed_ports`。
- `--checks release --release fixtures/release_a13_no_gate.json`：退出码 1，`status="fail"`，`failed` 含 `regression_gate_status`（缺字段即阻断）。
- `--checks release --release fixtures/release_a13_gate_skip.json`：退出码 1，`status="fail"`，`failed` 含 `regression_gate_status`（`skip` 也算未确认）。
- `--checks release --release fixtures/release_a13_bad.json`：退出码 1，`status="fail"`，`failed` 含 `version_build`、`secret_leak`、`gate_and_repro_refs`、`log_fields`、`release_checks`、`regression_gate_status`、`rollback` 等。
- `--checks config --config fixtures/does_not_exist.json`：退出码 2，`status="error"`，该检查 `returncode=2`。
- `python migration_map.py`：退出码 0，`status="pass"`，`problems=[]`，`a02_schema` 含 `chunks` 8 列、`index_meta` 2 列、`chunks_fts` 2 列、`embed_dim=256`、`vector_pack="array('d')"`、`fts5=true`；映射清单与 A2 源码不一致时退出码 1，`problems` 列出不一致项；文件缺失/非法 JSON 退出码 2。
- `python loopback_drill.py loopback`：退出码 0，`status="pass"`，输出子进程 `pid`、`port`、健康响应 `version="0.2.0"`、`health.status="ok"`、优雅停机 `exit_code=0`、`stopped_reachable=false`、`log_events` 含 `shutdown_requested` 与 `stopped`、`log_fields` 含 `request_id` 等；`killed` 对照含 `returncode` 非 0 与 `reachable_after=false`。环境禁止监听 `127.0.0.1` 时改为退出码 0、`status="skip"`、`reason` 写明「环境禁止监听…skip 不算通过」（`skip` 表示兜底、不算通过）；日志路径不可写时退出码 1、`status="fail"`、`error` 写明「无法写入日志文件 …」。
- `python loopback_drill.py port-busy`：退出码 0，`status="pass"`，输出 `old_pid`、`old_version="0.1.0"`、第二进程 `second_returncode` 非 0（绑定失败）、`version_after="0.1.0"`、`port_busy_detected=true`、`evidence` 两条与 `hints` 两条。环境禁止绑定时 `status="skip"`。
- `python loopback_drill.py fallback`：退出码 0，`status="skip"`，`reason` 写明「未启动本机回环服务，仅做夹具/模拟兜底；skip 不算通过」，`fixture_status="ok"`。
- 退出码约定（两套工具口径不同）：
  - `deploy_pipeline.py`（编排层）与公共 `main.py`：`status` 为 `ok`（全通过，退出 0）、`ok_with_skip`、`skip`、`fail`（后三者退出 1，跳过不算通过）；参数/输入/公共模块缺失时为 `error`，退出 2。
  - `loopback_drill.py`（回环演练）：`status` 为 `pass`（退出 0）、`fail`（退出 1）、`skip`（退出 0，但表示环境不允许监听或只读夹具兜底，**不算通过**，是否通过以 `status == "pass"` 为准）；参数/输入错误退出 2。
- `pytest`：编排、失败/错误路径、门禁先红后绿、A2 迁移映射校验、回环/端口占用/兜底、练习 4 个 TODO；`practice` 未实现时 4 个断言用例自动 skipped（未实现不是环境问题）。
- 读者复跑在本机看到的结果应回填到自己的运行记录副本；仓库里的 `RUNS.md` 与 `review-record.md` 是作者写作时的记录，不是让读者修改的审查文件。
- `out/`、`logs/` 是运行产物，已在 `.gitignore` 中忽略，不提交仓库、不发布。

## 3. 与公共模块的分工

| 能力 | 唯一实现 | 本目录 |
|---|---|---|
| 配置与密钥检查 | `common/docker-linux/config_check.py` | 不重复实现，只编排调用 |
| 镜像构建清单静态校验 | `common/docker-linux/image_check.py` | 不重复实现 |
| 反向代理/HTTPS 静态校验 | `common/docker-linux/proxy_check.py` | 不重复实现 |
| 进程/回环健康检查 | `common/docker-linux/health_check.py`、`mini_service.py` | 子进程起停演练与夹具兜底 |
| 发布门禁与回滚检查 | `common/docker-linux/release_check.py` | 不重复实现；传入 a13 发布清单副本 |
| 存储切换检查单 | `common/docker-linux/storage_check.py` | 不重复实现；默认传入 `fixtures/a2_migration_map.json` |
| 模型能力回归评测门禁 | `common/evaluation/gate.py`（`main.py gate`） | `--gate` 调用并把结果接入发布清单副本 |
| A2 专项迁移映射校验 | 本目录 `migration_map.py` | A 侧薄封装（只读 A2 源码，离线） |
| 上线前检查单编排 | 本目录 `deploy_pipeline.py` | A 侧示例 |
| 本机进程/回环实验 | 本目录 `loopback_drill.py` | A 侧示例 |

公共模块 CLI 与契约见 `code/shiguang/common/docker-linux/README.md`；回归门禁 CLI 见 `code/shiguang/common/evaluation/README.md`。`health --url` 只允许 `http://127.0.0.1` 或 `http://localhost`，服务未启动/不可达时记 `reachable` fail、退出 1（不是 `skip`）。公共模块的 `config` 默认不提供环境值文件，此时 `env_values` 为 `skip`、`status=ok_with_skip`、退出 1；在公共包目录（`code/shiguang/common/docker-linux`）显式加 `--env fixtures/fixture_env_values.env`（构造占位值，不是真实密钥）后 `status=ok`、退出 0。A2 的 `chunks`/`index_meta`/`chunks_fts`、`embed_dim=256`、`array('d')` BLOB 只从 `a02/store.py` 与 `config.json` 读出核对，不复制 A2 代码、不运行 A2 评测、不写 `a02/data/`。

## 4. 练习

`practice.py` 有 4 个 TODO，输入输出约定写在 docstring 里：

1. `triage_layer(symptom)`：按症状返回先查的层（`process`/`port`/`proxy_upstream`/`tls`/`version`/`storage`）；未知症状抛 `ValueError`。
2. `missing_migration_fields(mapping)`：返回 A2 迁移映射清单缺失的 11 个必填顶层字段（固定顺序 `MIGRATION_FIELDS`）；值为 `None`/空串/空容器视为缺失，`verified_on_real_instance=False` 是合法值不算缺失。
3. `can_promote(release)`：发布清单的简化门禁判定，返回 `(可发布, 阻断原因列表)`；`build_id` 为 `latest`、`regression_gate_status` 非 `pass`（含缺失/`skip`/`fail`）、回滚清单缺项或与当前版本相同都阻断。
4. `redact_log_record(record)`：返回脱敏后的日志记录，不修改输入；键名含 `password`/`secret`/`token`/`api_key` 或值含 `sk-` 样式的替换为 `<redacted>`。

`tests/test_practice.py` 的四个用例在未实现时自动 skip，实现后自动按断言校验，不需要手动“去掉 skip”。

## 5. 夹具说明

- `fixtures/a2_migration_map.json`：**构造示例/测试夹具**；A2 专项迁移映射清单，结构对齐公共 `storage` 契约（`source_engine`/`target_engine`/`connection`/`schema`/`migration`/`extensions`/`indexes`/`backup`/`verify`/`rollback`/`verified_on_real_instance`）。
- `fixtures/release_a13.json`：A13 发布清单副本；`repro_manifest` 指向 `track-a/a13/fixtures/constructed_repro_manifest.json`，`health_check.path=/healthz`（A5 端点），存储迁移段写 A2 映射。
- `fixtures/release_a13_no_gate.json` / `release_a13_gate_skip.json` / `release_a13_bad.json`：缺门禁结果、门禁 `skip`、多阻断项三种失败样本。
- `fixtures/constructed_repro_manifest.json`：构造复现清单（8 个顶层字段，含 `skip_checks` 与 `not_applicable`）。
- 公共 `code/shiguang/common/docker-linux/fixtures/` 与 `code/shiguang/common/evaluation/fixtures/` 同样是测试夹具；本目录不改公共夹具源。

## 6. 与 A13 正文及后续的关系

- **A12《评测体系》**：回归门禁与复现清单的接入对象；A13 用 `--gate` 把 A12 的 `gate` 结果写入发布清单副本。
- **A14《部署与推理优化》**：上线后的推理引擎、量化、批处理与 GPU 成本；A13 不展开。
- **A15《监控与 MLOps》**：日志/指标/追踪、告警与回滚看板；A13 只做日志字段与回滚清单。
- **A16《合规与风险》**：隐私、版权与法规；A13 只做密钥与日志脱敏边界。
- **A5/A6–A9**：只点名构建、打包、静态部署、CDN 与浏览器兼容矩阵的边界，真实环境指向共享正文 L3 地图。

## 7. 边界与未验证项

- 本目录是 A13 的薄封装与练习，不是新数据集；不新增数据登记，不改公共模块定义、公共夹具源、A2 数据/读数与其他章。
- 不重讲基础册第 11/12/13/15/36/62 章同层；不展开 A14–A16；第 21/53/54 章作回链，第 51 章只指向 A14。
- 真实 Docker/VPS/HTTPS/CI/PostgreSQL/pgvector 只给地图与 L3 可选项，标未验证；`migration_map.py` 只核对离线映射与 A2 源码一致，不连接真实数据库、不安装 PostgreSQL、不执行迁移、不声称切换完成。
- macOS/Linux 实机、远端 CI、浏览器渲染与 Mermaid 目检、干净环境重装：未验证。
