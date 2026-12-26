# A8 数据与边界说明（DATA_CARD）

## 1. 数据来源（只读复用，不新增）

- **A5 契约（只读对照，不修改）**：`code/shiguang/track-a/a05/app.py` 的接口路径（`/api/v1/items`、`/api/v1/items/{item_id}`、`/api/v1/auth/session`、`/api/v1/auth/logout`、`/api/v1/me`、`/api/v1/consultations`、`/api/v1/escalations`、`/api/v1/jobs/{job_id}`、`/api/v1/jobs/{job_id}/events`、只读 `/openapi.json`）；`errors.py` 的错误信封与 429 `Retry-After`；`jobs.py` 的 SSE chunk 与 `[DONE]`；`service.py` 的教学桩回复（`stub: true`）；`facts.py` 的 8 件教学商品 `SP001–SP008`。a08 不新增接口、不改 A5。
- **商品口径**：只读复用 8 件教学商品 `SP001–SP008`（`item_id/title/price/condition/category/price_yuan`）；`SP007` 的 `price` 为“面议”、`price_yuan` 为 `null`。`SP999` 是构造的不存在编号，不是平台商品。`fixtures/items.json` 是 8 件商品的构造夹具副本，不是数据集、不计数、不当 gold、不改案例圣经。
- **A7 类型（只读副本）**：`code/shiguang/track-a/a07/` 的 `types.ts`、`api-types.ts`、`form-types.ts`、`props-types.ts`；a08 的 `src/types/` 是副本，其中前三个与 `a07/` 文本一致（忽略来源注释），`props-types.ts` 仅新增可选字段 `ErrorBannerProps.onRetry?` 并在文件头列差异。
- **A6 表单与页面口径（只读对照，不修改）**：`a06/static/index.html` 的 `username`、`password`、`item_id`、`question`、`reason`；`a06/static/app.js` 的 `apiFetch` 四种结果、429 `Retry-After`、401 两种提示、EventSource 关闭与 `textContent` 安全渲染。
- **构造夹具**：`fixtures/items.json`、`fixtures/consult.json`、`fixtures/errors.json`、`fixtures/job-events.jsonl` 均标注“构造夹具”；`consult.json` 为教学桩回复（不是模型输出）；`errors.json` 的 401/422/429/404 与 `job-events.jsonl` 的 SSE 帧（含 `retrying` + `wait_ms`）都是构造示例，不是真实响应。组件示例中的 `SP999`、`job-000000000001`、`req-fixture-*` 也是构造值。`src/api/fixtures.ts` 是四个**纯转换函数**（接收调用方读入并解析的对象或 `job-events.jsonl` 原文），本身不读文件、不发请求。

## 2. 合成账号与密钥

- a08 不使用账号、不保存口令、不复制 A5 密钥、不包含 `.env`；`LoginForm` 只来自 A7 类型副本的字段形状，不包含任何真实或合成账号。
- 不把 token 放进 URL、`localStorage`、`sessionStorage`（Session Cookie 由浏览器同源携带）；`check_components.py` 检查源码不出现本地存储与 `token=`。
- 无真实个人信息、真实账号、真实密钥。

## 3. 离线检查与工具链边界

| 项 | 口径 |
|---|---|
| `check_components.py` / `main.py check` | Python 标准库**文本级**检查；查文件、组件结构、类型副本一致/只增可选、hooks 清理、路径白名单、fixtures 口径、Vue 对照标记、静态配置；**不是 TypeScript/JSX 编译器、不是 ESLint、不执行组件、不渲染 DOM** |
| `tsconfig.json` / `package.json` | 供读者自愿安装 `tsc` 时使用；`package.json` 固定主版本（不写 `"latest"`），不提交 `node_modules/`、`package-lock.json` |
| `npm install` / `npx tsc --noEmit` | 可选、需联网、会生成 `node_modules/` 与 `package-lock.json`（已 `.gitignore`）；**不是验收前提**；未实跑记“未跑” |
| 构建 / Vite 本地预览 / 浏览器渲染 | 未实跑；需读者自愿安装工具链；记“未跑/未验证” |
| 运行时校验 | React 只负责渲染；输入校验仍由 A5 Pydantic（422、`extra="forbid"`）负责；客户端响应形状用 `src/api/guards.ts` 守卫；不引入 Zod/Valibot 等库 |
| 真实联调 | 同源代理、CORS、429/422 走查沿用 A6 `serve`，归 A9；a08 不做 HTTP mock、不另写 Python 服务 |

## 4. 测试与口径

- pytest 使用 `tmp_path` 复制项目做正反例（改坏类型副本、props 改原字段/新增必填、缺 `key`、原始 HTML 注入、缺清理、EventSource 不 `close()`、裸 `any`、路径越界、token 进本地存储、`as ItemOut`、`SP999` 混进商品夹具、`SP007` 非空、`latest` 版本、jsx 非 `react-jsx`）；`props-types.ts` 新增可选字段应通过。
- 跨章对照只读解析 A7 类型文件、A5 `facts.py`/`app.py`、A6 `index.html`，不修改它们；找不到时跳过并标原因。
- 所有读数是本机合成读数/教学样例读数，不是生产结论，不是模型评测。
- 未验证项（`npm`/`tsc`、构建、浏览器渲染、Vue/Next 工具链、其他系统/CI 远端）记录在 `RUNS.md`，不写成通过。
