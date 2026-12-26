# A7 TypeScript 基础

本目录是 A7 的教学代码：用 TypeScript 类型样例把 **A5 的 Pydantic 契约、A6 的页面表单字段与纯 props 形状** 写成类型，配一个 **Python 标准库离线检查脚本** `check_types.py` 与 pytest，离线演示 **基础类型、字面量联合、可空/可选、`interface`、泛型、模块、`tsconfig strict` 与静态类型/运行时校验的分工**。

> **教学类型样例，不是平台真实前端工程。** 离线检查与测试运行时只用 Python 3.12 标准库；不安装 Node/TypeScript 工具链、不联网、不调用真实模型/外部 API/数据库/云服务、不需要 Docker；CPU-only。
> 只读复用 A5 已有契约（`code/shiguang/track-a/a05/schemas.py`、`jobs.py` 的 SSE chunk 字段）与 8 件教学商品 `SP001–SP008`（`SP007` 面议 `price_yuan` 为 `null`）；`SP999` 是构造的不存在编号，不是平台商品；不新增 API、不新增数据事实/ID/schema/seed/gold、不改 A5/A6。
> 不写 React 组件/状态/hooks/路由（A8）、不写构建/部署（A13）、不写前端测试框架（A9）；**props 只是纯类型形状练习**。
> `python main.py check` 是文本/JSON 级离线检查，**不是 TypeScript 编译器**，不等于 `tsc --noEmit` 通过；`tsconfig.json` 与可选 `npx tsc --noEmit` 命令见下，本机 `tsc` 是否实跑以 `RUNS.md` 为准。
> **安装工程门依赖（pytest/ruff）需联网一次，装好后运行时离线、无 API key。**

## 文件

```text
a07/
├── types.ts             # 基础类型、字面量联合 Role/JobStatus/AuthMethod、泛型、收窄、assertNever 穷尽检查
├── api-types.ts         # A5 接口类型：ItemOut、ErrorResponse、JobOut、SseChunk、ApiResult<T>、ApiError；isItemOut 守卫
├── form-types.ts        # A6 表单字段类型与运行时校验函数（纯 TS，不写 UI）
├── props-types.ts       # 纯 props 形状 interface（不写 React 组件、不导入 React）
├── fixtures/
│   └── a5-contract.json # 构造夹具：按 A5 schemas.py/jobs.py 字段抄录，含必填/可选/可空标记
├── check_types.py       # Python 标准库离线检查：文件/结构/字段对齐/可选可空/禁用项
├── main.py              # CLI：check（离线检查，不是 tsc）
├── tests/
│   └── test_a07.py      # pytest：正反例 + 只读对照 A5 schemas.py 与 A6 表单字段
├── tsconfig.json        # strict 口径（供自愿装 tsc 时使用；不是验收前提）
├── package.json         # 可选工具链声明（typescript devDependency）；不安装不影响离线检查
├── README.md / DATA_CARD.md / RUNS.md / CHECKLIST.md / review-record.md
├── requirements.txt     # 仅工程门依赖（pytest、ruff）；运行时只用标准库
├── pyproject.toml / .gitignore
```

## 安装与运行（Windows PowerShell）

```powershell
cd code/shiguang/track-a/a07
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

python main.py check
python -m pytest -q
ruff check .
ruff format --check .
python -m compileall -q .
```

运行 `python main.py check` 时每条检查会打印 `[PASS]`/`[FAIL]`，最后打印“check 汇总：通过数/总数 通过”与一行说明：`A7 check_types：离线文本/JSON 级检查，不是 TypeScript 编译器；tsc 是否运行见 RUNS.md。` 预期逐项示例：

```text
[PASS] 类型文件存在：types.ts
...
[PASS] ItemOut 可选/可空标记与夹具一致
[PASS] tsconfig.json 启用 strict
[PASS] form-types.ts 三个校验函数都 trim 输入字段
```

> 离线检查不需要网络、不需要 Node、不需要 API key；安装 pytest/ruff 需联网一次。
> `main.py check` 只做文本/JSON 级检查；它查不出全部 TypeScript 语法/类型错误。

## 可选：真实 `tsc` 对照（需联网，不是验收前提）

本机只有 `node`、未确认已装 `typescript` 时，以下命令可以**自愿**执行，以便观察真实 `strict` 报错；不安装或联网失败记“未跑”，不影响 L1/L2 验收：

```powershell
npm install -D typescript
npx tsc --noEmit
```

- 需联网、会在本目录生成 `node_modules/` 与 `package-lock.json`（已 `.gitignore`）；
- `tsconfig.json` 启用 `strict`、`noEmit`、`noUncheckedIndexedAccess`、`exactOptionalPropertyTypes` 等；
- 正文中的 `strict` 报错表在未实跑时标“预期输出/构造示例”；若实跑，把 TypeScript 版本、输出与报错填入 `RUNS.md`。

## 数据与口径

- A5 契约只读对照：`schemas.py` 的 `ItemOut`、`ConsultationRequest/Response`、`TokenRequest`、`SessionRequest`、`TokenResponse`、`SessionResponse`、`LogoutResponse`、`Principal`、`EscalationRequest`、`JobAccepted`、`JobOut`、`ValidationDetail`、`ErrorDetail`、`ErrorResponse`，以及 `jobs.py` 的 SSE chunk 字段（`job_id/request_id/seq/status/attempts/wait_ms?/error_code?`）。客户端错误对象 `ApiError` 比 `ErrorDetail` 多一个可选的 `retry_after?: string`（A6 `apiFetch` 从 `Retry-After` 响应头读取，不是 A5 响应体字段）。
- A6 表单字段：`username`、`password`、`item_id`、`question`、`reason`（以 `a06/static/index.html` 为准）。
- 8 件商品 `SP001–SP008` 只读复用；`SP007` 的 `price_yuan` 为 `null`（`price` 是“面议”）。
- 夹具与样例是构造示例/测试夹具，不落成数据集、不计数、不改案例圣经；无真实个人信息/账号/密钥。

## 不做什么

- 不写 React 组件模型与状态、表单/错误态展示、流式/加载态展示、构建与静态部署、前端测试基础（按裁决不写进 A7）。
- 不写 hooks、路由、API 客户端实现、Vue/Next.js/SSR、Vitest/Playwright、完整 CORS/CSRF/token 存储、完整可访问性、Vite/webpack/部署/CDN（分别归 A8/A9/A13）。
- 不强制安装 Node/TypeScript 工具链；不把 `tsc` 通过当验收前提；不安装/不实操 OpenAPI 类型生成工具与运行时校验库。
- 不修改 A5/A6；不新增数据事实、schema、seed、gold。
