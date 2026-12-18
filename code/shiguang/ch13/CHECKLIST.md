# ch13 最小工程规范清单

- [ ] 新 venv 按 README 从零跑通，输出与默认口径一致。
- [ ] `requirements.txt` 用 `==` 锁定，删掉 venv 后能重建。
- [ ] `.env` 不进 Git，仓库有 `.env.example`，没有硬编码密钥。
- [ ] 诊断、进度、异常走 logging；最终报告走 stdout。
- [ ] 核心函数有类型注解；`ruff check`、`ruff format --check`、`compileall` 通过。
- [ ] `tests/` 有单元、集成、CLI 测试，以及 fixture、parametrize 和回归测试。
- [ ] `python -m pytest -q` 全绿。
- [ ] CI workflow 与本地命令一致；未在托管平台验证时有明确标注。
- [ ] README 七段齐全，别人能按命令从零跑起来。
- [ ] 没有 `.env`、密钥、`.venv`、日志进入 Git；PR 模板可用。
