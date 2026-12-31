# ch17 最小工程规范清单

> 当前参考实现状态：静态项已做，运行时项未验证。证据与残余风险见 `review-record.md`；“已做（静态）”不代替读者本机复跑。

| 项 | 状态 | 证据 |
|---|---|---|
| 新 venv 按 README 从零跑通，六种模式输出一致 | 未验证 | 本机未执行；命令见 README §3/§5 |
| `requirements.txt` 用 `==` 锁定 | 已做（静态） | `requirements.txt` 全部 `==`；无运行时第三方依赖 |
| `.env` 不进 Git，有 `.env.example`，无硬编码密钥 | 已做（静态） | `.gitignore`、`.env.example`；代码无密钥 |
| 诊断/进度走 logging；结果与耗时走 stdout | 已做（静态） | `main.py` 配置 logging；库代码不 print |
| 核心函数有类型注解；ruff/format/compileall 通过 | 部分 | 类型注解已做；三条命令未运行 |
| `tests/` 覆盖结果一致、单失败、async 清理、CLI/进程池烟雾 | 已做（静态） | `tests/` 三类测试；pytest 未运行 |
| `python -m pytest -q` 全绿 | 未验证 | 本机未执行 |
| CI workflow 与本地命令一致；平台限制有标注 | 已做（静态）/平台未验证 | `.github/workflows/ci.yml` 用 `windows-latest`；嵌套路径说明见文件头 |
| README 写清安装、六种模式、环境变量、预期输出和未验证边界 | 已做（静态） | `README.md` §1–§8 |
| 没有 `.env`、密钥、`.venv`、日志进入 Git | 已做（静态） | `.gitignore`；`git status` 未见这些文件 |
| 维护者 G8 review record 含意图/改动/跑过什么/查过什么/发现/结论/残余风险 | 已做 | `review-record.md`；不是读者作业模板 |
