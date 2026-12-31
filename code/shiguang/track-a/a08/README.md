# A8 React + TypeScript（主）

本目录是 A8 的教学代码：在 A6 的原生页面与 A7 的类型之上，用 **React 函数组件 + TypeScript** 把页面重组成组件树，讲清 **组件与 JSX、props/state、hooks 与清理、类型化 API 客户端、加载/错误/取消状态、手写最小路由**，并用对照方式认识 **Vue 3 Composition API** 与 **CSR/SSR**；配一个 **Python 标准库离线检查脚本** `check_components.py` 与 pytest。

> **教学源码，不是平台真实前端工程，也不在本章实跑构建/渲染。** 离线检查与测试运行时只用 Python 3.12 标准库；**不安装 Node/React 工具链、不联网**、不调用真实模型/外部 API/数据库/云服务、不需要 Docker；CPU-only。
> 只读复用 A5 已有契约（路径、错误信封、SSE chunk、教学桩回复）与 A7 的四个类型文件；只读复用 A5 的 8 件教学商品 `SP001–SP008`（`SP007` 面议 `price_yuan` 为 `null`）；`SP999` 是构造的不存在编号，不是平台商品；不新增 API、不新增数据事实/ID/schema/seed/gold、不改 A5/A6/A7。
> A8 的 `src/types/` 是 A7 四个类型文件的**只读副本**：`types.ts`/`api-types.ts`/`form-types.ts` 与 `a07/` 文本一致（忽略来源注释）；`props-types.ts` 保留 A7 三个接口原字段，只新增可选字段 `ErrorBannerProps.onRetry?`（文件头列差异）。不跨目录 import、不抽公共包。
> 路由是**手写最小路由**（`matchRoute` 纯函数 + 极简 `Router.tsx`，只覆盖 5 条路径与 404）；React Router 只给地图与官方入口（链接见下）。**不做 HTTP mock**：离线走 `fixtures.ts` 的转换函数 + `fixtures/` 下的 JSON 与 `job-events.jsonl`（调用方读入内容后传入，`fixtures.ts` 本身不读文件）；真实联调、同源代理与 429/422 走查沿用 A6 的 `serve`，归 A9。
> `vue-reference/` 是 Vue 3 Composition API 对照片段（3 个文件），文件头标明“对照参考，不运行、不构建、不验收”。
> `python main.py check` 是**文本级离线检查**，**不是 TypeScript/JSX 编译器、不是 ESLint、不执行组件、不渲染 DOM**，不等于 `tsc --noEmit`，也不代表构建已完成；`tsconfig.json`、`package.json` 与可选 `npm install` / `npx tsc --noEmit` 见下；本目录的实跑状态见 `RUNS.md`，未跑的项在 `RUNS.md` 里标“未跑”。
> **安装工程门依赖（pytest/ruff）需联网一次，装好后运行时离线、无 API key。**

## 文件

```text
a08/
├── src/
│   ├── types/
│   │   ├── types.ts         # A7 只读副本（基础类型/联合/泛型/穷尽检查）
│   │   ├── api-types.ts     # A7 只读副本（A5 契约类型、ApiResult<T>、ApiError、isItemOut）
│   │   ├── form-types.ts    # A7 只读副本（表单类型、ITEM_ID_PATTERN、校验函数）
│   │   ├── props-types.ts   # A7 副本 + 可选 onRetry?（文件头列差异）
│   │   └── view-state.ts    # ViewState<T> 六个状态 + 穷尽检查
│   ├── api/
│   │   ├── endpoints.ts     # A5 已有路径常量与 isAllowedPath 白名单
│   │   ├── guards.ts        # 运行时类型守卫（isItemOutArray/isJobOut/isSseChunk/parseSseFrame 等）
│   │   ├── client.ts        # apiFetch<T>(path, guard, options): Promise<ApiResult<T>>
│   │   └── fixtures.ts      # fixture 转换函数（接收已解析对象/原文，不读文件、不联网）
│   ├── hooks/
│   │   ├── useApi.ts        # ViewState<T> 状态机、reload、cleanup abort、过期响应忽略
│   │   ├── useItems.ts      # 商品列表/详情
│   │   ├── useConsultation.ts # 提问提交（A7 校验函数 + 422/取消）
│   │   └── useJobEvents.ts  # EventSource + [DONE]/终态 close() + seq 去重
│   ├── routes/
│   │   ├── routes.ts        # 路由表与 matchRoute 纯函数（5 条路径 + 404）
│   │   └── Router.tsx       # 极简路由器：pathname/popstate/链接拦截/navigate
│   ├── components/
│   │   ├── ItemList.tsx     # key、price_yuan null 面议、可选回调
│   │   ├── StatusBadge.tsx  # JobStatus 穷尽检查 + label? 默认
│   │   ├── ErrorBanner.tsx  # 错误信封、details、429 retry_after、可选 onRetry
│   │   └── StateView.tsx    # ViewState 各态渲染 + 穷尽检查
│   ├── pages/
│   │   ├── ItemsPage.tsx / ItemDetailPage.tsx / ConsultPage.tsx / JobPage.tsx / NotFoundPage.tsx
│   ├── App.tsx              # 根组件（会话提示 + 路由分发）
│   └── main.tsx             # 入口挂载（示意源码，不实跑）
├── vue-reference/           # Vue 3 对照（对照参考，不运行、不构建、不验收；共 3 个文件）
│   ├── ItemList.vue         # <script setup lang="ts">、defineProps、computed
│   ├── useItems.ts          # ref/reactive/computed/watch/onUnmounted
│   └── stores/job.ts        # Pinia defineStore 片段
├── fixtures/
│   ├── items.json           # 构造夹具：8 件商品（SP007 null）
│   ├── consult.json         # 构造夹具：教学桩回复 stub=true
│   ├── errors.json          # 构造夹具：401/422/429/404 错误信封（429 带 Retry-After 头）
│   └── job-events.jsonl     # 构造夹具：SSE 帧 + [DONE]
├── check_components.py      # Python 标准库离线检查（不是 tsc/ESLint）
├── main.py                  # CLI：check（离线检查，不是 tsc）
├── tests/test_a08.py        # pytest：正反例 + 只读对照 A7/A5/A6
├── tsconfig.json            # A7 strict 口径 + jsx: react-jsx（供自愿装 tsc 时使用）
├── package.json             # 可选工具链声明（固定主版本，不安装不影响离线检查）
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt         # 仅工程门依赖（pytest、ruff）；运行时只用标准库
├── pyproject.toml / .gitignore
```

