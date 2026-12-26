# A9 运行记录

> 2026-12-25 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线检查 + 本地 mock，无 GPU/API/Docker/云；未强制 Node/浏览器）。合成夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a09/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | **43 passed** |
| `python main.py check` | 退出码 0；**9/9 通过**（含 CORS 响应头与 `handle_upload` 行为检查；声明不是 tsc/Vitest/Playwright/axe） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 15 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 9` | 通过（8214 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/09-fullstack-integration.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |

修复记录：

- `env.ts` 注释里的 “token/密码” 被 URL token 检查误报，改为顿号表述。
- `check_integration._load_module` 未把动态模块注册进 `sys.modules`，`upload.py` dataclass 报 `AttributeError`；已注册并补 `import sys`，`pytest` 35→43 passed、check 9/9。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/09-fullstack-integration.qmd`：终稿正文 **8214** 字（≤8300）。
- 未验证：真实 `tsc`、Vitest、Playwright 与浏览器 E2E、axe 扫描、真实 CI/CD/部署本机均**未运行**（README 与正文均标需联网、非机验前提）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
