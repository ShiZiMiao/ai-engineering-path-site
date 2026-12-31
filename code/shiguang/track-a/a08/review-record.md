# A8 Review Record（AI 生成代码审查记录）

> 本记录如实写“我写了什么/我查了什么/未跑项”。起草与修订环境未能执行 `python`/`pytest`/`ruff`/`quarto` 命令（调用被拒绝授权）；所有实跑项在 `RUNS.md` 标“未跑”及原因，不预填通过读数。

## 意图

为 A8《React + TypeScript（主）》提供可离线复跑的教学代码：React 函数组件与 JSX、props/state、hooks 与清理、类型化 API 客户端、加载/错误/取消状态、手写最小路由、Vue 3 对照片段、fixtures 转换函数、Python 标准库离线检查 `check_components.py`、pytest 正反例与文档。不安装 Node/React 工具链、不构建、不实跑 `tsc`；不做 HTTP mock、不写前端测试框架、不写完整 Vue/Next.js 教程。

## 改动

- 新增 `src/types/`：A7 四个类型文件的只读副本（`types.ts`/`api-types.ts`/`form-types.ts` 与 `a07/` 文本一致；`props-types.ts` 只新增可选 `ErrorBannerProps.onRetry?` 并在文件头列差异）；`view-state.ts` 定义 `ViewState<T>` 六状态与穷尽检查。
- 新增 `src/api/`：`endpoints.ts`（A5 路径常量与 `isAllowedPath`）、`guards.ts`（运行时类型守卫与 `parseSseFrame`）、`client.ts`（`apiFetch<T>` 统一 `ApiResult<T>`、错误信封→`ApiError`、429 `Retry-After`→`retry_after`、`AbortError`→`cancelled`、网络错误、401 两种提示、`credentials: "same-origin"`、不存 token）、`fixtures.ts`（**四个纯转换函数**：`loadItemsFromFixture`/`loadConsultationFromFixture`/`loadErrorFromFixture` 接收已解析的 `fixtures/*.json` 对象，`loadJobEventsFromFixture` 接收 `fixtures/job-events.jsonl` 原文；不读文件、不发请求、不做状态机）。
- 新增 `src/hooks/`：`useApi.ts`（`ViewState<T>`、`reload`、cleanup `abort()`、过期响应忽略）、`useItems.ts`、`useConsultation.ts`（**不经过 `useApi`**：写操作提交 + A7 校验函数 + cancel/reset + `useEffect` 卸载清理 `abort()`）、`useJobEvents.ts`（`EventSource`、`[DONE]`/终态 `close()`、`seq` 去重、cleanup `close()`）。
- 新增 `src/routes/`：`routes.ts`（路由表 + `matchRoute` 纯函数，5 条路径 + 404；下标访问有 `undefined` 守卫，满足 `noUncheckedIndexedAccess`）、`Router.tsx`（`pathname`/`popstate`/链接拦截/`navigate`，不做嵌套路由/loader/错误边界）。
- 新增 `src/components/`：`ItemList.tsx`（`key`、面议、可选回调）、`StatusBadge.tsx`（`JobStatus` 穷尽检查 + `label?` 默认）、`ErrorBanner.tsx`（错误信封/details/429/`request_id`/可选 `onRetry`）、`StateView.tsx`（`ViewState` 各态 + 穷尽检查）。
- 新增 `src/pages/`：`ItemsPage.tsx`（派生“面议商品数”）、`ItemDetailPage.tsx`（`ITEM_ID_PATTERN` 提前提示；`SP999` 由 A5 404）、`ConsultPage.tsx`（受控表单 A6 字段 + A7 校验函数；标注教学桩回复）、`JobPage.tsx`（SSE 进度）、`NotFoundPage.tsx`。
- 新增 `src/App.tsx`（**挂载时接线 401 统一处理**：`useEffect` 里调用 `setUnauthorizedHandler`/`setSessionPresent`；`hasSession` 是本地演示状态，页头“切换演示会话”按钮可切换，两种 401 提示都能触发）、`src/main.tsx`（示意入口，不实跑）。
- 新增 `vue-reference/`：`ItemList.vue`、`useItems.ts`、`stores/job.ts`（对照参考，不运行、不构建、不验收）。
- 新增 `fixtures/`：`items.json`（8 件商品，`SP007` null）、`consult.json`（`stub: true`）、`errors.json`（401/422/429/404 错误信封，429 带 `Retry-After` 头）、`job-events.jsonl`（SSE 帧 + `[DONE]`）。
- 新增 `check_components.py`、`main.py`：Python 标准库离线检查（文本级，不是 tsc/ESLint）。
- 新增 `tests/test_a08.py`：正反例 + 只读跨章对照（A7 类型副本、A5 `facts.py`/`app.py`、A6 `index.html`）。
- 新增 `tsconfig.json`（A7 strict 口径 + `jsx: "react-jsx"`）、`package.json`（固定主版本，不写 `"latest"`）、`requirements.txt`、`pyproject.toml`、`.gitignore` 与文档。
- 接线：`book/track-a/_quarto.yml` 的 `chapters` 加 `08-react-typescript.qmd`（本地预览）；`.github/workflows/track-a.yml` 加入 `a08` 的 requirements 安装与 Python 循环（步骤名 A1–A8）。