## 安装与运行（Windows PowerShell）

```powershell
cd code/shiguang/track-a/a08
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

`python main.py check` 每条检查打印 `[PASS]`/`[FAIL]`，最后打印 `check 汇总：<通过数>/<总数> 通过` 与一行说明：`A8 check_components：离线文本级检查，不是 TypeScript/JSX 编译器、不是 ESLint、不执行组件、不渲染 DOM；tsc/构建是否运行见 RUNS.md。`

## 可选真实工具链（不安装、需联网、不是验收前提）

本机未安装 Node 包，`npm install` / `npx tsc --noEmit` / Vite 本地预览**均未实跑**。愿意联网尝试的读者可以：

```powershell
npm install
npx tsc --noEmit
```

- `package.json` 固定主版本（`react`/`react-dom` `^18.3.0`、`typescript` `^5.6.0`、`@types/react`/`@types/react-dom` `^18.3.0`），不写 `"latest"`；不提交 `node_modules/`、`package-lock.json`（已 `.gitignore`）。
- `tsconfig.json` 沿用 A7 的 strict 口径（`strict`、`noEmit`、`noUncheckedIndexedAccess`、`exactOptionalPropertyTypes`、`noImplicitReturns`、`noFallthroughCasesInSwitch`）并加 `"jsx": "react-jsx"`。
- 若实跑，把命令、Node/TypeScript 版本、退出码与输出记入 `RUNS.md`；有差异以实际为准。**仍是可选，不作验收前提。**

## 工具与官方入口（写作时主流做法，请查最新官方文档；只作地图，不安装、不绑版本）

- React 文档：<https://react.dev/learn>、<https://react.dev/reference/react>；TypeScript/JSX：<https://www.typescriptlang.org/docs/handbook/jsx.html>、`tsconfig`：<https://www.typescriptlang.org/tsconfig/>
- React Router：<https://reactrouter.com/>；TanStack Query：<https://tanstack.com/query/latest>；Redux Toolkit：<https://redux-toolkit.js.org/>；Zustand：<https://zustand.docs.pmnd.rs/>
- Vue 3：<https://vuejs.org/guide/introduction.html>、<https://vuejs.org/guide/extras/composition-api-faq.html>；Pinia：<https://pinia.vuejs.org/>；Next.js：<https://nextjs.org/docs>
- Vite：<https://vite.dev/guide/>；ESLint react-hooks：<https://react.dev/reference/eslint-plugin-react-hooks>；测试（归 A9）：Vitest <https://vitest.dev/guide/>、Playwright <https://playwright.dev/docs/intro>

## 离线检查查什么

`check_components.py` 逐项检查（文本级，不解析完整语法、不执行 TypeScript）：

1. 文件齐全（`src/`、`vue-reference/`、`fixtures/`、`tsconfig.json`、`package.json`）；
2. 组件/页面结构：首字母大写 `export function`、无 class 组件、列表有 `key=`、无原始 HTML 注入/`eval`、无外部 http(s) 资源、无裸 `any`、不写 `as ItemOut`；三个带 props 的组件从 `src/types/props-types.ts` 导入类型；
3. **类型副本比对**：`types.ts`/`api-types.ts`/`form-types.ts` 与 `a07/` 文本一致（忽略来源注释）；`props-types.ts` 保留 A7 三个接口原字段、只增可选字段；
4. hooks 与清理：`useEffect` 有依赖数组与清理 `return`、`AbortController.abort()`、`useConsultation` 有卸载清理 `useEffect`、`EventSource.close()`、收到 `[DONE]`/终态关闭、`fetch(` 只在 `client.ts`、`credentials: "same-origin"`、429 `Retry-After` 写入 `retry_after`、401 两种提示且 `App.tsx` 已接线 `setUnauthorizedHandler`/`setSessionPresent`、响应经守卫确认；
5. 契约与数据：请求路径 ⊆ A5 白名单、`endpoints.ts` 三个参数化路径都用 `encodeURIComponent`、`routes.ts` 的 `routePath` 两个参数化分支都保留 `encodeURIComponent` 且对下标访问做 `undefined` 守卫、无本地存储/token 拼 URL、路由 5 条路径与 404、ConsultPage 用 A6 字段并经 `useConsultation` 调用 A7 `validateConsultForm` 并标注教学桩、`ErrorBanner` 显示 details/429/request_id、`ItemList` 保留 `price_yuan === null` 分支与“面议”文案、`ItemDetailPage` 用 `ITEM_ID_PATTERN`；
6. fixtures 口径：8 件商品、`SP007` 为 `null`、无 `SP999`、构造夹具标注、429 带 `Retry-After`、422 含 `details`、SSE 含 `[DONE]`/`retrying`/`wait_ms`/`succeeded`、`fixtures.ts` 导出四个转换函数且用 `parseSseFrame`（不读文件、不调用 `fetch`）；
7. Vue 对照：`vue-reference/` ≤3 个文件、关键标记（`<script setup lang="ts">`、`defineProps<`、`computed(`、`ref(`、`watch(`、`onUnmounted(`）、文件头标“对照参考，不运行、不构建、不验收”、无 `v-html`；
8. 静态配置：`tsconfig.json` 有 `jsx: react-jsx`/`strict`/`noEmit`；`package.json` 固定主版本、无 `"latest"`、有 `typecheck`；不提交 `node_modules/` 与 `package-lock.json`；
9. fixtures 转换：`fixtures.ts` 只导出四个转换函数（`loadItemsFromFixture`/`loadConsultationFromFixture`/`loadErrorFromFixture` 接收已解析对象，`loadJobEventsFromFixture` 接收 `job-events.jsonl` 原始文本），不读文件、不做状态机；状态机与 `reload` 由 `useApi` 负责。

> `check_components.py` 是文本级检查，**不是 TypeScript/JSX 编译器、不是 ESLint、不执行组件、不渲染 DOM**，不等于 `tsc --noEmit`，也不代表构建已完成；它查的是“文本里有没有这些结构”，不查类型兼容与运行时行为。

## 与 A5/A6/A7 的关系

- **A5**：路径、错误信封、SSE chunk、任务事件、教学桩回复、8 件商品；只读，不改 A5。
- **A6**：`apiFetch` 四种结果语义、错误信封展示、429 `Retry-After`、401 两种提示、EventSource 与 `[DONE]`/终态 `close()`、表单字段、`textContent` 安全渲染；只回链，不重讲。
- **A7**：契约类型文件（只读副本）+ `ITEM_ID_PATTERN` + `isItemOut` 守卫 + 表单校验函数 + props 形状；只读复用，不重讲类型系统。
- **A9**：同源代理联调、CORS、CSRF、token 存储、文件上传、环境变量、代码评审、Vitest/Playwright、完整可访问性、SSE vs WebSocket。
- **A13**：构建/打包、静态部署、CDN、HTTPS、反向代理、CI/CD、SSR 落地与兼容矩阵。

## 不做什么

不写完整 React API/性能优化/并发特性、hooks 全集、样式方案、状态管理库/请求库教程；不写完整 Vue/Next.js 教程与 SSR 实现；不写 Vitest/Playwright、CORS、CSRF、token 存储、上传、环境变量、代码评审、完整可访问性、SSE vs WebSocket（A9）；不写构建/打包/部署/CDN/HTTPS/反向代理（A13）；**不安装 Node 包、不把 `tsc`/构建成功当验收前提**；不接真实外部 API/模型/数据库/云/Docker；不修改 A5/A6/A7；不新增数据事实；不写低代码平台教程与就业承诺。
