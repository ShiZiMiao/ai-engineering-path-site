# review record（公共源 docker-linux）

- 日期：2026-12-24
- 范围：`code/shiguang/common/docker-linux/`（`main.py`、`common.py`、`config_check.py`、`image_check.py`、`proxy_check.py`、`health_check.py`、`release_check.py`、`storage_check.py`、`mini_service.py`、`fixtures/`、`tests/`、`README.md`、`RUNS.md`、`CHECKLIST.md`）与 `book/common/docker-linux/body.qmd`
- 依赖：Python 3.12 标准库；开发依赖 `pytest`、`ruff`（见 `requirements.txt`）
- 数据边界：`fixtures/` 全部是测试夹具，不是数据集；不新增数据事实、ID、schema、seed 或 gold；不写 `summary.json`；不进入 `docs/case-shiguang.md`；占位值使用 `CHANGE_ME` 等
- AI 生成说明：代码、夹具与正文由 AI 代理起草；未验证项如实列在下方

## 第 1 轮修改（2026-12-24，主编意见）

- `common.py`：`report()` 增加 `blocking_skips`；`ok_with_skip`（有通过项且有可选 skip）不再显示为 `ok`；`exit_code_for()` 仅 `status="ok"` 返回 0。
- `release_check.py`：`regression_gate_status` 缺失或 `skip` 记 `fail`，阻断发布。
- `config_check.py`：`.env.example` 的 pass 文案改为“必需密钥键为占位值，其他键未命中密钥样式”。
- `mini_service.py`：`MiniHTTPServer` 不启用端口复用；新增 `--stop-on-stdin-eof`（默认关闭）供跨平台确定性优雅停机。
- `tests/test_docker_linux.py`：更新 `config`/`proxy`/`release` 与 CLI 的 `status`/退出码断言；新增 `regression_gate_status` 缺失与 `skip` 阻断用例。
- `main.py`、`_selfcheck.py`、`run_checks.sh`、`README.md`、`RUNS.md`、`CHECKLIST.md` 同步 `status` 四值与退出码口径。
- `book/common/docker-linux/body.qmd`：同步 §3/§5/§6/§7/§8/§10/§11/§12（`status` 四值、skip 不算通过、`health --url` 不可达 fail、`.env.example` 规则、管理入口不进白名单、`mini_service.py` 命令、§10 目标 L1→L2 分层）。
- 本轮修改后 `pytest`/`ruff`/`compileall`/`main.py` 子命令**待调度方实跑**（本会话无命令执行权限），见 `RUNS.md`。

## 复核项

| 项 | 状态 | 说明 |
|---|---|---|
| 配置/密钥检查 | 静态复核（未实跑） | 必需键、`credential_refs` 引用名格式、明文密钥扫描、`listen_port` 范围、`.env.example` 必需密钥键占位值（其他键可普通值，不得命中密钥样式）；缺 `--env` 时 `env_values` 输出 `skip` 并写原因、`status=ok_with_skip`、退出 1；缺契约段/字段抛 `CheckError`，CLI 退出 2 |
| 镜像构建清单静态校验 | 静态复核（未实跑） | 解析 FROM/WORKDIR/COPY/USER/EXPOSE/HEALTHCHECK 与行续行；固定标签、`COPY` 范围、非 root、`.dockerignore`、标签版本；输出 `risks`；不声称执行 `docker build` |
| 反向代理/HTTPS 静态校验 | 静态复核（未实跑） | 域名、upstream 回环与端口、监听端口仅 80/443（管理入口不进公网白名单）、转发头、HTTPS/重定向/证书路径、续期、暴露端口、代理健康路径；缺续期项输出 `skip` 并写原因、`status=ok_with_skip`、退出 1 |
| 进程与回环健康检查 | 静态复核（未实跑） | 夹具判定进程/端口/端点/状态码/版本/延迟；`--url` 仅允许 `http` + `127.0.0.1`/`localhost`，显式禁用系统代理；`--fixture` 与 `--url` 二选一；缺字段输出 `skip`；`--url` 不可达记 `reachable` fail、退出 1 |
| 回环最小服务 | 静态复核（未实跑） | `mini_service.py` 仅监听 `127.0.0.1`，提供 `/health`、`/version`，返回 `X-Request-Id`，JSON 行日志，Ctrl+C/SIGTERM/SIGBREAK 与 `--stop-on-stdin-eof` 走优雅停机 |
| 发布门禁与回滚 | 静态复核（未实跑） | 必填字段、版本/构建标识拒绝 `latest`、密钥扫描、密钥引用、健康检查、日志字段、回归门禁与复现清单引用、发布前检查项、回归门禁结果（缺失或 `skip` 记 fail 阻断）、回滚字段、可选存储迁移段（缺省 `skip`、`ok_with_skip`） |
| 存储切换检查单 | 静态复核（未实跑） | SQLite → PostgreSQL/pgvector 通用清单：连接 `env:` 引用、schema、迁移 up/down/版本表、扩展、索引、备份、验证、回滚、真实实例声明；不连接真实数据库 |
| 退出码与 `skip` 语义 | 静态复核（未实跑） | 0 仅 `status="ok"`；1 任一 fail 或 `ok_with_skip`/`skip`；2 参数/输入/契约错误；`skip` 必须写原因且不算通过；`blocking_skips` 记必需项被跳过 |
| 夹具标注与 ID | 已核对 | 共 17 个夹具文件含 `_notice: 测试夹具，不是数据集；不用于业务读数/不进入案例圣经`（文本夹具以注释行标注）；无真实密钥、域名、IP、个人信息；占位值 `CHANGE_ME` |
| 工程门 | 待调度方实跑 | 本轮修改后 `python -m pytest -q`、`python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .` 与 `main.py` 六个子命令待调度方实跑并在 `RUNS.md` 回填，不预填通过 |
| 正文静态门 | 已核对（grep） | `body.qmd` 无 YAML、无 H1、无“真实一天”、无方向名、无裸章号（仅“基础册第 11/12/21 章”）、无手写图表号、无 `§` 内部编号、无 `case-shiguang`；首个 H2 为 `## 上线链路：从代码到可访问服务`；图表用 `@fig-dep-*`/`@tbl-dep-*`；去代码块后正文 CJK 约 6,250（待 `count_cjk.py` 复核） |

## 未验证项

- 本轮修改后的 `pytest`/`ruff`/`format`/`compileall` 与 `main.py` 六个子命令：**待调度方实跑**；见 `RUNS.md`。
- 回环真实探测与优雅停机测试（含 `mini_service.py` 子进程与 `--stop-on-stdin-eof`）：测试已写入 `tests/test_docker_linux.py` 与 `c03/deploy_drill.py`，未实跑。
- macOS/Linux 实机、远端 CI、浏览器渲染与 Mermaid 目检：未验证。
- 真实 Docker、nginx/Caddy、systemd、CI 平台、PostgreSQL/pgvector：L3 地图范围，未实现、未验证。
