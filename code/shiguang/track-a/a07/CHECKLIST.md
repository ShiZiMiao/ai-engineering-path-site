# A7 交付检查清单（CHECKLIST）

## 结构与口径

- [x] 正文：`book/track-a/07-typescript-basics.qmd`，H1 `# TypeScript 基础`（不写章号；标题以定稿 §3.3 第 7 条为准）
- [x] 前置：A5–A6；下一章问题指向 A8《React + TypeScript（主）》，不重新编号
- [x] 概念簇 3 个：C-A7-1 基础类型、字面量与 union/optional；C-A7-2 对象形状、泛型、模块与 tsconfig strict；C-A7-3 给 A5 接口、表单和组件 props 打类型并对接契约
- [x] 内容边界严格按全书方案 §3.3 第 7 条：类型、`interface`、union、optional、泛型、模块、`tsconfig strict`；Pydantic 类比；给 API 响应/表单/组件 props 打类型
- [x] 不写 React 组件/状态/hooks/路由/API 客户端/加载与错误态展示、构建与静态部署、前端测试基础；只在“不做什么”与前向引用中点名 A8/A9/A13
- [x] props 只写纯类型形状（不写 React、不导入 React、不装 React）
- [x] 图片放 `book/track-a/assets/images/a07/`，浅/深成对；另有 1 张 Mermaid（`fig-a7-flow`，`{mermaid}` + `flowchart-v2`）
- [x] 未改主 `book/_quarto.yml`、未改 `book/track-a/_quarto-publish.yml`、未写 `published.txt`、未发布

## 代码与测试

- [x] 类型样例：`types.ts`、`api-types.ts`、`form-types.ts`、`props-types.ts`；`tsconfig.json` 启用 `strict`
- [x] A5 契约字段对照：`ItemOut`（`price_yuan: number | null`）、`ErrorResponse`、`JobOut`、`SseChunk`（`wait_ms?`/`error_code?`/`request_id: string | null`）等与 `a05/schemas.py`、`jobs.py` 一致；只读，不改 A5；客户端错误对象 `ApiError` 另含 A6 `apiFetch` 从 `Retry-After` 头附加的 `retry_after?: string`
- [x] A6 表单字段：`username`、`password`、`item_id`、`question`、`reason` 与 `a06/static/index.html` 一致
- [x] 离线检查：`check_types.py`/`main.py check`（Python 标准库文本/JSON 级；不是 `tsc`）；查文件、接口存在、字段与 `fixtures/a5-contract.json` 一致、可选/可空标记、无裸 `any`、不导入 React、`strict` 启用
- [x] pytest：正例 + 反例（缺文件、缺字段、错可空、可选改必填、拼错字段、裸 `any`、React 导入、`strict` 关闭）+ 只读对照 A5 `schemas.py` 与 A6 表单字段
- [x] 不强制安装 Node/TypeScript 工具链；可选 `npm install -D typescript` / `npx tsc --noEmit` 在 README 标“需联网，不是验收前提”
- [x] `requirements.txt` 仅含工程门依赖（pytest、ruff）；运行与离线检查只用标准库
- [ ] `a07` 加入 `.github/workflows/track-a.yml` 的依赖安装与 Python lint/format/compile/test 循环、步骤名 A1–A7（尚未接入，待发布时处理）
- [ ] `book/track-a/_quarto.yml` 加入 07 供本地预览（尚未接入，待发布时处理）

## 待实跑/未验证（不得写成已完成）

- [ ] `python main.py check`、`python -m pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` 实跑结果回填 `RUNS.md`（待调度方实跑）
- [ ] 可选 `npx tsc --noEmit`：未跑（未确认已装 `typescript`）
- [ ] `scripts/count_cjk.py book/track-a/07-typescript-basics.qmd` 字数回填
- [ ] `quarto render book/track-a` 预览验证
- [ ] macOS/Linux、远端 CI、OpenAPI 类型生成工具、运行时校验库、React/Vue/构建/Playwright：未验证
