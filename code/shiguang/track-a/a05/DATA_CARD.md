# A5 数据卡

## 基本信息

| 项 | 内容 |
|---|---|
| 名称 | A5 FastAPI 后端（只读复用已登记事实 + 运行期构造合成账号/租户/任务/请求夹具） |
| 来源 | 只读复用：8 件教学商品 `SP001–SP008`、4 条退换货规则；账号哈希与角色/限流/任务演示配置在 `config.json`；请求夹具与任务失败注入由测试/命令在运行期构造；`source=synthetic` |
| 规模/字段 | 不新增数据集；4 个合成账号（`buyer_demo`/`agent_demo`/`ops_demo`/`other_tenant_demo`）、2 个合成租户（`tenant_a`/`tenant_b`）；商品沿用字段 `item_id/title/price/condition/category` 与接口表示 `price_yuan`（面议 `null`） |
| 切分 | 无（本章不做数据集切分；夹具仅作测试/演示） |
| gold | 无新增 gold；合成账号/租户/任务/请求夹具是**构造示例、测试夹具（教学桩）**，不落数据文件、不计数、不当 gold、不改案例圣经 |
| 用途 | A5 路由与 Pydantic 校验、OpenAPI 契约、Session/JWT 认证、RBAC 与多租户隔离、限流、Request ID 与结构化日志、async/SSE、内存任务队列/重试/幂等/Webhook |
| 不适用 | 不是平台真实 API/真实用户/真实订单/真实支付物流；不是生产级认证/授权系统；不是真实 OAuth2/OIDC 或外部队列/云服务；不是 P4 项目验收数据 |
| 许可/隐私 | 合成数据；`license=教学示例`；无第三方数据；无真实个人信息、真实账号或真实密钥 |
| 维护 | 运行期构造，无数据文件；`config.json` 改账号/角色/配额需同步测试、README 与正文 |

## 只读复用与边界

- **不新增**数据事实、ID、schema、seed、gold、计数文件；不改 `docs/case-shiguang.md`。
- 只读复用已登记事实：
  - 8 件教学商品 `SP001–SP008`（`item_id/title/price/condition/category`；`price_yuan` 为整数元，面议为 `null`）；
  - 4 条退换货规则（7 天无理由；质量问题 15 天内可退换，需检测；计时以物流签收时间为准；无签收记录时按平台规则兜底）。
- 不新增平台政策：不写支付/物流/退款/审核/客服时限规则；`POST /api/v1/consultations` 是教学桩回复，不是模型输出；`POST /api/v1/escalations` 只记录转人工任务（教学桩，不写平台外部系统）。
- 不碰 `WO` 数据，全章与代码不出现 `WO` 编号；不复用 `INQ` 行。

## 合成账号、租户与密钥口径

- 账号（`buyer_demo`=viewer、`agent_demo`=support、`ops_demo`=admin、`other_tenant_demo`=support/`tenant_b`）与租户名（`tenant_a`/`tenant_b`）是**合成占位**，不是平台真实用户/真实商家。
- `config.json` 只存每个账号的 `salt` 与 `password_hash`（PBKDF2-HMAC-SHA256，4096 次，32 字节）；仓库内哈希对应公开的本地教学占位口令（PBKDF2 测试向量 `password`），不是真实密码；`SHIGUANG_DEMO_PASSWORD` 通过环境变量提供，只用于本地教学复跑。
- 认证签名密钥（`SHIGUANG_AUTH_SECRET`）与 Webhook 签名密钥（`SHIGUANG_WEBHOOK_SECRET`）**只从环境变量读取**；`.env.example` 仅占位，`.env` 不入库；缺失时 `create_app` 启动失败并报 `ConfigError`。`config.json` 不含任何签名密钥。
- token/JWT/Authorization/Cookie/密码/密钥不进日志、错误响应或 URL；错误响应 500 只给通用信息，traceback 只进服务端日志。

## 运行期状态与教学桩口径

- 会话、限流计数、幂等记录、任务与事件、Webhook 接收端 `processed` 集合都是**运行期内存状态**；字段属本章代码实现设计，不是案例数据 schema；单进程、重启丢失、多实例不共享。
- `service.py` 的 `consult()` 返回“教学桩回复，不是模型输出”；A4 护栏/工具授权只在注释中留 service 接入点，不复制 A4 的 `guard.py`/`policy.py`/`audit.py`。
- `config.json` 中的任务失败注入字段（`pending_fail_plan`）只由命令/测试在服务端内部设置，客户端不能通过请求体指定失败行为。
- 所有读数标“本机合成读数/教学服务读数，非平台真实 API”；未跑不预填；不用于模型能力/安全认证结论。
