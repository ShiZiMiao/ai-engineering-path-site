# A6 数据与边界说明（DATA_CARD）

## 1. 数据来源（只读复用，不新增）

- 商品：只读复用 8 件教学商品 `SP001–SP008`（`item_id/title/price/condition/category`；接口表示加 `price_yuan`，面议为 `null`），来自 A5 的 `/api/v1/items` 响应；a06 不内嵌商品数据、不建副本、不新增字段。
- 规则：4 条退换货规则（7 天无理由、质量问题 15 天内需检测、以签收时间为准、无签收记录兜底）只读复用，前端不写死规则文本，不新增平台支付/物流/退款/审核规则。
- 咨询回复：`POST /api/v1/consultations` 返回 A5 教学桩回复，**不是模型输出**；页面标注“教学桩回复，不是模型输出”。
- 接口契约：只消费 A5 已有的 `/api/v1/items`、`/api/v1/items/{item_id}`、`/api/v1/consultations`、`/api/v1/auth/session`、`/api/v1/auth/logout`、`/api/v1/me`、`/api/v1/escalations`、`/api/v1/jobs/{job_id}`、`/api/v1/jobs/{job_id}/events`、只读 `/openapi.json`；不新造 API、不改 A5。

## 2. 合成账号与夹具（构造示例/测试夹具）

- 合成账号来自 A5 `config.json`：`buyer_demo`（viewer）、`agent_demo`（support）、`ops_demo`（admin）、`other_tenant_demo`（support，tenant_b）；口令是 A5 `.env.example`/README 的本地占位口令（公开 PBKDF2 测试向量，不是真实密码）。a06 **不新增账号或数据**，不复制 A5 密钥。
- 页面与测试里的商品编号、转人工原因、构造事件、错误响应是**构造示例、测试夹具**，运行期由测试/页面输入构造，不落成数据集、不计数、不当 gold、不改 `docs/case-shiguang.md`。
- 构造文本（用于对照 `textContent` 与 `innerHTML`，如 `<b>粗体</b>`）只是本机教学演示，不是商品数据、不是攻击库、不针对任何真实站点。

## 3. 端口与进程（只登记在 a06 README 与正文，不写入案例圣经）

| 项 | 值 | 说明 |
|---|---|---|
| A5 教学服务 | `127.0.0.1:8769` | 按 A5 README 启动；a06 不修改 A5，不新增 A5 端点 |
| a06 本地服务 | `127.0.0.1:8770` | 静态白名单 + 只代理 `/api/v1/` 与只读 `/openapi.json` 到 A5；只绑定回环 |
| a06 教学演示端点 | `GET /api/demo/stream`（a06 本地） | **教学演示端点，不是 A5 接口或平台接口**；不走 `/api/v1/` 前缀，代理不转发；不写入案例圣经、不计入平台端点 |
| 启动顺序 | 先 A5（8769），后 a06（8770） | 反了 a06 仍能起，但页面显示“无法连接服务”；A5 启动后重试恢复 |

## 4. 隐私、密钥与安全口径

- 不出现真实个人信息：页面/身体输入示例只用占位与合成文本；提醒用户转人工原因“不要填真实个人信息”。
- 不包含真实密钥：a06 没有认证签名密钥/Webhook 密钥；A5 的环境变量留在 A5 侧；`.env.example` 只放本机回环地址/端口占位。
- 安全渲染：所有接口文本与用户输入用 `textContent`；不拼 HTML、不用 `eval`/`new Function`/内联事件；不引外部 CDN。
- 鉴权口径：A5 的 `GET /api/v1/items` 与 `GET /api/v1/items/{item_id}` 需登录（`items:read`），未登录返回 401 `unauthenticated`；页面初始未登录，先登录合成账号再加载商品/查询。
- 同源代理：只放行 `/api/v1/` 与只读 `/openapi.json`；拒绝其他路径、目录穿越、绝对 URI、非回环 Host、外部 `--api-base`；代理不把 Cookie/Authorization 写进日志；全链路只在本机回环，无 TLS（HTTPS/生产部署归 A13）。
- Session Cookie 由 A5 下发（`HttpOnly`/`SameSite=Lax`），页面不读 `document.cookie`、不把 token 放入 URL/`localStorage`；CSRF 完整方案与 token 存储取舍归 A9。

## 5. 测试与口径

- pytest 使用测试内标准库假上游（临时回环端口）与假 SSE 事件，不访问真实 A5/外网/真实浏览器；读数不是生产结论，不是模型评测。
- 浏览器手工验收项与未跑项（Node 语法检查、其他浏览器/系统、`--demo-delay-ms` 演示参数若未跑等）记录在 `RUNS.md`。
- 所有读数标“本机合成读数/教学页面读数，非平台真实前端”；未跑不预填。