## 第 1 轮修订（主编审核 + 读者试读）

- 补 §8“工具与官方入口”官方链接清单（body 与 README），修正 “链接见 §8/README 的官方入口” 悬空引用；正文不再出现内部 CI/workflow 接线描述。
- `src/routes/routes.ts`：`matchRoute` 下标访问前加 `pattern === undefined || value === undefined` 守卫，解决 `noUncheckedIndexedAccess` 下的 `string | undefined` 类型错误。
- `src/hooks/useConsultation.ts`：加 `useEffect` 卸载清理 `abort()`；正文更正为“`useConsultation` 不经过 `useApi`”，说明写操作与读取型 hook 的分工。
- `src/api/fixtures.ts`：新增 `loadJobEventsFromFixture(raw: string): SseFrame[]`；正文与 README 按实际四个 loader 描述。
- `src/App.tsx`：挂载时调用 `setUnauthorizedHandler`/`setSessionPresent`，401 两种提示变为可观察行为。
- `check_components.py`：新增检查项（props 导入、`ItemList` 的 `=== null` 分支、`useConsultation` 卸载清理、`loadJobEventsFromFixture`、401 接线、`routes.ts` undefined 守卫与 `encodeURIComponent`、`endpoints.ts` 三个参数化路径）。
- 正文：补 C-A8-2/C-A8-3 的类比（插座、接线台、门牌号、同一首曲子的不同编制）；选做 3 改标 L3，与 L3 定义一致；修正必做 2/3 改写示例；更正 `check_components.py` 能保证的范围表述。

## 第 2 轮修订（主编审核 + 读者试读）

- `fixtures.ts` 改为“转换函数”口径：文件头、正文 §5、README、CHECKLIST 均说明 `loadItemsFromFixture`/`loadConsultationFromFixture`/`loadErrorFromFixture` 接收已解析对象、`loadJobEventsFromFixture` 接收 `job-events.jsonl` 原文，不读文件、不发请求、不做状态机；必做 5 改为“读 `useApi.ts` 说明状态映射 + 用转换函数走离线转换链”。
- `src/App.tsx`：`hasSession` 改为可切换 state，页头加“切换演示会话”按钮，两种 401 提示都能触发；正文 §5 401 条目与必做 5 同步。
- `check_components.py`：`routes.ts` 检查拆为“undefined 守卫”与“routePath 两个参数化分支都编码参数”；新增 `test_route_path_single_branch_encoding_removed_fails`；必做 6 明确“删掉 `routePath` 任一分支或 `endpoints.ts` 任一参数化路径的 `encodeURIComponent` 应失败”。
- `tests/test_a08.py`：新增 `test_missing_required_file_fails`（删除必需文件应报“文件存在”失败），与正文测试矩阵“缺必需文件”对齐。
- 必做 3 改为“读 `ConsultPage` 与 `useConsultation`，说明页面如何用 A7 的 `ConsultForm`、hook 如何调用 `validateConsultForm`”。
- `RUNS.md`、`README.md`、`review-record.md`、`CHECKLIST.md`：删除“待调度方实跑/待实跑回填/以 RUNS.md 为准”占位与空承诺；`RUNS.md` 明确各工程门“未跑 + 原因（执行权限被拒绝）”，字数用 `grep` 手工复核并标注。

## 我跑了什么

- 本轮修订环境尝试执行 `python main.py check`、`pytest`、`ruff`、`quarto` 均被拒绝授权；`RUNS.md` 已逐项标“未跑”及原因，不预填通过读数。
- `npm install` / `npx tsc --noEmit` / Vite / 浏览器渲染：未跑（需联网、非验收前提）。
- 静态检查已做：`diff` 确认 `types.ts`/`api-types.ts`/`form-types.ts` 与 `a07/` 文本一致；`grep` 确认 `src/` 无 `http(s)://`、`innerHTML`/`eval`/`new Function`/`v-html`、`as ItemOut`、`fetch(` 仅在 `client.ts`、无裸 `any`（仅注释里出现单词 any，检查脚本按整行注释剔除）、无 `localStorage`/`sessionStorage`/`token=`；A5 路径与字段逐项对照；`grep` 复核正文 CJK（全文约 9,376、章首 988、代码块 98、正文约 8,290）。

