# docker-linux 公共源自检清单

> 夹具为测试夹具，不是数据集；不用于业务读数/不进入案例圣经。运行记录见 `RUNS.md`；本轮修改后工程门与命令待调度方实跑。

- [ ] `python main.py config` 退出码 1，`status=ok_with_skip`，`env_values` 为 skip（未给 `--env`；跳过不算通过）
- [ ] `python main.py config --env fixtures/fixture_env_values.env` 退出码 0，`status=ok`，`env_values` 为 pass
- [ ] `python main.py config --config fixtures/fixture_config_bad_secret.json` 退出码 1，`failed` 含 `secret_scan_config`
- [ ] `python main.py image` 退出码 0，`risks=[]`；`--dockerfile fixtures/fixture_Dockerfile_bad --dockerignore fixtures/fixture_dockerignore_bad` 退出码 1，`risks` 至少 3 项
- [ ] `python main.py proxy` 退出码 0；`--proxy fixtures/fixture_proxy_bad.json` 退出码 1，逐项列出缺失；缺续期项 `ok_with_skip`、退出 1
- [ ] `python main.py health` 退出码 0；`--fixture fixtures/fixture_health_bad.json` 退出码 1，含 `process_running`、`version_match`、`latency`；`--url` 不可达 `reachable` fail、退出 1
- [ ] `python mini_service.py` 启动后 `python main.py health --url http://127.0.0.1:<port>/health` 退出码 0，停止后探测 `reachable` fail、退出 1
- [ ] `python main.py release` 退出码 0；`--release fixtures/fixture_release_bad.json` 退出码 1，含 `rollback`、`regression_gate_status` 等；清单删去 `regression_gate_status` 或改 `skip` 时 `regression_gate_status` 记 fail、退出 1
- [ ] `python main.py storage` 退出码 0；`--plan fixtures/fixture_storage_plan_bad.json` 退出码 1，含 `connection_refs`、`migration`、`backup`、`rollback`
- [ ] 缺文件/非法契约/非回环 `--url` 退出码 2
- [ ] `python -m pytest -q`、`python -m ruff check .`、`python -m ruff format --check .`、`python -m compileall -q .` 通过（待调度方实跑）
- [ ] 夹具文件头 `_notice`、README、正文首次出现处均标“测试夹具，不是数据集；不用于业务读数/不进入案例圣经”
- [ ] 无密钥、无网络请求（`health --url` 仅回环）、无大文件、无跨模块 import
- [ ] 文件头与文档标明 `image`/`proxy`/`release`/`storage` 为静态校验，不是真实 Docker/代理/数据库执行结果
