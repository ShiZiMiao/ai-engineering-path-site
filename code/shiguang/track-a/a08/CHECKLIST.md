# A8 交付检查清单（CHECKLIST）

## 结构与口径

- [x] 正文：`book/track-a/08-react-typescript.qmd`，H1 `# React + TypeScript（主）`（不写章号）
- [x] 前置：A5–A7；下一章问题指向 A9《全栈联调》
- [x] 概念簇 3 个：C-A8-1 组件与 props/state；C-A8-2 hooks、路由与类型化数据流；C-A8-3 Vue 3 对照与渲染模式；每簇均有类比（积木/说明书/小账本/回执；插座/接线台/门牌号；同一首曲子的不同编制）
- [x] 内容边界按全书方案 §3.3 第 8 条：组件、props/state、hooks、路由、API 客户端、加载/错误状态；Vue 3 + Composition API 对照（不写完整教程）；Next.js/SSR 概念半节（不写整本教程）
- [x] 不写完整 React API/性能优化、hooks 全集、样式/状态库/请求库教程、Vitest/Playwright、CORS/CSRF/token 存储/上传/完整可访问性/SSE vs WebSocket（A9）、构建部署/CDN/HTTPS/反向代理（A13）
- [x] 离线是唯一验收路径；不安装 Node 包；`npm`/`tsc`/Vite/浏览器渲染标“未跑/未验证”，不写成通过
- [x] 图片放 `book/track-a/assets/images/a08/`，正文写 `assets/images/a08/...`，浅/深成对；另有 1 张 Mermaid（`fig-a8-flow`，`{mermaid}` + `flowchart-v2`）
- [x] 2 对深浅 SVG + 1 张 Mermaid；不做动画
- [x] §8 有“工具与官方入口”官方链接清单（React、TypeScript/JSX、React Router、TanStack Query、Redux Toolkit、Zustand、Vue 3、Composition API、Pinia、Next.js、Vite、ESLint react-hooks、Vitest、Playwright），正文与 README 的引用不再悬空
- [x] **L3 选项与练习标记一致**：选做 3、4 与挑战 1–3 均为 L3；选做 1、2 为 L2；L3 = 选做 3–4 或挑战 1–3 之一
- [x] 正文不写内部流程备注（CI 接线、workflow 路径等不进正文）

## 代码与测试

- [x] 类型副本：`src/types/types.ts`/`api-types.ts`/`form-types.ts` 与 A7 一致（忽略来源注释）；`props-types.ts` 保留 A7 三个接口原字段、只新增可选 `onRetry?` 并在文件头列差异；不跨目录 import、不抽公共包
- [x] 组件/页面：`ItemList`、`StatusBadge`、`ErrorBanner`、`StateView`、5 个页面、`Router.tsx`、`App.tsx`、`main.tsx`；列表 `key`、`price_yuan === null` 分支与面议、错误信封/details/429 `retry_after`/`request_id`、加载/空/取消/重试；三个带 props 的组件从 `props-types.ts` 导入类型
- [x] hooks：`useApi`（`ViewState<T>`、`reload`、cleanup `abort()`、过期响应忽略）、`useItems`、`useConsultation`（**不经过 `useApi`**：写操作提交 + A7 校验函数 + cancel/reset + **`useEffect` 卸载清理 `abort()`**）、`useJobEvents`（`EventSource`、`[DONE]`/终态 `close()`、`seq` 去重）
- [x] API 客户端：`apiFetch<T>(path, guard, options): Promise<ApiResult<T>>`；路径白名单 + `encodeURIComponent`；`credentials: "same-origin"`；错误信封→`ApiError`；429 `Retry-After`→`retry_after`；`AbortError`→`cancelled`；网络错误；`unknown` 守卫；401 两种提示且 `App.tsx` 已接线 `setUnauthorizedHandler`/`setSessionPresent`，页头“切换演示会话”按钮可切换两种提示；不存 token
- [x] 路由：`matchRoute` 纯函数（下标访问有 `undefined` 守卫，满足 `noUncheckedIndexedAccess`）+ 极简 `Router.tsx`，只覆盖 5 条路径与 404；不做嵌套路由/loader/错误边界；React Router 只给地图与官方入口；`routePath` 两个参数化分支都保留 `encodeURIComponent`
- [x] 不做 HTTP mock、不另写 Python 服务；`fixtures.ts` 是四个转换函数（`loadItemsFromFixture`/`loadConsultationFromFixture`/`loadErrorFromFixture` 接收已解析对象，`loadJobEventsFromFixture` 接收 `job-events.jsonl` 原始文本），不读文件、不发请求、不做状态机；`fixtures/` 下是构造夹具
- [x] `vue-reference/` 3 个文件（`ItemList.vue`、`useItems.ts`、`stores/job.ts`），文件头标“对照参考，不运行、不构建、不验收”
- [x] 离线检查：`check_components.py`/`main.py check`（Python 标准库文本级；不是 `tsc`/ESLint）；查文件、组件结构（含 props 导入）、类型副本一致/只增可选、hooks 清理（含 `useConsultation` 卸载清理）、路径白名单、`routes.ts` undefined 守卫与两个分支编码、`ItemList` 的 `=== null` 分支、401 接线、fixtures 口径、`fixtures.ts` 四个转换函数不读文件、Vue 标记、静态配置
- [x] pytest：正例 + 反例（缺必需文件、改坏类型副本、props 改原字段/新增必填、缺 `key`、原始 HTML 注入、缺清理、`useConsultation` 卸载清理被删、EventSource 不 `close()`、401 未接线、`routes.ts` 丢 undefined 守卫或单分支丢编码、`ItemList` 丢 `=== null` 分支、props 导入被换、fixtures 转换函数缺失、裸 `any`、路径越界、token 进本地存储、`as ItemOut`、`SP999` 混进商品夹具、`SP007` 非空、`latest` 版本、jsx 非 `react-jsx`）+ props 新增可选字段通过 + 只读对照 A7/A5/A6
- [x] `package.json` 固定主版本、不写 `"latest"`；不提交 `node_modules/`、`package-lock.json`；`tsconfig.json` 沿用 A7 strict 口径并加 `jsx: "react-jsx"`

## 未跑 / 待验证（不得写成已完成）

- [ ] 工程门实跑：`python main.py check`、`python -m pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .`。修订环境无执行权限（调用被拒绝），`RUNS.md` 已标“未跑 + 原因”；由调度方在有执行权限的环境实跑并回填 `RUNS.md`
- [ ] `scripts/count_cjk.py book/track-a/08-react-typescript.qmd` 字数确认（手工 `grep` 复核：全文约 9,376、章首约 988、代码块 98、正文约 8,290；需实跑确认）
- [ ] `quarto render book/track-a` 本地预览验证：未跑（执行权限被拒绝）
- [ ] 可选 `npm install` / `npx tsc --noEmit` / Vite/浏览器渲染：未跑（需联网、非验收前提）
- [ ] Vue 3/Next.js 工具链、macOS/Linux、远端 CI 未验证

## 不变项核对

- [x] 目标 8,000 / 上限 8,300 CJK（手工 `grep` 复核正文约 8,290；`scripts/count_cjk.py` 实跑确认待回填）
- [x] 3 个概念簇；“真实一天”放 §1
- [x] 2 对深浅 SVG + 1 张 Mermaid；不做动画
- [x] 不新增数据事实与案例设定；不改案例圣经
