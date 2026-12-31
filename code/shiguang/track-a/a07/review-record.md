# A7 Review Record（AI 生成代码审查记录）

> 状态：起草完成并做过两轮审稿小修（工程门待调度方实跑）；本记录如实写“我跑了什么/我查了什么/未跑项”。

## 意图

为 A7《TypeScript 基础》提供可离线复跑的教学代码：TypeScript 类型样例（基础类型、字面量联合、可空/可选、接口、泛型、模块、`strict` 口径）、A5 契约夹具、Python 标准库离线检查 `check_types.py`、pytest 正反例与文档。不写 React、不写构建、不强制 `tsc`。

## 改动

- 新增 `types.ts`：基础类型、`Role`/`JobStatus`/`AuthMethod` 字面量联合、泛型 `first<T>`、收窄与 `unknown`、`assertNever` 穷尽检查（`ApiResult<T>` 已移到 `api-types.ts`）。
- 新增 `api-types.ts`：按 A5 `schemas.py` 写 `ItemOut`、`ConsultationRequest/Response`、`TokenRequest`、`SessionRequest`、`TokenResponse`、`SessionResponse`、`LogoutResponse`、`Principal`、`EscalationRequest`、`JobAccepted`、`JobOut`、`ValidationDetail`/`ErrorDetail`/`ErrorResponse` 与 `SseChunk`/`SseFrame`；`ApiResult<T>` 判别联合、`ApiError`（含 `retry_after?`）与 `describeResult` 收窄示例；`import type` 与 `isItemOut` 类型守卫。
- 新增 `form-types.ts`：A6 表单字段 `LoginForm`/`ConsultForm`/`EscalationForm` 与最小运行时校验函数。
- 新增 `props-types.ts`：纯 props 形状 `ItemListProps`/`StatusBadgeProps`/`ErrorBannerProps`；不写 React、不导入 React。
- 新增 `fixtures/a5-contract.json`：按 A5 字段抄录的构造夹具，含 required/nullable/optional/optional_nullable 标记。
- 新增 `check_types.py`、`main.py`：Python 标准库离线检查（文本/JSON 级，不是 TS 编译器）。
- 新增 `tests/test_a07.py`：正反例与只读跨章对照。
- 新增 `tsconfig.json`、`package.json`、`requirements.txt`、`pyproject.toml`、`.gitignore`、文档。

- 审稿小修（结构不变）：`ApiResult<T>` 移到 `api-types.ts`，并加 `ApiError`（含 `retry_after?: string`）与 `describeResult` 收窄示例；`types.ts` 去掉与 `ErrorDetail` 重复的 `ErrorLike`/`ErrorField`，补 `assertNever`/`labelStatus` 穷尽检查；`form-types.ts` 三个校验函数对所有字段先 `.trim()`（对齐 A5 `str_strip_whitespace=True`）；`props-types.ts` 的 `ErrorBannerProps.error` 改为 `ApiError`；`check_types.py`/`test_a07.py` 同步更新（`ApiError`、`assertNever`、`"cancelled" in` 写法、`.trim()` 计数），并明确离线检查不执行 TypeScript 逻辑。

## 我跑了什么

- 撰写环境未授予 `python`/`pytest`/`ruff` 执行权限：`python main.py check`、`python -m pytest -q`、`ruff check .`、`ruff format --check .`、`python -m compileall -q .` 待调度方实跑，已在 `RUNS.md` 如实标未跑。
- `npm install -D typescript` / `npx tsc --noEmit`：未跑（需联网、非验收前提）。
- 计划由读者/审校执行：上述工程门命令与可选 `tsc` 并回填 `RUNS.md`。

## 我查了什么

- 逐条对照 A5 `schemas.py`：`ItemOut` 6 字段与 `price_yuan: int | None`；`ConsultationRequest` 的 `item_id`/`question`；`ConsultationResponse` 的 `item_id`/`answer`/`stub`；`TokenRequest`/`SessionRequest` 的 `username`/`password`；`TokenResponse` 6 字段；`SessionResponse` 4 字段；`LogoutResponse.ok`；`Principal` 的 `username`/`role`/`tenant_id`/`auth_method`；`EscalationRequest` 的 `item_id`/`reason`/`callback_url: str | None = None`；`JobAccepted` 的 `job_id`/`status`/`location`/`replayed`；`JobOut` 9 字段与 `result`/`error_code`/`webhook_status` 可空；`ValidationDetail`、`ErrorDetail`（`details: list[ValidationDetail] | None = None`）、`ErrorResponse`。
- 对照 A5 `jobs.py` 的 `event_stream`：chunk 为 `job_id/request_id/seq/status/attempts`，`wait_ms` 仅在非空时出现，`error_code` 仅在 `failed` 时出现；`[DONE]` 是应用层字符串。
- 对照 A5 `errors.py`：`build_error_response` 使用 `model_dump(exclude_none=True)`，因此 `details` 为 `None` 时字段被省略 → TS 写 `details?`。
- 对照 A5 `auth.py`：`auth_method` 实际值为 `"jwt"`/`"session"`；`config.json` 角色为 `viewer/support/admin`。
- 对照 A6 `static/index.html`：表单字段 `username`、`password`、`item_id`、`question`、`reason`；`status` 与 `attempts` 等 SSE chunk 字段在 A6 `app.js` 中消费。
- 对照 A6 `static/app.js`：`apiFetch` 返回四种形状（成功/HTTP 错误/已取消/网络错误），429 时把 `Retry-After` 写进 `error.retry_after`；正文与 `ApiError` 已对齐。
- 对照 A5 `schemas.py:15`：`StrictModel` 开启 `str_strip_whitespace=True`，`form-types.ts` 三个校验函数对所有字段先 `.trim()` 对齐。
- 未跨目录 import A5/A6；未修改 A5/A6 代码/文档；未新增账号或数据事实；未改案例圣经。

## 发现

- 无幻觉 API：全部为 Python 3.12 标准库（`json`、`re`、`pathlib`、`argparse`、`ast`）与 TypeScript 标准语法。
- 已知限制：`check_types.py` 是正则/JSON 级检查，不是 TypeScript 解析器，不能替代 `tsc` 或真正的类型检查；片段化正则对复杂类型写法（如多行联合、交叉类型）可能有误判，样例保持简单；`SseChunk.request_id` 在 A5 chunk 中总存在但可能为 `null`。
- 未实跑前，`check_types.py` 的正则解析与测试结果可能存在未发现缺陷。

## 结论

类型样例、夹具、离线检查与文档按任务书起草并完成两轮审稿小修；工程门与 `tsc` 待调度方实跑并回填 `RUNS.md`。

## 残余风险

- 未实跑前不声称任何命令通过；`strict` 报错表在正文标“预期输出/构造示例”。
- `tsconfig.json` 的 `moduleResolution: "Bundler"` 等选项在不同 TypeScript 版本可能需调整；读者装 `tsc` 时以实际版本为准。
- 真实 TS 构建、类型生成工具、运行时校验库、React/组件（A8）与前端测试（A9）不在本章范围。
