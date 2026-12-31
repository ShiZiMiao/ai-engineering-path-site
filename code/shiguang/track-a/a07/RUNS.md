# A7 运行记录

> 2026-12-24 调度方最终实跑（第 3 轮双审通过、`stage=done`；Windows `.venv` Python 3.12；Python 标准库离线类型契约检查，不是 `tsc`；无 GPU/API/Docker/云）。`fixtures/a5-contract.json` 是按 A5 接口形状构造的测试夹具，不是数据集。

## 终稿实跑结果（在 `code/shiguang/track-a/a07/`）

| 命令 | 结果 |
|---|---|
| `python main.py check` | 退出码 0；`check 汇总：93/93 通过`；输出声明“离线文本/JSON 级检查，不是 TypeScript 编译器” |
| `python -m pytest -q` | **12 passed** |
| `ruff check .` / `ruff format --check .` / `compileall -q .` | All checks passed! / 8 files already formatted / 退出码 0 |
| 仓库根 `preflight --volume 方向A --chapter 7` | 通过（8209 字） |
| 仓库根 `quarto render book/track-a` | 通过（`_book/07-typescript-basics.html` 生成；已补 `_quarto.yml` 与 `index.qmd` 入口） |

## 字数与未验证

- `scripts/count_cjk.py book/track-a/07-typescript-basics.qmd`：终稿正文 **8209** 字（≤8300）；终稿按《TypeScript 基础》（A8 才是 React）。
- 未验证：真实 TypeScript 工具链 `npx tsc --noEmit` 未在本机实跑（README 标“需联网、非验收前提”）、真实 TS 工程配置/CI/类型生成/兼容矩阵（L3 地图）；macOS/Linux、远端 CI、浏览器目检、干净环境重装。
