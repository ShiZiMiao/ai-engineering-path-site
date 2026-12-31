# 第 61 章 Streamlit：网页聊天应用

本章 L1/L2 的默认路径完全离线：`demo_server.py` 是一个**教学回放服务**，按
OpenAI 兼容形状返回预置中文回复；它不是模型、不联网、不需要 API key。真实对话
可以接第 51 章的 Ollama（L2 配置路径；已装者跑通一轮，未装者标“未实跑”）。

> 页面是单用户、本地教学应用：历史只存在 `st.session_state` 里，F5/新标签页会
> 开新会话并丢失历史；本章不做持久化、流式、鉴权、部署。流式与错误分类见第 62 章；
> 持久化、鉴权、部署见方向 A（持久化另有 L3 选做）。

## 安装（Windows PowerShell）

```powershell
cd code/shiguang/foundation/ch61
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

不是 3.12 时用 `py -3.12 -m venv .venv`；激活失败时，把下面命令里的 `python`
换成 `.venv\Scripts\python.exe`。macOS/Linux 用 `python3.12 -m venv .venv` 与
`source .venv/bin/activate`；本章未在 macOS/Linux 实跑，标“未验证”。

依赖锁定候选版本 Streamlit `1.68.0`（`requirements.txt` 与 `pyproject.toml` 一致）；
调度方安装后先跑 app 冒烟与 `pytest`，升级前同样，不要只改一处版本。

## 离线跑通（两个终端）

终端 A：

```powershell
python demo_server.py --port 8767
```

预期输出：

```text
教学回放服务已启动：http://127.0.0.1:8767
它返回预置回复，不是模型；另开终端运行 streamlit run app.py --server.address 127.0.0.1。Ctrl+C 停止。
```

终端 B（保持 venv 激活）：

```powershell
streamlit run app.py --server.address 127.0.0.1
```

浏览器打开 `http://127.0.0.1:8501`。先发：

```text
SP001 还在吗？
```

预期看到 SP001 的成色与挂牌价（Markdown 列表），侧栏显示后端与模型名。

## 页面里要验证什么

- 3 轮对话后，历史仍在页面上；教学回放会从最近的 user 历史里找商品编号，所以“能便宜点吗/成色怎么样”仍围绕 SP001；这是夹具对多轮的最小模拟，不是模型理解。
- 点“清空对话”只保留 system，页面回到空状态。
- 按 F5 或新开标签页：历史丢失。这不是 bug，是 `session_state` 的内存边界。
- 停掉 demo_server 再发一条：页面出现 `st.error`，不会追加假 assistant。
- 失败后历史里会留下这条 user；修好服务后先“清空对话”再继续（本章不自动重发/合并）。
- 两个浏览器标签页的历史互不相通（会话隔离）。

## 接第 51 章的 Ollama（L2 配置路径）

先确认 Ollama 在跑，并有一个模型：

```powershell
ollama list
```

把 `.env` 改成（base **不要**带 `/v1`；客户端会拼 `/v1/chat/completions`）：

```text
SHIGUANG_CHAT_BASE=http://127.0.0.1:11434
SHIGUANG_CHAT_MODEL=qwen2.5:0.5b
SHIGUANG_CHAT_TIMEOUT=60
```

`qwen2.5:0.5b` 是第 51 章的示例 tag；tag、量化标签与许可证以 `ollama list` 和
模型页为准。首次加载可能超过 10 秒，所以示例把 timeout 调到 60。若端点要求
Authorization，用占位值：

```text
SHIGUANG_CHAT_API_KEY=ollama
```

不要填真实密钥。改完 `.env` 后重启 `streamlit run app.py --server.address 127.0.0.1`，`app.py` 不需要改；`.env` 不会热加载。

**本机状态**：本章代码未在装有 Ollama 的机器上实跑；Ollama 路径按“未实跑/待读者
自测”记录，不写实测读数。已装者跑通一轮后，把模型 tag、首次加载时间与回复风格
写进 `RUNS.md`；未装者保持“未实跑”。

## 文件

| 文件 | 作用 |
|---|---|
| `app.py` | Streamlit 页面：页面配置、侧栏、历史渲染、输入、错误显示 |
| `state.py` | system prompt 与消息列表纯函数 |
| `chat_client.py` | 非流式 `POST /v1/chat/completions`；`ChatError`/`ChatResult` |
| `config.py` | `.env` 读取；base/model/key/timeout/max_tokens |
| `.env.example` | 配置占位：base/model/key/timeout/max_tokens（默认 256） |
| `demo_server.py` | 离线教学回放服务（不是模型） |
| `tests/` | state/config/client/demo server 测试 |
| `RUNS.md` | 运行与未验证记录 |
| `CHECKLIST.md` | 手动 UI 与工程门清单 |

## 排错

| 现象 | 先查什么 | 处理 |
|---|---|---|
| `streamlit` 不是命令 | venv 是否激活 | 用 `.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1` |
| 页面打开但发送后报连接失败 | demo_server 是否在 8767 | 起服务；或改 `.env` 的 base |
| 8767 被占用 | 另一个 demo_server/第 60 章服务 | `python demo_server.py --port 8768`，同步改 `.env` |
| 8501 被占用 | 另一个 Streamlit | `streamlit run app.py --server.address 127.0.0.1 --server.port 8502` |
| Ollama 返回 401/404 | base 是否多写了 `/v1`；模型 tag 是否存在 | base 到端口为止；`ollama list` 对 tag |
| Ollama 首次很慢 | 模型加载 | 把 `SHIGUANG_CHAT_TIMEOUT` 调到 60；先命令行 `ollama run` 预热 |
| F5 后历史没了 | 这是 `session_state` 边界 | 本章不做持久化；需要时看 L3 选做/方向 A |

## 工程门

```powershell
ruff check .
ruff format --check .
python -m compileall -q .
pytest
```

CI：`.github/workflows/ch61.yml`。UI 不跑浏览器自动化；手动清单见 `CHECKLIST.md`。
本机未验证 Ollama、未实跑 macOS/Linux、未触发远端 CI 的项，分别在 `RUNS.md` 与
`review-record/chl25.md` 标“未实跑/未验证”，不要写成已验证。

## 边界

- 商品数据沿用案例圣经 §6.1 / 第 60 章 `data.py` 的 SP001–SP008；不新增支付、物流、
  退款、审核规则。
- `demo_server.py` 的回复是构造示例，不是模型输出；`usage` 是估算，不是账单。
- 页面不显示 key；日志不记录用户原文；不接完整 PII/输出护栏（回链第 60 章）。
- 流式、错误分类、重试、结构化日志见第 62 章；持久化、鉴权、部署见方向 A（持久化另有 L3 选做）。
