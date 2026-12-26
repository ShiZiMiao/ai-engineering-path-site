# A6 运行记录

> 2026-12-24 调度方最终实跑（第 4 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；纯标准库公开版本；离线本地回环，无真实外部 API/云/Docker）。合成数据/测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a06/`）

| 命令 | 结果 |
|---|---|
| `python -m pytest -q` | **29 passed**（含改稿新增用例） |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 9 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 6` | 通过（8285 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/06-frontend-basics.html` 生成） |

修复记录：初稿 `test_proxy_rejects_non_whitelisted_paths` 对 `//example.com/api/v1/items` 期望 400，实际 http.client 规范化后由本地静态白名单返回 404（均不转发上游）；断言改为 `in (400, 404)`，25 passed → 终稿 29 passed。

## 字数与未验证

- `scripts/count_cjk.py book/track-a/06-frontend-basics.qmd`：终稿正文 **8285** 字（≤8300）。
- 未验证：真实前端框架/打包/CDN/CI 部署、多浏览器与移动端兼容矩阵（L3 地图）；macOS/Linux、远端 CI、浏览器深浅图与可访问性目检、干净环境重装。
