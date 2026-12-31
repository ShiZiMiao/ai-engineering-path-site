# A7 数据与边界说明（DATA_CARD）

## 1. 数据来源（只读复用，不新增）

- **A5 契约（只读对照，不修改）**：`code/shiguang/track-a/a05/schemas.py` 的 Pydantic 模型字段与可选/可空；`code/shiguang/track-a/a05/jobs.py` 的 SSE chunk 字段（`job_id/request_id/seq/status/attempts/wait_ms?/error_code?`）。a07 不新增接口、不改 A5。
- **A6 表单字段（只读对照，不修改）**：`a06/static/index.html` 的 `username`、`password`、`item_id`、`question`、`reason`。a07 不新增字段、不写页面 UI。
- **商品口径**：只读复用 8 件教学商品 `SP001–SP008`（`item_id/title/price/condition/category/price_yuan`）；`SP007` 的 `price` 为“面议”、`price_yuan` 为 `null`。`SP999` 是构造的不存在编号，不是平台商品。a07 不内嵌商品数据，不建副本。
- **构造夹具**：`fixtures/a5-contract.json` 按 A5 `schemas.py`/`jobs.py` 字段抄录，标注“构造夹具，不是数据集，不改案例圣经”；不计数、不当 gold。`types.ts`/`api-types.ts`/`form-types.ts`/`props-types.ts` 里的样例值（如 `"SP001"`、`300`、`null`）都是构造示例。

## 2. 合成账号与密钥

- a07 不使用账号、不保存口令、不复制 A5 密钥、不包含 `.env`；`form-types.ts` 的 `LoginForm` 只是字段形状，不包含任何真实或合成账号。
- 无真实个人信息、真实账号、真实密钥。

## 3. 离线检查与工具链边界

| 项 | 口径 |
|---|---|
| `check_types.py` / `main.py check` | Python 标准库文本/JSON 级检查；查文件、结构、字段与夹具一致、可选/可空标记、禁用项（裸 `any`、React 导入）；**不是 TypeScript 编译器** |
| `tsconfig.json` / `package.json` | 供读者自愿装 `tsc` 时使用；`package.json` 的 `typescript` 为 `devDependencies`，不安装不影响离线检查与验收 |
| `npm install -D typescript` / `npx tsc --noEmit` | 可选、需联网、会生成 `node_modules/` 与 `package-lock.json`（已 `.gitignore`）；**不是验收前提**；未实跑记“未跑” |
| `strict` 报错表 | 未实跑时标“预期输出/构造示例”；若实跑则记录命令、版本、输出 |
| 运行时校验 | TS 类型运行时擦除；输入校验仍由 A5 Pydantic（422、`extra="forbid"`）负责；a07 不引入 Zod/Valibot 等库 |

## 4. 测试与口径

- pytest 使用 `tmp_path` 复制项目做正反例（缺文件/缺字段/错可空/可选改必填/拼错字段/裸 `any`/React 导入/`strict` 关闭）；跨章对照只读解析 A5 `schemas.py` 与 A6 `index.html`，不修改它们；找不到 A5/A6 时跳过并标原因。
- 所有读数是本机合成读数/教学样例读数，不是生产结论，不是模型评测。
- 未验证项（`tsc` 实跑、`node_modules` 安装、其他系统/CI 远端、类型生成工具与运行时校验库）记录在 `RUNS.md`，不写成通过。