## 我查了什么

- 对照 A5 `app.py`：接口路径（`/api/v1/items`、`/api/v1/items/{item_id}`、`/api/v1/auth/session`、`/api/v1/auth/logout`、`/api/v1/me`、`/api/v1/consultations`、`/api/v1/escalations`、`/api/v1/jobs/{job_id}`、`/api/v1/jobs/{job_id}/events`）；`jobs.py` 的 `job-[0-9a-f]{12}` 与 `event_stream` chunk 字段（`wait_ms` 仅 `retrying`、`error_code` 仅 `failed`、`[DONE]` 字符串）；`errors.py` 的 `exclude_none=True` 与错误信封；`rate_limit.py` 的 429 `Retry-After`；`service.py` 的教学桩回复与 `stub: True`；`facts.py` 的 8 件商品与 `SP007` `price_yuan=None`。
- 对照 A5 `auth.py`：401 的 `unauthenticated`（缺少认证凭证）/`invalid_token`（会话无效或已过期）与 `invalid_credentials`；A6 `app.js` 的 401 提示“请先登录”/“会话已失效，请重新登录”。
- 对照 A7：`api-types.ts` 的 `ApiResult<T>` 四分支、`ApiError`（含 `retry_after?`）、`isItemOut` 守卫、`SseChunk`/`SseFrame`、`describeResult` 收窄写法；`form-types.ts` 的 `ITEM_ID_PATTERN`、三个校验函数（先 `trim()`）；`props-types.ts` 三个接口与 `selectFirstItem`；`tsconfig.json` 的 strict 选项组合。
- 对照 A6 `static/index.html`：表单字段 `username`、`password`、`item_id`、`question`、`reason`；`app.js`：`apiFetch` 四分支、429 `Retry-After`→`retry_after`、`AbortError` 取消、EventSource `[DONE]`/终态 `close()`、`textContent` 安全渲染、`encodeURIComponent`、`makeIdempotencyKey`。
- 未跨目录 import A5/A6/A7；未修改 A5/A6/A7；未新增账号或数据事实；未改案例圣经。

## 发现

- 无幻觉 API：离线检查与测试只用 Python 3.12 标准库（`json`、`re`、`pathlib`、`argparse`、`ast`、`shutil`）；React 源码只用 React 18 函数组件/JSX/标准 hooks（`useState`/`useEffect`/`useRef`/`useCallback`）与标准 DOM/`fetch`/`EventSource`/`AbortController`/`history` API；Vue 3 对照只用 `ref`/`computed`/`watch`/`onUnmounted`/`defineProps`/`defineStore` 的标准写法。
- 已知限制：`check_components.py` 是文本级检查，不是 TS/JSX 解析器，也不执行组件/DOM/浏览器；无法发现类型不兼容、hooks 调用顺序违规、运行时渲染错误；`fetch(` 只允许在 `client.ts` 的检查是文本匹配；`useEffect` 依赖/清理检查依赖固定格式的正则，写法变化可能误判；`fixtures.ts` 的四个转换函数仅供阅读与离线对照，未在构建环境运行。
- `ItemDetailPage.tsx` 在 `ITEM_ID_PATTERN` 不匹配时只做格式提示、不发请求；合法格式（如 `SP999`）由 A5 返回 404 `not_found`。
- 未实跑前，`check_components.py` 的正则/解析与测试结果可能存在未发现缺陷；以实跑回填为准。

## 结论

源码、fixtures 转换函数、离线检查、pytest 与文档按任务书与裁决起草；工程门、字数与本地预览在 `RUNS.md` 明确标“未跑”及原因（环境未授予执行权限），待调度方在有执行权限的环境实跑；真实 React 工具链未安装、未运行。

## 残余风险

- 未实跑前不声称任何命令通过；`tsc`/构建/浏览器渲染未验证，正文不预填任何命令的通过读数。
- `package.json` 的固定主版本（`^18.3.0`/`^5.6.0`）是写作时口径，读者安装时以官方最新版本为准；**未安装验证**。
- `tsconfig.json` 的 `moduleResolution: "Bundler"` 等选项在不同 TypeScript 版本可能需调整；`exactOptionalPropertyTypes` 在真实 `tsc` 下可能对可选 props/对象展开有额外要求，未实跑验证。
- 真实同源代理联调、CORS、令牌、上传、前端测试（A9）与构建部署/SSR 落地（A13）不在本章范围。
