# 第 59 章 HTTP、API 与 JSON：本机教学服务与同步客户端

本目录用标准库 `http.server` 起一个只在 `127.0.0.1` 上监听的教学服务，再用同步 `requests` 调它：读状态码、读 JSON、带密钥、读 SSE。

- **不联网、不调真实平台、不需要真实 API key**；CPU 秒级。
- 8 件商品来自第 4 章商品表 SP001–SP008（字段见案例圣经 §6.1）；`price_yuan` 为整数元，`面议` 为 `null`。
- `/lab/*` 是教学开关，用来演示状态码、慢响应与流式；不属于平台接口。
- 服务只做最小校验，不写库、不创建订单、不实现真实鉴权与权限模型。

## 安装（Windows PowerShell，从本目录开始）

```powershell
cd code/shiguang/foundation/ch59
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

在 `.env` 里把 `SHIGUANG_API_KEY=` 改成一个本地值，例如 `SHIGUANG_API_KEY=local-demo-key`。`.env` 已被 `.gitignore` 忽略；仓库里只留 `.env.example`。

macOS/Linux 用 `python3.12 -m venv .venv`、`source .venv/bin/activate`、`cp .env.example .env`；本章未在 macOS/Linux 实跑，标“未验证”。

`requests==2.32.5` 是写作时的锁定值；装不上时用 `python -m pip index versions requests` 查可用版本，改 `requirements.txt` 后重跑。

## 运行：两个终端

**终端 A**（服务端）：

```powershell
python main.py serve
```

预期输出：

```text
教学服务已启动：http://127.0.0.1:8765
另开一个终端运行客户端；Ctrl+C 停止。
```

**终端 B**（客户端，保持 venv 激活）：

```powershell
python main.py get SP001
python main.py list --category 数码 --max-price 200
python main.py post SP003 --quantity 2
python main.py auth
python main.py stream "机械键盘 九成新"
python main.py slow
python main.py slow --timeout 5
python main.py errors
```

预期输出（形状）：

```text
status=200 content_type=application/json; charset=utf-8
item_id=SP001 title=机械键盘 87键 箱说齐全
price_yuan=300 condition=九成新 category=数码

total=1 limit=20 offset=0
SP008  蓝牙耳机  199 元  全新  数码

status=200 item_id=SP003 quantity=2
unit_price_yuan=450 total_yuan=900

不带 key: 401 unauthorized
错 key: 401 unauthorized
正确 key: 200 total_yuan=900

[ 0.21s] #1 '机械'
[ 0.42s] #2 '键盘'
[ 0.63s] #3 ' 九'
[ 0.84s] #4 '成新'
[ 1.05s] [DONE]

Timeout：服务端 sleep 3.0 秒，客户端只等 1.0 秒
status=200 slept_seconds=3.0

400 参数错: 400 bad_request -> 改请求，不重试
404 商品不存在: 404 not_found -> 核对 id/路径
409 面议: 409 price_on_request -> 读当前状态再决定
429 请求太快: 429 rate_limited -> 按 Retry-After 退避
500 服务端错误: 500 internal_error -> 可退避重试；仍失败报障
```

时间、首段文本与行序以本机复跑为准；`errors` 在没配 key 时会跳过 409，L1 先做 400/404/429/500，409 配好 key 后再补。

## 端点

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/items` | `category`、`max_price_yuan`、`limit`、`offset`；返回 `{items,total,limit,offset}` |
| GET | `/api/items/{item_id}` | 单件商品；不存在返回 404 |
| POST | `/api/orders/preview` | JSON `{item_id,quantity}` + `Authorization: Bearer <key>`；只算价 |
| GET | `/lab/status/{code}` | 返回指定状态码：400/404/409/429/500/502/503 |
| GET | `/lab/slow` | `seconds` 秒后返回，用来观察超时 |
| GET | `/lab/stream` | `text/event-stream`，`data:` 事件 + `[DONE]` |

错误信封统一为 `{"error":{"code","message"}}`。

## 测试与工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
pytest
```

`pytest` 在临时端口起服务，用 `monkeypatch` 注入 `test-key`，不依赖本机 `.env`。直接运行 `pytest` 即可：根目录的 `conftest.py` 与 `pyproject.toml` 的 `pythonpath = ["."]` 已把章节目录加入导入路径，避免 `ModuleNotFoundError: No module named 'server'`。

## 常见问题

| 现象 | 先查什么 |
|---|---|
| `ConnectionError` / `ConnectionRefusedError` | 终端 A 的服务是否在跑；端口是否被占；base URL 是否一致 |
| `NameResolutionError` | base URL 的域名是否写错；本机地址应写 `127.0.0.1` |
| `401 unauthorized` | `.env` 是否存在、`SHIGUANG_API_KEY` 是否与启动服务时一致；改了 `.env` 要重启服务 |
| `503 server_misconfigured` | 服务端启动时没读到 key；检查 `.env` 后重启 |
| `404 not_found` | `item_id` 是否在 SP001–SP008；路径是否写成 `/api/items/...` |
| 端口被占用 | `python main.py serve --port 8766`，同时把 `.env` 的 `SHIGUANG_API_BASE` 改成新端口 |
| 公司代理劫持本机请求 | 设 `NO_PROXY=127.0.0.1,localhost`；本章不展开代理配置 |

## 边界

- 教学服务只在本机回环地址监听；不是平台真实 API，不是上线契约。
- 数据为合成教学数据；`/api/orders/preview` 只算价，不写库、不创建订单、不涉及支付/库存。
- 鉴权只做“同一个本地值比对”；真实鉴权、授权、多租户与限流在方向 A。
- `[DONE]` 是接口约定，不是 SSE 规范；`/lab/stream` 的回显内容不是模型输出。
