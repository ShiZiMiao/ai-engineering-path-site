# A8 运行记录

> 2026-12-25 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；离线 Python 校验/构造夹具，无 GPU/API/Docker/云；未强制 Node/React 构建）。合成夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a08/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | 32 passed |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 8` | 通过（8290 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/08-react-typescript.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |

修复记录：第 1 轮试读阻塞后改稿；排版/测试与 chunk 断言随改稿更新，终稿 32 passed。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/08-react-typescript.qmd`：终稿正文 **8290** 字（≤8300）。
- 未验证：真实 React/Vue/Next 工具链构建与浏览器运行、CI/CD/CDN/兼容矩阵（L3 地图）；README 中 Node/npm 命令标需联网/非验收前提，未在本机实跑；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
